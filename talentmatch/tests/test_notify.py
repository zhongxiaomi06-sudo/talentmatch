"""Tests for active push notification system"""
from __future__ import annotations
import json
import os
import sys
import time
import unittest
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from notify.matcher_notifier import MatcherNotifier
from notify.batch_notifier import BatchNotifier


class MockStorage:
    """Mock storage for testing notifications"""

    def __init__(self):
        self.candidates = {}
        self.jobs = {}
        self.matches = []

    def get_recent_matches(self, days=7, limit=50):
        return self.matches

    def get_job(self, job_id):
        return self.jobs.get(job_id)

    def get_candidate(self, cid):
        return self.candidates.get(cid)

    def save_feedback(self, *args, **kwargs):
        return "mock_feedback_id"


class MockFeishu:
    """Mock Feishu client for testing notifications"""

    def __init__(self):
        self.sent_cards = []

    def send_card(self, target, card, direct_message=False):
        self.sent_cards.append({"target": target, "card": card, "dm": direct_message})
        return True


class TestMatcherNotifier(unittest.TestCase):
    """Test match notification system"""

    def setUp(self):
        self.storage = MockStorage()
        self.feishu = MockFeishu()
        self.notifier = MatcherNotifier(
            storage=self.storage,
            feishu=self.feishu,
            interval_seconds=1,
            min_score=0.7,
        )

    def test_initial_state(self):
        """Notifier starts with empty notified set"""
        self.assertEqual(len(self.notifier._notified_ids), 0)
        self.assertFalse(self.notifier._running)

    def test_start_stop(self):
        """Notifier can be started and stopped"""
        self.notifier.start()
        self.assertTrue(self.notifier._running)
        self.assertIsNotNone(self.notifier._thread)
        self.notifier.stop()
        self.assertFalse(self.notifier._running)

    def test_no_notification_for_low_score(self):
        """Matches below min_score are not notified"""
        self.storage.matches = [
            {"id": "m1", "candidate_name": "Low Score", "overall_score": 0.5, "job_id": "j1"}
        ]
        self.storage.jobs["j1"] = {"title": "Engineer", "company": "Co", "owner_id": ""}
        self.notifier._scan_and_notify()
        self.assertEqual(len(self.feishu.sent_cards), 0)

    def test_notification_for_high_score(self):
        """Matches above min_score trigger notification"""
        self.storage.matches = [
            {"id": "m1", "candidate_name": "High Score", "overall_score": 0.85,
             "recommendation": "推荐", "job_id": "j1", "candidate_id": "c1",
             "matched_skills": ["Python", "Go"], "strengths": ["Strong background"]}
        ]
        self.storage.jobs["j1"] = {"title": "Senior Engineer", "company": "Tech Co", "owner_id": "user1"}
        self.notifier._scan_and_notify()
        self.assertEqual(len(self.feishu.sent_cards), 1)  # No send for empty owner_id
        # But should have been added to notified_ids
        self.assertIn("m1", self.notifier._notified_ids)

    def test_dedup_notifications(self):
        """Same match is not notified twice"""
        match = {"id": "m1", "candidate_name": "Test", "overall_score": 0.9, "job_id": "j1"}
        self.storage.matches = [match]
        self.storage.jobs["j1"] = {"title": "Job", "company": "Co", "owner_id": "user1"}
        
        # First scan
        self.notifier._scan_and_notify()
        first_count = len(self.feishu.sent_cards)
        
        # Second scan - should not re-notify
        self.notifier._scan_and_notify()
        self.assertEqual(len(self.feishu.sent_cards), first_count)

    def test_build_notification_card_structure(self):
        """Notification card has valid structure"""
        match = {"candidate_name": "张三", "overall_score": 0.92, "recommendation": "强推",
                 "matched_skills": ["Python", "TensorFlow"], "strengths": ["5年经验"],
                 "candidate_id": "c1"}
        job = {"title": "AI Engineer", "company": "ByteDance"}
        card = self.notifier._build_notification_card(match, job)
        self.assertIsNotNone(card)
        self.assertIn("header", card)
        self.assertIn("elements", card)
        # Should have action buttons
        elements = card["elements"]
        action_count = sum(1 for e in elements if e.get("tag") == "action")
        self.assertGreater(action_count, 0)

    def test_notification_without_job(self):
        """Notification works when job is not found"""
        match = {"candidate_name": "Test", "overall_score": 0.8, "job_id": "nonexistent"}
        card = self.notifier._build_notification_card(match, None)
        self.assertIsNotNone(card)


class TestBatchNotifier(unittest.TestCase):
    """Test batch processing notifications"""

    def setUp(self):
        self.feishu = MockFeishu()
        self.notifier = BatchNotifier(storage=None, feishu=self.feishu)

    def test_batch_complete_all_success(self):
        """Batch completion card shows all successes"""
        results = [
            {"status": "ok", "name": "张三", "candidate_id": "c1"},
            {"status": "ok", "name": "李四", "candidate_id": "c2"},
        ]
        self.notifier.notify_batch_complete("chat_1", results, 3.5)
        self.assertEqual(len(self.feishu.sent_cards), 1)
        card = self.feishu.sent_cards[0]
        self.assertEqual(card["target"], "chat_1")

    def test_batch_with_failures(self):
        """Batch completion card shows failures"""
        results = [
            {"status": "ok", "name": "张三"},
            {"status": "error", "name": "bad.pdf", "error": "Failed to parse"},
        ]
        self.notifier.notify_batch_complete("chat_1", results, 5.0)
        self.assertEqual(len(self.feishu.sent_cards), 1)

    def test_single_complete_success(self):
        """Single completion card for successful parse"""
        result = {"status": "ok", "name": "张三", "candidate_id": "c1"}
        self.notifier.notify_single_complete("chat_1", result)
        self.assertEqual(len(self.feishu.sent_cards), 1)

    def test_single_complete_failure(self):
        """Single completion card for failed parse"""
        result = {"status": "error", "name": "bad.pdf", "error": "Cannot read PDF"}
        self.notifier.notify_single_complete("chat_1", result)
        self.assertEqual(len(self.feishu.sent_cards), 1)

    def test_no_feishu_returns_false(self):
        """Without feishu client, notify returns False"""
        notifier = BatchNotifier(storage=None, feishu=None)
        result = notifier.notify_batch_complete("chat_1", [])
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
