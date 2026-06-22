"""Tests for the Bradley-Terry feedback learner."""
from __future__ import annotations
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from matching.feedback_learner import FeedbackLearner
from matching.unified_engine import UnifiedMatchEngine
from storage import init_storage


class TestFeedbackLearner(unittest.TestCase):
    """Test BT feedback learner end-to-end with a real SQLite backend."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.db")
        self.storage = init_storage(db_path=self.db_path)
        self.engine = UnifiedMatchEngine(weights={
            "skill_match": 0.25,
            "experience": 0.20,
            "education": 0.15,
            "stability": 0.15,
            "company_tier": 0.10,
            "ai_skill_bonus": 0.08,
            "salary_fit": 0.04,
            "industry_alignment": 0.02,
            "role_level_match": 0.01,
        })
        self.learner = FeedbackLearner(
            storage=self.storage, engine=self.engine, lookback_days=30, min_samples=1
        )

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _seed_match(self, candidate_id: str, job_id: str, overall_score: float,
                    skill_score: float = 0.5, experience_score: float = 0.5,
                    education_score: float = 0.5) -> None:
        self.storage.save_match({
            "candidate_id": candidate_id,
            "job_id": job_id,
            "overall_score": overall_score,
            "skill_score": skill_score,
            "experience_score": experience_score,
            "education_score": education_score,
            "project_score": 0.5,
            "signal_score": 0.5,
        })

    def test_extract_job_id_from_feedback_text(self):
        """Learner extracts job_id from feedback_text JSON."""
        job_id = self.learner._extract_job_id(json.dumps({"job_id": "job-123"}))
        self.assertEqual(job_id, "job-123")

    def test_no_pairs_returns_skipped(self):
        """Without feedback, learn() skips."""
        result = self.learner.learn()
        self.assertEqual(result["status"], "skipped")

    def test_pair_updates_weights(self):
        """One winner + one loser updates weights and records history."""
        # Seed two candidates and two matches for the same job
        self.storage.save_candidate({"id": "c-win", "name": "Winner", "ats_score": 50})
        self.storage.save_candidate({"id": "c-lose", "name": "Loser", "ats_score": 50})
        self.storage.save_job({"id": "job-1", "title": "Engineer"})

        # Winner has higher skill_score, loser lower → skill_match weight should rise.
        # Other dimensions are filled with overall_score, so winner < loser on those,
        # meaning skill_match is the only rewarded dimension.
        self._seed_match("c-win", "job-1", overall_score=0.50, skill_score=0.95, experience_score=0.5)
        self._seed_match("c-lose", "job-1", overall_score=0.90, skill_score=0.10, experience_score=0.5)

        # Record feedback
        self.storage.save_feedback(
            "candidate", "c-win", "interview_scheduled",
            json.dumps({"job_id": "job-1"}, ensure_ascii=False)
        )
        self.storage.save_feedback(
            "candidate", "c-lose", "not_interested",
            json.dumps({"job_id": "job-1"}, ensure_ascii=False)
        )

        old_weights = dict(self.engine.weights)
        result = self.learner.learn()
        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["pairs_used"], 1)

        new_weights = result["new_weights"]
        # skill_match should be rewarded because winner scored higher
        self.assertGreater(new_weights["skill_match"], old_weights["skill_match"])
        # Weights should remain normalized
        self.assertAlmostEqual(sum(new_weights.values()), 1.0, places=5)

        # Weight history should be persisted
        history = self.learner.get_weight_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["sample_count"], 1)

    def test_weight_normalization_after_update(self):
        """After applying feedback, weights still sum to 1 and respect floor."""
        self.storage.save_candidate({"id": "c1", "name": "A", "ats_score": 50})
        self.storage.save_candidate({"id": "c2", "name": "B", "ats_score": 50})
        self.storage.save_job({"id": "job-2", "title": "PM"})
        self._seed_match("c1", "job-2", overall_score=0.40, skill_score=0.95)
        self._seed_match("c2", "job-2", overall_score=0.95, skill_score=0.15)
        self.storage.save_feedback("candidate", "c1", "interview_scheduled", json.dumps({"job_id": "job-2"}))
        self.storage.save_feedback("candidate", "c2", "not_interested", json.dumps({"job_id": "job-2"}))

        result = self.learner.learn()
        self.assertEqual(result["status"], "updated")
        weights = result["new_weights"]
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=5)
        for v in weights.values():
            self.assertGreaterEqual(v, 0.02)


if __name__ == "__main__":
    unittest.main()
