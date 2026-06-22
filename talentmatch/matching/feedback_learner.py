"""Bradley-Terry feedback learner — turns hiring feedback into weight updates.

This module closes the loop between recruiter feedback (card actions) and the
scoring weights used by UnifiedMatchEngine. It is designed to work with the
existing storage schema without requiring a full storage-layer migration:

- A `weight_history` table is created lazily on first use.
- Winner/loser pairs are derived from `interview_scheduled` (winner) vs
  `not_interested` (loser) feedback records for the same job.
- Per-dimension scores are read from the existing `matches` table columns.

The learner is invoked periodically from `app/__init__.py`.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from loguru import logger

from matching.unified_engine import UnifiedMatchEngine, DEFAULT_WEIGHTS


# Map the columns available in the existing `matches` table to the dimension
# names used by UnifiedMatchEngine. Columns that do not have a direct mapping
# are filled with the overall_score as a fallback so that BT still has signal.
_MATCH_TO_DIMENSION = {
    "skill_score": "skill_match",
    "experience_score": "experience",
    "education_score": "education",
    "project_score": "stability",
    "signal_score": "industry_alignment",
}


def _ensure_weight_history_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS weight_history (
            id TEXT PRIMARY KEY,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            sample_count INTEGER DEFAULT 0,
            old_weights TEXT DEFAULT '{}',
            new_weights TEXT DEFAULT '{}',
            note TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_weight_history_updated
        ON weight_history(updated_at)
        """
    )


class FeedbackLearner:
    """Learn scoring weights from explicit recruiter feedback.

    Args:
        storage: A storage backend instance (e.g. storage.sqlite_backend.SqliteBackend
            or storage.db.Storage). The backend must expose `_get_conn()` and
            `db_path`, and standard match/feedback read/write methods.
        engine: UnifiedMatchEngine instance. If None, a fresh engine is created.
        lookback_days: How far back to read feedback records.
        min_samples: Minimum number of winner/loser pairs required before weights
            are actually updated.
    """

    def __init__(
        self,
        storage,
        engine: Optional[UnifiedMatchEngine] = None,
        lookback_days: int = 30,
        min_samples: int = 3,
    ):
        self.storage = storage
        self.engine = engine or UnifiedMatchEngine()
        self.lookback_days = lookback_days
        self.min_samples = min_samples

    def learn(self, learning_rate: float = 0.01) -> Dict:
        """Run one learning iteration and return a summary."""
        pairs = self._build_pairs()
        if len(pairs) < self.min_samples:
            return {
                "status": "skipped",
                "reason": "insufficient_pairs",
                "pairs_found": len(pairs),
                "min_required": self.min_samples,
            }

        old_weights = dict(self.engine.weights)
        for winner_id, loser_id, job_id in pairs:
            winner_scores, loser_scores = self._get_dimension_scores(winner_id, loser_id, job_id)
            if winner_scores and loser_scores:
                self.engine.record_feedback(
                    winner_id=winner_id,
                    loser_id=loser_id,
                    dimension="overall",
                    winner_scores=winner_scores,
                    loser_scores=loser_scores,
                )


        self.engine.apply_feedback(learning_rate=learning_rate)
        self.engine.save_weights()
        self._save_weight_history(old_weights, self.engine.weights, len(pairs))

        return {
            "status": "updated",
            "pairs_used": len(pairs),
            "old_weights": old_weights,
            "new_weights": dict(self.engine.weights),
        }

    def _build_pairs(self) -> List[Tuple[str, str, Optional[str]]]:
        """Construct winner/loser candidate pairs from recent feedback.

        Winner = candidate with `interview_scheduled` feedback.
        Loser  = candidate with `not_interested` feedback for the same job.
        Job is resolved from the feedback_text JSON if present, otherwise from
        the most recent match record for that candidate.
        """
        winners = self._get_feedback_entities("interview_scheduled")
        losers = self._get_feedback_entities("not_interested")
        if not winners or not losers:
            return []

        pairs: List[Tuple[str, str, Optional[str]]] = []
        # Pair each winner with the most recent loser that shares a job.
        # If job cannot be resolved, skip to avoid noisy updates.
        seen = set()
        for w_cid, w_job in winners:
            for l_cid, l_job in losers:
                if w_cid == l_cid:
                    continue
                if w_job and l_job and w_job == l_job:
                    key = (w_cid, l_cid, w_job)
                    if key not in seen:
                        pairs.append((w_cid, l_cid, w_job))
                        seen.add(key)
                    break
        return pairs

    def _get_feedback_entities(self, feedback_type: str) -> List[Tuple[str, Optional[str]]]:
        """Return [(candidate_id, job_id_or_none), ...] for a feedback type."""
        conn = self.storage._get_conn()
        try:
            _ensure_weight_history_table(conn)
            rows = conn.execute(
                """
                SELECT entity_id, feedback_text, created_at
                FROM feedback
                WHERE feedback_type = ?
                  AND created_at >= datetime('now', ?)
                ORDER BY created_at DESC
                """,
                (feedback_type, f"-{self.lookback_days} days"),
            ).fetchall()
        finally:
            conn.close()

        results: List[Tuple[str, Optional[str]]] = []
        for row in rows:
            candidate_id = row["entity_id"]
            job_id = self._extract_job_id(row["feedback_text"])
            if not job_id:
                # Fallback: most recent match for this candidate
                matches = self.storage.get_candidate_matches(candidate_id)
                if matches:
                    job_id = matches[0].get("job_id")
            if candidate_id:
                results.append((candidate_id, job_id))
        return results

    @staticmethod
    def _extract_job_id(feedback_text: str) -> Optional[str]:
        if not feedback_text:
            return None
        try:
            data = json.loads(feedback_text)
            if isinstance(data, dict):
                return data.get("job_id") or data.get("jobId") or data.get("job")
        except (json.JSONDecodeError, TypeError):
            pass
        return None

    def _get_dimension_scores(
        self, winner_id: str, loser_id: str, job_id: Optional[str]
    ) -> Tuple[Optional[Dict[str, float]], Optional[Dict[str, float]]]:
        """Return per-dimension scores for winner and loser from match records."""
        winner_match = self._find_match(winner_id, job_id)
        loser_match = self._find_match(loser_id, job_id)
        if not winner_match or not loser_match:
            return None, None
        return self._match_to_dims(winner_match), self._match_to_dims(loser_match)

    def _find_match(self, candidate_id: str, job_id: Optional[str]) -> Optional[Dict]:
        matches = self.storage.get_candidate_matches(candidate_id)
        if not matches:
            return None
        if job_id:
            for m in matches:
                if m.get("job_id") == job_id:
                    return m
        # Fallback to highest overall score match
        return max(matches, key=lambda m: m.get("overall_score", 0) or 0)

    @staticmethod
    def _match_to_dims(match: Dict) -> Dict[str, float]:
        """Map a match row to UnifiedMatchEngine dimension scores."""
        dims: Dict[str, float] = {}
        overall = match.get("overall_score") or 0.0
        for col, dim in _MATCH_TO_DIMENSION.items():
            val = match.get(col)
            dims[dim] = float(val) if val is not None else float(overall)
        # Fill dimensions not covered by match columns with the overall score
        for dim in DEFAULT_WEIGHTS:
            dims.setdefault(dim, float(overall))
        return dims

    def _save_weight_history(
        self, old_weights: Dict[str, float], new_weights: Dict[str, float], sample_count: int
    ) -> None:
        conn = self.storage._get_conn()
        try:
            _ensure_weight_history_table(conn)
            version = self.engine.weight_version
            now = datetime.now().isoformat()
            conn.execute(
                """
                INSERT INTO weight_history (id, updated_at, sample_count, old_weights, new_weights, note)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    now,
                    sample_count,
                    json.dumps(old_weights, ensure_ascii=False),
                    json.dumps(new_weights, ensure_ascii=False),
                    f"BT feedback update from {sample_count} pairs (version {version})",
                ),
            )
            # Close any open experiment period and start a new one
            conn.execute(
                """
                UPDATE bt_experiment_periods
                SET ended_at = ?
                WHERE ended_at = ''
                """,
                (now,),
            )
            conn.execute(
                """
                INSERT INTO bt_experiment_periods (id, weight_version, started_at, weights, sample_count)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    version,
                    now,
                    json.dumps(new_weights, ensure_ascii=False),
                    sample_count,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def get_weight_history(self, limit: int = 50) -> List[Dict]:
        """Return recent weight updates for admin/debugging."""
        conn = self.storage._get_conn()
        try:
            _ensure_weight_history_table(conn)
            rows = conn.execute(
                """
                SELECT * FROM weight_history
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def run_feedback_learning(storage, lookback_days: int = 30, min_samples: int = 3) -> Dict:
    """Convenience entry point used by the scheduler."""
    learner = FeedbackLearner(storage=storage, lookback_days=lookback_days, min_samples=min_samples)
    return learner.learn()
