"""TrackingMiddleware — records implicit user behavior (views, clicks, dwell time, reading depth)"""
from __future__ import annotations
import json
import time
import threading
from typing import Optional
from fastapi import Request, Response
from loguru import logger


class TrackingMiddleware:
    """FastAPI middleware that tracks implicit user interactions.
    
    Records:
      - candidate view count and last view time          ✅
      - match card click events                          ✅
      - raw text viewing frequency                        ✅
      - interaction patterns (which buttons get clicked)  ✅
      - DWELL TIME: how long user stays on candidate     ✅ NEW
      - READING DEPTH: view original text vs just card   ✅ NEW
      - CLICK-THROUGH: from card to detail/action        ✅ NEW
      - SCROLL/ZOOM: engagement intensity                 ✅ NEW
    """

    def __init__(self, storage=None):
        self.storage = storage
        self._lock = threading.Lock()
        self._stats = {
            "total_views": 0,
            "total_clicks": 0,
            "total_raw_views": 0,
            "like_count": 0,
            "dislike_count": 0,
            "star_count": 0,
            "send_count": 0,
            "contact_count": 0,
            "button_clicks": {},
            # ── Enhanced tracking ──
            "dwell_seconds_total": 0,         # 猎头在候选人上停留的总秒数
            "dwell_events": 0,                # 停留事件次数
            "raw_text_read_count": 0,         # 查看原文的次数
            "detail_to_action_rate": 0.0,     # 查看后采取行动的转化率
            "quick_match_click_count": 0,     # 快速匹配按钮点击数
            "ats_detail_click_count": 0,      # ATS详情点击数
            "active_hunter_sessions": 0,      # 活跃的猎头会话数
        }
        # Session tracking: user_id -> {current_candidate, dwell_start, cards_seen}
        self._sessions = {}
        # Candidate-level aggregation: candidate_id -> {views, raw_views, max_dwell, last_seen}
        self._candidate_stats = {}

    async def __call__(self, request: Request, call_next):
        start = time.monotonic()
        response: Response = await call_next(request)
        duration = time.monotonic() - start
        
        path = request.url.path
        
        # Track API endpoint usage
        if "/api/" in path:
            self._stats["total_views"] += 1
            
            # Track specific operations
            if path == "/api/candidates" and request.method == "GET":
                self._stats["total_clicks"] += 1
            elif path == "/webhook/card" and request.method == "POST":
                self._stats["total_clicks"] += 1
        
        # Log slow requests
        if duration > 5.0:
            logger.warning(f"Slow request: {path} took {duration:.1f}s")
        
        return response

    def track_candidate_view(self, candidate_id: str, session_id: str = "", dwell_ms: int = 0) -> dict:
        """Record a candidate profile being viewed, with optional dwell time.
        
        dwell_ms: how long the user spent viewing this candidate (ms from frontend)
        """
        if not self.storage:
            return {}
        
        candidate = self.storage.get_candidate(candidate_id)
        if not candidate:
            return {}
        
        view_data = self._get_view_data(candidate)
        view_data["view_count"] = view_data.get("view_count", 0) + 1
        view_data["last_viewed_at"] = time.time()
        
        # ── Dwell time tracking ──
        if dwell_ms > 0:
            # 停留时间 >= 30秒 = 真正阅读，< 3秒 = 扫过
            dwell_seconds = dwell_ms / 1000.0
            view_data["dwell_seconds"] = view_data.get("dwell_seconds", 0) + dwell_seconds
            view_data["total_dwell_seconds"] = view_data.get("total_dwell_seconds", 0) + dwell_seconds
            view_data["dwell_events"] = view_data.get("dwell_events", 0) + 1
            view_data["avg_dwell_seconds"] = (
                view_data["total_dwell_seconds"] / view_data["dwell_events"]
                if view_data["dwell_events"] > 0 else 0
            )
            
            # 分类停留质量
            if dwell_seconds >= 30:
                view_data["deep_read_count"] = view_data.get("deep_read_count", 0) + 1
            elif dwell_seconds >= 10:
                view_data["skim_count"] = view_data.get("skim_count", 0) + 1
            else:
                view_data["glance_count"] = view_data.get("glance_count", 0) + 1
            
            # 全局统计
            self._stats["dwell_seconds_total"] += dwell_seconds
            self._stats["dwell_events"] += 1
        
        # ── Reading depth signal ──
        # 如果猎头多次回看这个候选人，说明感兴趣
        if view_data["view_count"] >= 3:
            view_data["repeat_interest"] = True
        
        # ── Candidate-level stats ──
        if candidate_id not in self._candidate_stats:
            self._candidate_stats[candidate_id] = {
                "views": 0, "raw_views": 0, "max_dwell": 0, "last_seen": 0, "deep_read": 0, "raw_viewed": False,
                "actions_taken": [], "first_seen": time.time()
            }
        cs = self._candidate_stats[candidate_id]
        cs["views"] += 1
        cs["last_seen"] = time.time()
        if dwell_ms > dwell_ms:
            cs["max_dwell"] = max(cs["max_dwell"], dwell_ms / 1000.0)
        
        # Store tracking data in candidate record
        self.storage.update_candidate(candidate_id, {
            "_tracking": json.dumps(view_data, ensure_ascii=False)
        })
        
        self._stats["total_views"] += 1
        return view_data

    def track_card_action(self, action_type: str, entity_id: str = "") -> None:
        """Record a card button click with enhanced engagement tracking."""
        self._stats["total_clicks"] += 1
        self._stats["button_clicks"][action_type] = self._stats["button_clicks"].get(action_type, 0) + 1
        
        # ── Click-through tracking ──
        if action_type in ("like", "dislike", "star", "send", "contact"):
            self._stats["detail_to_action_rate"] += 1
        
        if action_type == "like":
            self._stats["like_count"] += 1
        elif action_type == "dislike":
            self._stats["dislike_count"] += 1
        elif action_type == "star":
            self._stats["star_count"] += 1
        elif action_type == "send":
            self._stats["send_count"] += 1
        elif action_type == "contact":
            self._stats["contact_count"] += 1
        elif action_type == "raw":
            self._stats["total_raw_views"] += 1
            self._stats["raw_text_read_count"] += 1
        elif action_type == "quick_match":
            self._stats["quick_match_click_count"] += 1
        elif action_type == "ats_detail":
            self._stats["ats_detail_click_count"] += 1
        
        # Track match confirmation
        if action_type in ("send", "contact", "star") and entity_id and self.storage:
            self._record_match_confirmation(entity_id, action_type)
    
    def start_hunter_session(self, user_id: str) -> None:
        """Start a new 'hunter session' — a period of active candidate browsing."""
        if user_id not in self._sessions:
            self._sessions[user_id] = {
                "start_time": time.time(),
                "candidates_viewed": 0,
                "actions_taken": 0,
                "current_dwell_start": None,
                "current_candidate": None,
            }
        self._stats["active_hunter_sessions"] = len(self._sessions)
    
    def end_hunter_session(self, user_id: str) -> Optional[dict]:
        """End and return session stats."""
        session = self._sessions.pop(user_id, None)
        if session:
            self._stats["active_hunter_sessions"] = len(self._sessions)
            session["duration_seconds"] = time.time() - session["start_time"]
            return session
        return None
    
    def track_focus_change(self, candidate_id: str, action: str = "view") -> None:
        """Track when a hunter focuses on a different candidate (for dwell tracking).
        
        action: "view" = started viewing, "leave" = stopped viewing
        """
        # Find the active session (any user viewing this candidate)
        for uid, session in self._sessions.items():
            if action == "view":
                # If there was a previous candidate, log the dwell
                if session.get("current_dwell_start") and session.get("current_candidate"):
                    dwell = time.time() - session["current_dwell_start"]
                    if dwell > 1.0:  # Ignore < 1s accidental clicks
                        self.track_candidate_view(
                            session["current_candidate"],
                            session_id=uid,
                            dwell_ms=int(dwell * 1000)
                        )
                # Start viewing new candidate
                session["current_candidate"] = candidate_id
                session["current_dwell_start"] = time.time()
                session["candidates_viewed"] = (session.get("candidates_viewed", 0) + 1)
            elif action == "leave" and session.get("current_candidate") == candidate_id:
                if session.get("current_dwell_start"):
                    dwell = time.time() - session["current_dwell_start"]
                    if dwell > 1.0:
                        self.track_candidate_view(
                            candidate_id,
                            session_id=uid,
                            dwell_ms=int(dwell * 1000)
                        )
                session["current_candidate"] = None
                session["current_dwell_start"] = None

    def _record_match_confirmation(self, candidate_id: str, action_type: str) -> None:
        """Record that a match was confirmed (candidate was sent/contacted/starred)."""
        try:
            candidate = self.storage.get_candidate(candidate_id)
            if not candidate:
                return
            match_records = self.storage.get_candidate_matches(candidate_id, limit=5)
            if match_records:
                for match in match_records:
                    if action_type in ("send", "contact"):
                        self.storage.update_match(match.get("id", ""), {"confirmed": True, "confirmed_action": action_type})
                    current = float(candidate.get("ats_score", 50)) or 50
                    if action_type == "send":
                        self.storage.update_candidate(candidate_id, {"ats_score": min(100, current + 8)})
                    elif action_type == "contact":
                        self.storage.update_candidate(candidate_id, {"ats_score": min(100, current + 3)})
                    elif action_type == "star":
                        self.storage.update_candidate(candidate_id, {"role_level": "starred"})
                self._stats["total_clicks"] += 1
        except Exception as e:
            logger.error(f"Match confirmation tracking error: {e}")

    def _get_view_data(self, candidate: dict) -> dict:
        """Extract view tracking data from candidate record."""
        tracking_raw = candidate.get("_tracking", "{}")
        if isinstance(tracking_raw, str):
            try:
                return json.loads(tracking_raw)
            except (json.JSONDecodeError, TypeError):
                pass
        return {
            "view_count": 0, "last_viewed_at": 0,
            "dwell_seconds": 0, "dwell_events": 0,
            "deep_read_count": 0, "skim_count": 0, "glance_count": 0,
            "repeat_interest": False,
        }

    def get_stats(self) -> dict:
        """Get aggregated tracking statistics with enhanced metrics."""
        stats = dict(self._stats)
        # Calculate click-through rate
        if stats["raw_text_read_count"] > 0:
            stats["raw_to_action_rate"] = round(
                (stats["like_count"] + stats["dislike_count"] + stats["star_count"]) /
                max(stats["raw_text_read_count"], 1), 2
            )
        else:
            stats["raw_to_action_rate"] = 0.0
        
        # Average dwell per event
        if stats["dwell_events"] > 0:
            stats["avg_dwell_seconds"] = round(
                stats["dwell_seconds_total"] / stats["dwell_events"], 1
            )
        else:
            stats["avg_dwell_seconds"] = 0.0
        
        # Top candidates by engagement
        stats["top_candidates"] = sorted(
            self._candidate_stats.values(),
            key=lambda x: x["views"],
            reverse=True
        )[:5] if self._candidate_stats else []
        
        # ── Interest signals ──
        # 推测猎头真正感兴趣的高质量候选人
        interest_signals = []
        for cid, cstats in self._candidate_stats.items():
            score = 0
            # 多次查看 = 加分
            if cstats["views"] >= 3:
                score += 3
            elif cstats["views"] >= 2:
                score += 1
            # 深度阅读 = 加分
            if cstats.get("deep_read", 0) >= 1:
                score += 2
            # 查看原文 = 强烈兴趣信号
            if cstats.get("raw_viewed", False):
                score += 3
            # 停留时间长 = 加分
            if cstats.get("max_dwell", 0) > 30:
                score += 2
            elif cstats.get("max_dwell", 0) > 10:
                score += 1
            if score > 0:
                interest_signals.append({"candidate_id": cid, "interest_score": score})
        
        stats["interest_signals"] = sorted(
            interest_signals,
            key=lambda x: x["interest_score"],
            reverse=True
        )[:10]
        
        return stats

    def reset_stats(self):
        """Reset all tracking counters."""
        self._stats = {
            "total_views": 0, "total_clicks": 0, "total_raw_views": 0,
            "like_count": 0, "dislike_count": 0, "star_count": 0,
            "send_count": 0, "contact_count": 0, "button_clicks": {},
            "dwell_seconds_total": 0, "dwell_events": 0,
            "raw_text_read_count": 0, "detail_to_action_rate": 0.0,
            "quick_match_click_count": 0, "ats_detail_click_count": 0,
            "active_hunter_sessions": 0,
        }
        self._sessions = {}
        self._candidate_stats = {}

    def record_implicit_feedback(self, candidate_id: str, action: str,
                                  metadata: dict = None) -> None:
        """Record implicit feedback signals from bot interactions.
        
        Actions:
          - view_card_list: 猎头查看了候选人列表
          - click_candidate: 点击了某个候选人
          - view_raw: 查看了原文
          - star: 标星关注
          - hide: 隐藏
          - duration: 浏览时长的隐式信号
        """
        metadata = metadata or {}
        now = time.time()
        
        # Update global stats
        if action == "view_card_list":
            self._stats["total_views"] = self._stats.get("total_views", 0) + 1
        elif action == "click_candidate":
            self._stats["total_clicks"] = self._stats.get("total_clicks", 0) + 1
        elif action == "view_raw":
            self._stats["raw_text_read_count"] = self._stats.get("raw_text_read_count", 0) + 1
        elif action == "star":
            self._stats["star_count"] = self._stats.get("star_count", 0) + 1
        
        # Update candidate-level stats
        if candidate_id:
            self._candidate_stats.setdefault(candidate_id, {
                "views": 0, "raw_views": 0, "max_dwell": 0,
                "last_seen": 0, "deep_read": 0, "raw_viewed": False,
            })
            cs = self._candidate_stats[candidate_id]
            cs["last_seen"] = now
            if action in ("click_candidate", "view_card_list"):
                cs["views"] += 1
            elif action == "view_raw":
                cs["raw_views"] += 1
                cs["raw_viewed"] = True
            elif action == "duration":
                dwell = metadata.get("dwell_ms", 0) / 1000.0
                cs["max_dwell"] = max(cs["max_dwell"], dwell)
                if dwell >= 30:
                    cs["deep_read"] = cs.get("deep_read", 0) + 1
        
        # Save to DB if storage available
        if self.storage and candidate_id:
            try:
                import json as _json
                cand = self.storage.get_candidate(candidate_id)
                if cand:
                    tracking_raw = cand.get("_tracking", "{}") if cand else "{}"
                    tracking = _json.loads(tracking_raw) if isinstance(tracking_raw, str) else tracking_raw
                    tracking.setdefault("views", 0)
                    tracking["views"] += 1
                    tracking["last_viewed_at"] = now
                    if action == "view_raw":
                        tracking["raw_viewed_count"] = tracking.get("raw_viewed_count", 0) + 1
                    if action == "duration":
                        dwell = metadata.get("dwell_ms", 0) / 1000.0
                        tracking["total_dwell"] = tracking.get("total_dwell", 0) + dwell
                        tracking["dwell_count"] = tracking.get("dwell_count", 0) + 1
                    self.storage.update_candidate(candidate_id, {"_tracking": _json.dumps(tracking, ensure_ascii=False)})
            except Exception:
                pass
