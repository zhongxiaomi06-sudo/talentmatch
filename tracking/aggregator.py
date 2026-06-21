"""
tracking/aggregator.py — 隐式反馈聚合引擎

每 N 分钟（默认 5）扫描 tracking 表，将行为信号聚合成：
  candidates.view_count      — 被浏览次数
  candidates.dwell_avg       — 平均停留时长
  candidates.implicit_score  — 学术权重加权兴趣分
  candidates.last_viewed_at  — 最后查看时间

权重公式:
  view events:
    0-1s    → -0.15   Lagun et al. 2014
    1-3s    → 0       基线
    3-10s   → +0.2    Yi et al. 2008
    10s+    → +0.5    Joachims et al. 2005
  dwell events:    同上
  detail_open    → +0.6   Buscher et al. 2009
  match_click    → +0.7   行为信号
  download_raw   → +0.5   下载简历
  contact/star   → +1.0   显式正反馈
"""
from __future__ import annotations
import json
import os
import time
import sqlite3
import threading
from loguru import logger


class TrackingAggregator:
    """后台聚合器 — 从 tracking 表 → candidates 表"""

    def __init__(self, db_path: str, interval_seconds: int = 300):
        self.db_path = db_path
        self.interval = interval_seconds
        self._running = False
        self._thread = None
        self._last_aggregated_id = None  # 增量聚合游标

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info(f"TrackingAggregator started (interval={self.interval}s)")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=10)

    def _loop(self):
        while self._running:
            try:
                self.aggregate()
            except Exception as e:
                logger.error(f"TrackingAggregator error: {e}")
            time.sleep(self.interval)

    def aggregate(self):
        """主聚合逻辑：增量扫描 tracking 表 → 更新 candidates"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            # 增量：只处理上次聚合之后的新事件
            if self._last_aggregated_id:
                cursor = conn.execute(
                    "SELECT rowid, * FROM tracking WHERE rowid > ? ORDER BY rowid",
                    (self._last_aggregated_id,)
                )
            else:
                cursor = conn.execute("SELECT rowid, * FROM tracking ORDER BY rowid")

            rows = cursor.fetchall()
            if not rows:
                conn.close()
                return

            # 按 candidate_id 分组
            by_candidate = {}
            for r in rows:
                if r["entity_type"] != "candidate":
                    continue
                cid = r["entity_id"]
                if cid not in by_candidate:
                    by_candidate[cid] = []
                by_candidate[cid].append(dict(r))

            # 更新每个候选人
            for cid, events in by_candidate.items():
                view_count = 0
                total_dwell = 0.0
                dwell_events = 0
                implicit_score = 0.0
                last_viewed = ""

                for e in events:
                    ev_type = e["event_type"]
                    dur = float(e.get("duration_seconds", 0) or 0)
                    ts = e.get("created_at", "")

                    if ev_type in ("view", "dwell"):
                        view_count += 1
                        if dur > 0:
                            total_dwell += dur
                            dwell_events += 1
                        if ts > last_viewed:
                            last_viewed = ts

                        # 学术权重
                        if dur < 1:
                            implicit_score -= 0.15
                        elif dur < 3:
                            pass  # 基线 0
                        elif dur < 10:
                            implicit_score += 0.2
                        else:
                            implicit_score += 0.5

                    elif ev_type == "detail_open":
                        implicit_score += 0.6
                    elif ev_type == "match_click":
                        implicit_score += 0.7
                    elif ev_type == "download_raw":
                        implicit_score += 0.5
                    elif ev_type in ("contact", "star", "send"):
                        implicit_score += 1.0

                # 读取当前值，做增量累加
                cur = conn.execute(
                    "SELECT view_count, implicit_score, dwell_avg, last_viewed_at FROM candidates WHERE id=?",
                    (cid,)
                ).fetchone()

                if cur:
                    new_vc = (cur["view_count"] or 0) + view_count
                    old_dwell_total = (cur["dwell_avg"] or 0) * max((new_vc - view_count), 0)
                    new_dwell_total = old_dwell_total + total_dwell
                    new_dwell_avg = round(new_dwell_total / max(new_vc, 1), 1)
                    new_score = round(max(0.0, min(1.0, (cur["implicit_score"] or 0) + implicit_score / max(view_count, 1))), 3)

                    conn.execute(
                        """UPDATE candidates SET 
                           view_count=?, dwell_avg=?, implicit_score=?,
                           last_viewed_at=MAX(COALESCE(last_viewed_at,''), ?)
                           WHERE id=?""",
                        (new_vc, new_dwell_avg, new_score, last_viewed, cid)
                    )

            # 更新游标
            self._last_aggregated_id = rows[-1]["rowid"]
            conn.commit()
            logger.info(
                f"TrackingAggregator: processed {len(rows)} events → "
                f"{len(by_candidate)} candidates (last_rowid={self._last_aggregated_id})"
            )

        except Exception as e:
            logger.error(f"TrackingAggregator.aggregate failed: {e}")
            conn.rollback()
        finally:
            conn.close()


# ── 手动触发（用于调试/测试）──────────────────────────
def run_once(db_path: str = os.environ.get("DB_PATH", "/opt/recruit-bot-v5/data/sqlite/recruit.db")):
    agg = TrackingAggregator(db_path, interval_seconds=0)
    agg.aggregate()
    logger.info("Manual aggregation complete")


if __name__ == "__main__":
    run_once()
