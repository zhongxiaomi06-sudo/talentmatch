"""Explicit feedback collection — enhanced card button handlers and feedback storage."""
from __future__ import annotations
from typing import Optional
from loguru import logger


class FeedbackCollector:
    """Enhanced feedback collection — wraps storage.save_feedback with richer data."""

    # Button action → feedback type mapping
    ACTION_MAP = {
        "like": ("like", "accuracy", 1.0),
        "dislike": ("dislike", "accuracy", -1.0),
        "star": ("star", "priority", 1.0),
        "unstar": ("unstar", "priority", 0.0),
        "send": ("sent_to_client", "action", 1.0),
        "contact": ("contacted", "action", 1.0),
        "interview": ("interview_scheduled", "action", 1.0),
        "not_interested": ("not_interested", "quality", -1.0),
    }

    def __init__(self, storage=None):
        self.storage = storage

    def process_card_action(self, action_type: str, entity_id: str = "",
                            user_id: str = "", extra_data: dict = None) -> dict:
        """Process a card button click and save structured feedback.
        
        Returns updated entity state and feedback record.
        """
        if not self.storage:
            return {"error": "no storage"}

        mapping = self.ACTION_MAP.get(action_type)
        if not mapping:
            logger.warning(f"Unknown card action: {action_type}")
            return {"error": f"unknown action: {action_type}"}

        fb_type, fb_category, fb_weight = mapping
        fb_text = json.dumps(extra_data or {}, ensure_ascii=False)

        # Save feedback record
        feedback_id = self.storage.save_feedback(
            entity_type="candidate",
            entity_id=entity_id,
            feedback_type=fb_type,
            feedback_text=fb_text,
            user_id=user_id,
        )

        # Update candidate quality score based on feedback
        if action_type in ("like", "star", "send"):
            self._bump_quality_score(entity_id, fb_weight)
        elif action_type in ("dislike", "not_interested"):
            self._bump_quality_score(entity_id, -abs(fb_weight))

        return {
            "feedback_id": feedback_id,
            "action": action_type,
            "category": fb_category,
            "weight": fb_weight,
            "entity_id": entity_id,
        }

    def _bump_quality_score(self, entity_id: str, delta: float) -> None:
        """Update the candidate's quality score based on feedback."""
        if not self.storage or not entity_id:
            return
        candidate = self.storage.get_candidate(entity_id)
        if not candidate:
            return

        current = candidate.get("ats_score", 50.0)
        if isinstance(current, str):
            try:
                current = float(current)
            except (ValueError, TypeError):
                current = 50.0

        new_score = max(0.0, min(100.0, current + delta * 5))
        self.storage.update_candidate(entity_id, {"ats_score": new_score})

    def get_feedback_summary(self, entity_id: str) -> dict:
        """Get aggregated feedback for an entity."""
        if not self.storage:
            return {}
        # We'd need a storage method for this
        return {"entity_id": entity_id, "note": "use storage.get_candidate_feedback()"}


import json
