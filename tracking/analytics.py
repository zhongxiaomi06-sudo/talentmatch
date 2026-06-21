"""Analytics — aggregates tracking data for dashboards and insights.
v2: now includes dwell time, reading depth, click-through analysis"""
from __future__ import annotations
from typing import Optional
from loguru import logger


class Analytics:
    """Analytics engine — computes useful metrics from raw tracking + feedback data."""

    def __init__(self, storage=None, tracker=None):
        self.storage = storage
        self.tracker = tracker

    def get_dashboard_insights(self) -> dict:
        """Get comprehensive dashboard data with engagement analytics."""
        stats = self.storage.get_stats() if self.storage else {}
        tracking = self.tracker.get_stats() if self.tracker else {}

        candidates = stats.get("candidates", 0)
        jobs = stats.get("active_jobs", 0)
        matches = stats.get("matches", 0)
        feedback_count = stats.get("feedback", 0)

        # Engagement metrics
        views = tracking.get("total_views", 0)
        likes = tracking.get("like_count", 0)
        dislikes = tracking.get("dislike_count", 0)
        stars = tracking.get("star_count", 0)
        sends = tracking.get("send_count", 0)
        contacts = tracking.get("contact_count", 0)
        clicks = tracking.get("total_clicks", 0)

        # ── Dwell time analytics ──
        dwell_total = tracking.get("dwell_seconds_total", 0)
        dwell_events = tracking.get("dwell_events", 0)
        avg_dwell = tracking.get("avg_dwell_seconds", 0)
        
        # ── Reading depth ──
        raw_reads = tracking.get("raw_text_read_count", 0)
        deep_read_rate = round(raw_reads / max(views, 1) * 100, 1) if views > 0 else 0

        # ── Click-through analysis ──
        quick_match_clicks = tracking.get("quick_match_click_count", 0)
        ats_detail_clicks = tracking.get("ats_detail_click_count", 0)

        # ── Accuracy ──
        total_feedback = likes + dislikes
        accuracy = round(likes / max(total_feedback, 1) * 100, 1) if total_feedback > 0 else None

        # ── Engagement per candidate ──
        views_per_candidate = round(views / max(candidates, 1), 1)

        # ── Action conversion ──
        total_actions = likes + dislikes + stars + sends + contacts
        conversion_rate = round(total_actions / max(views, 1) * 100, 1) if views > 0 else 0

        return {
            "data_overview": {
                "candidates": candidates,
                "active_jobs": jobs,
                "matches": matches,
                "feedback_count": feedback_count,
            },
            "engagement": {
                "total_views": views,
                "total_clicks": clicks,
                "likes": likes,
                "dislikes": dislikes,
                "stars": stars,
                "sends": sends,
                "contacts": contacts,
                "accuracy_pct": accuracy,
                "views_per_candidate": views_per_candidate,
                "action_conversion_rate_pct": conversion_rate,
            },
            "reading_depth": {
                "avg_dwell_seconds": avg_dwell,
                "total_dwell_minutes": round(dwell_total / 60, 1),
                "dwell_events": dwell_events,
                "raw_text_reads": raw_reads,
                "deep_read_rate_pct": deep_read_rate,
                "avg_dwell_description": self._describe_dwell(avg_dwell),
            },
            "feature_usage": {
                "quick_match_clicks": quick_match_clicks,
                "ats_detail_clicks": ats_detail_clicks,
                "most_clicked_button": self._get_top_actions(tracking)[0]["action"] if self._get_top_actions(tracking) else "none",
            },
            "top_actions": self._get_top_actions(tracking),
        }

    def _describe_dwell(self, avg_dwell: float) -> str:
        """Describe what the average dwell time means for user behavior."""
        if avg_dwell >= 60:
            return "深度阅读 — 猎头在仔细评估候选人"
        elif avg_dwell >= 20:
            return "认真浏览 — 猎头在比对信息"
        elif avg_dwell >= 10:
            return "快速浏览 — 猎头扫过关键字段"
        elif avg_dwell >= 3:
            return "浅层浏览 — 猎头只看了基本信息"
        else:
            return "扫视 — 猎头快速划过"

    def get_candidate_insight(self, candidate_id: str) -> dict:
        """Get engagement insights for a single candidate."""
        if not self.storage:
            return {}
        candidate = self.storage.get_candidate(candidate_id)
        if not candidate:
            return {}

        # Get real-time dwell data from tracking
        tracking_raw = candidate.get("_tracking", "{}")
        if isinstance(tracking_raw, str):
            import json
            try:
                td = json.loads(tracking_raw)
            except (json.JSONDecodeError, TypeError):
                td = {}
        else:
            td = {}

        # Get feedback
        feedback_list = []
        if hasattr(self.storage, "get_candidate_feedback"):
            feedback_list = self.storage.get_candidate_feedback(candidate_id)

        # Get matches
        matches = self.storage.get_candidate_matches(candidate_id) or []

        likes = sum(1 for f in feedback_list if f.get("feedback_type") == "like")
        dislikes = sum(1 for f in feedback_list if f.get("feedback_type") == "dislike")

        return {
            "candidate_id": candidate_id,
            "name": candidate.get("name", candidate.get("candidate_name", "")),
            "total_views": td.get("view_count", 0),
            "total_dwell_seconds": td.get("total_dwell_seconds", 0),
            "avg_dwell_seconds": td.get("avg_dwell_seconds", 0),
            "deep_reads": td.get("deep_read_count", 0),
            "skims": td.get("skim_count", 0),
            "glances": td.get("glance_count", 0),
            "repeat_interest": td.get("repeat_interest", False),
            "likes": likes,
            "dislikes": dislikes,
            "total_matches": len(matches),
            "best_match_score": max((m.get("overall_score", 0) for m in matches), default=0),
        }

    def _get_top_actions(self, tracking: dict) -> list:
        """Get most frequent card button actions."""
        clicks = tracking.get("button_clicks", {})
        sorted_actions = sorted(clicks.items(), key=lambda x: x[1], reverse=True)
        return [{"action": k, "count": v} for k, v in sorted_actions[:5]]
