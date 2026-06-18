"""MatcherNotifier — periodically scans for new matches and pushes to Feishu"""
from __future__ import annotations
import json
import time
import threading
from typing import Optional
from loguru import logger


class MatcherNotifier:
    """Active push notifier — scans for high-quality matches and pushes to hunters via Feishu.
    
    How it works:
      - Runs on a timer (default: every 5 minutes)
      - Checks for new matches in the last interval
      - For matches above a score threshold, sends a Feishu card to the job owner
      - Tracks which matches have been notified to avoid duplicate pushes
    """

    def __init__(self, storage=None, feishu=None, interval_seconds: int = 300,
                 min_score: float = 0.75):
        self.storage = storage
        self.feishu = feishu
        self.interval = interval_seconds
        self.min_score = min_score
        self._notified_ids: set = set()
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self):
        """Start the periodic scanning thread."""
        if self._running:
            logger.warning("MatcherNotifier already running")
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True,
                                        name="matcher-notifier")
        self._thread.start()
        logger.info(f"MatcherNotifier started (interval={self.interval}s, min_score={self.min_score})")

    def stop(self):
        """Stop the periodic scanning thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("MatcherNotifier stopped")

    def _run_loop(self):
        """Main loop — scan for new matches every interval."""
        while self._running:
            try:
                self._scan_and_notify()
            except Exception as e:
                logger.error(f"MatcherNotifier scan error: {e}")
            time.sleep(self.interval)

    def _scan_and_notify(self):
        """Scan recent matches and send notifications for new high-scoring ones."""
        if not self.storage or not self.feishu:
            return

        recent = self.storage.get_recent_matches(days=1, limit=50)
        new_matches = [m for m in recent if m.get("id") not in self._notified_ids]

        for match in new_matches[:10]:  # Max 10 notifications per scan
            score = match.get("overall_score", 0)
            if score < self.min_score:
                continue

            # Get job details for the notification
            job_id = match.get("job_id", "")
            job = self.storage.get_job(job_id) if job_id else None

            # Build and send notification card
            card = self._build_notification_card(match, job)
            if card and job:
                owner_id = job.get("owner_id", "")
                if owner_id:
                    # Send direct message to job owner
                    self.feishu.send_card(owner_id, card, direct_message=True)
                self._notified_ids.add(match.get("id", ""))

            logger.info(f"Pushed match notification: {match.get('candidate_name', '')} "
                       f"({score*100:.0f}%) → {job.get('title', '') if job else 'unknown'}")

    def _build_notification_card(self, match: dict, job: Optional[dict] = None) -> Optional[dict]:
        """Build a Feishu interactive card for a new match notification."""
        candidate_name = match.get("candidate_name", "")
        score = match.get("overall_score", 0)
        rec = match.get("recommendation", "")
        strengths = match.get("strengths", [])
        if isinstance(strengths, str):
            try:
                strengths = json.loads(strengths)
            except Exception:
                strengths = []

        matched_skills = match.get("matched_skills", [])
        if isinstance(matched_skills, str):
            try:
                matched_skills = json.loads(matched_skills)
            except Exception:
                matched_skills = []

        job_title = job.get("title", "未知岗位") if job else "未知岗位"
        company = job.get("company", "") if job else ""

        rec_emoji = {"强推": "🔥", "推荐": "✅", "可考虑": "🤔", "不推荐": "❌"}.get(rec, "❓")

        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content":
                f"**{candidate_name}** — {score*100:.0f}% {rec_emoji}{rec}\n"
                f"岗位: {job_title} @ {company}"}},
        ]

        if matched_skills:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content":
                f"**匹配技能**: {' | '.join(matched_skills[:8])}"}})

        if strengths:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content":
                f"**优势**:\n" + "\n".join(f"• {s}" for s in strengths[:3])}})

        elements.append({"tag": "hr"})
        elements.append({
            "tag": "action",
            "actions": [
                {"tag": "button", "text": {"tag": "plain_text", "content": "👍 推荐"},
                 "type": "primary", "value": {"action": "like", "candidate_id": match.get("candidate_id", "")}},
                {"tag": "button", "text": {"tag": "plain_text", "content": "📋 详情"},
                 "type": "default", "value": {"action": "detail", "candidate_id": match.get("candidate_id", "")}},
                {"tag": "button", "text": {"tag": "plain_text", "content": "💬 已联系"},
                 "type": "default", "value": {"action": "contact", "candidate_id": match.get("candidate_id", "")}},
            ]
        })

        return {
            "config": {"wide_screen_mode": True},
            "header": {"title": {"tag": "plain_text", "content": f"🎯 新匹配推荐 — {candidate_name}"},
                       "template": "blue"},
            "elements": elements,
        }
