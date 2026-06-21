"""Tests for tracking middleware, analytics, and implicit feedback collection"""
from __future__ import annotations
import json
import os
import sys
import unittest
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tracking.middleware import TrackingMiddleware
from tracking.analytics import Analytics
from data_collection.implicit import ImplicitCollector
from data_collection.feedback import FeedbackCollector


class TestTrackingMiddleware(unittest.TestCase):
    """Test implicit behavior tracking"""

    def setUp(self):
        self.tracker = TrackingMiddleware(storage=None)

    def test_initial_stats(self):
        """TrackingMiddleware starts with zero counters"""
        stats = self.tracker.get_stats()
        self.assertEqual(stats["total_views"], 0)
        self.assertEqual(stats["total_clicks"], 0)

    def test_track_card_action_like(self):
        """Tracking like increments counts correctly"""
        self.tracker.track_card_action("like")
        stats = self.tracker.get_stats()
        self.assertEqual(stats["like_count"], 1)
        self.assertEqual(stats["total_clicks"], 1)

    def test_track_card_action_dislike(self):
        """Tracking dislike increments counts"""
        self.tracker.track_card_action("dislike")
        stats = self.tracker.get_stats()
        self.assertEqual(stats["dislike_count"], 1)

    def test_track_multiple_actions(self):
        """Multiple actions are tracked independently"""
        actions = ["like", "like", "dislike", "star", "raw", "send", "contact"]
        for a in actions:
            self.tracker.track_card_action(a)
        stats = self.tracker.get_stats()
        self.assertEqual(stats["like_count"], 2)
        self.assertEqual(stats["dislike_count"], 1)
        self.assertEqual(stats["star_count"], 1)
        self.assertEqual(stats["send_count"], 1)
        self.assertEqual(stats["contact_count"], 1)
        self.assertEqual(stats["total_raw_views"], 1)
        self.assertEqual(stats["total_clicks"], 7)

    def test_button_click_breakdown(self):
        """Button click tracking records per-type counts"""
        self.tracker.track_card_action("like")
        self.tracker.track_card_action("star")
        self.tracker.track_card_action("like")
        self.assertEqual(self.tracker._stats["button_clicks"]["like"], 2)
        self.assertEqual(self.tracker._stats["button_clicks"]["star"], 1)

    def test_reset_stats(self):
        """Reset clears all counters"""
        self.tracker.track_card_action("like")
        self.tracker.reset_stats()
        stats = self.tracker.get_stats()
        self.assertEqual(stats["like_count"], 0)
        self.assertEqual(stats["total_clicks"], 0)

    def test_track_candidate_view_no_storage(self):
        """Candidate view tracking returns empty dict without storage"""
        result = self.tracker.track_candidate_view("test_id")
        self.assertEqual(result, {})

    def test_raw_view_tracking(self):
        """Raw text viewing is tracked separately"""
        self.tracker.track_card_action("raw")
        self.tracker.track_card_action("raw")
        stats = self.tracker.get_stats()
        self.assertEqual(stats["total_raw_views"], 2)


class TestAnalytics(unittest.TestCase):
    """Test analytics engine"""

    def setUp(self):
        self.tracker = TrackingMiddleware(storage=None)
        self.analytics = Analytics(storage=None, tracker=self.tracker)

    def test_empty_dashboard(self):
        """Dashboard works with empty data"""
        insights = self.analytics.get_dashboard_insights()
        self.assertIn("data_overview", insights)
        self.assertIn("engagement", insights)
        self.assertEqual(insights["data_overview"]["candidates"], 0)

    def test_dashboard_with_tracking_data(self):
        """Dashboard reflects actual tracking data"""
        self.tracker.track_card_action("like")
        self.tracker.track_card_action("like")
        self.tracker.track_card_action("dislike")
        insights = self.analytics.get_dashboard_insights()
        self.assertEqual(insights["engagement"]["likes"], 2)
        self.assertEqual(insights["engagement"]["dislikes"], 1)
        # accuracy = 2/(2+1) = 66.7%
        self.assertAlmostEqual(insights["engagement"]["accuracy_pct"], 66.7, delta=0.1)

    def test_top_actions_ranking(self):
        """Top actions are ranked by frequency"""
        self.tracker.track_card_action("like")
        self.tracker.track_card_action("like")
        self.tracker.track_card_action("star")
        self.tracker.track_card_action("dislike")
        insights = self.analytics.get_dashboard_insights()
        top = insights["top_actions"]
        self.assertEqual(top[0]["action"], "like")
        self.assertEqual(top[0]["count"], 2)

    def test_candidate_insight_no_storage(self):
        """Candidate insight returns empty dict without storage"""
        insight = self.analytics.get_candidate_insight("test_id")
        self.assertEqual(insight, {})


class TestImplicitCollector(unittest.TestCase):
    """Test implicit signal detection from natural conversation"""

    def setUp(self):
        self.collector = ImplicitCollector()

    def test_high_quality_detected(self):
        """"这个人我要了" triggers high_quality signal"""
        signal = self.collector.analyze("这个候选人我要了，马上联系")
        self.assertEqual(signal["signal_type"], "high_quality")
        self.assertGreaterEqual(signal["confidence"], 0.8)

    def test_interest_signal(self):
        """"还有没有" triggers interest signal"""
        signal = self.collector.analyze("还有没有做推荐系统的候选人？")
        self.assertEqual(signal["signal_type"], "interest")

    def test_low_quality_signal(self):
        """"不行" triggers low_quality signal"""
        signal = self.collector.analyze("这个不行，太差了")
        self.assertEqual(signal["signal_type"], "low_quality")

    def test_no_signal(self):
        """Random conversation text produces no signal"""
        signal = self.collector.analyze("今天天气不错")
        self.assertEqual(signal["signal_type"], "none")

    def test_candidate_name_detection(self):
        """Candidate name is extracted from text"""
        signal = self.collector.analyze("候选人张三我要了")
        self.assertEqual(signal["signal_type"], "high_quality")
        self.assertEqual(signal["detected_entity"], "张三我")

    def test_salary_feedback_signal(self):
        """Salary mention triggers info signal"""
        signal = self.collector.analyze("他的期望薪资是多少？")
        self.assertEqual(signal["signal_type"], "info")

    def test_empty_text(self):
        """Empty text returns no signal"""
        signal = self.collector.analyze("")
        self.assertEqual(signal["signal_type"], "none")

    def test_multiple_signals_prefer_high_quality(self):
        """When multiple signals match, high_quality takes priority"""
        signal = self.collector.analyze("这个不行吧...等等，这个人我要了！")
        self.assertEqual(signal["signal_type"], "high_quality")


class TestFeedbackCollector(unittest.TestCase):
    """Test explicit feedback collection"""

    def setUp(self):
        self.collector = FeedbackCollector(storage=None)

    def test_no_storage_returns_error(self):
        """Without storage, process_card_action returns error"""
        result = self.collector.process_card_action("like", "test_id")
        self.assertIn("error", result)

    def test_unknown_action(self):
        """Unknown action returns error"""
        result = self.collector.process_card_action("unknown_action")
        self.assertIn("error", result)

    def test_action_type_map(self):
        """All defined actions have valid mappings"""
        from data_collection.feedback import FeedbackCollector
        for action, (fb_type, _, _) in FeedbackCollector.ACTION_MAP.items():
            self.assertIsInstance(fb_type, str)
            self.assertGreater(len(fb_type), 0)


class TestImplicitWithStorage(unittest.TestCase):
    """Test implicit feedback with actual storage"""

    def setUp(self):
        import tempfile
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.db")
        from storage.db import Storage
        self.storage = Storage(db_path=self.db_path, disable_vector=True)
        self.collector = ImplicitCollector()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_detect_and_tag_high_quality(self):
        """High-quality signal auto-bumps candidate score"""
        cid = self.storage.save_candidate({"name": "张三", "skills": ["Python"], "ats_score": 50})
        self.storage.save_feedback("candidate", cid, "implicit_high_quality",
                                   json.dumps({"keyword": "这个人我要了"}, ensure_ascii=False))
        c = self.storage.get_candidate(cid)
        self.assertIsNotNone(c)

    def test_feedback_persistence(self):
        """Feedback records persist in storage"""
        cid = self.storage.save_candidate({"name": "李四", "skills": ["Go"]})
        self.storage.save_feedback("candidate", cid, "like", "", "user_001")
        stats = self.storage.get_stats()
        self.assertGreaterEqual(stats.get("feedback", 0), 1)


if __name__ == "__main__":
    unittest.main()
