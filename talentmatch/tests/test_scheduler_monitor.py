"""Tests for the scheduler monitor."""
from __future__ import annotations
import asyncio
import unittest

from app.scheduler_monitor import SchedulerMonitor


class TestSchedulerMonitor(unittest.TestCase):
    """Test scheduler monitor tracking."""

    def test_register_creates_status(self):
        monitor = SchedulerMonitor()
        status = monitor.register("task-a")
        self.assertEqual(status.name, "task-a")
        self.assertEqual(status.run_count, 0)

    def test_wrap_tracks_success(self):
        monitor = SchedulerMonitor()

        async def good_task():
            pass

        wrapped = monitor.wrap("good", good_task)
        asyncio.run(wrapped())
        snapshot = monitor.snapshot()
        self.assertEqual(snapshot["good"]["run_count"], 1)
        self.assertEqual(snapshot["good"]["error_count"], 0)
        self.assertEqual(snapshot["good"]["last_error"], "")
        self.assertTrue(snapshot["good"]["healthy"])

    def test_wrap_tracks_failure(self):
        monitor = SchedulerMonitor()

        async def bad_task():
            raise ValueError("boom")

        wrapped = monitor.wrap("bad", bad_task)
        with self.assertRaises(ValueError):
            asyncio.run(wrapped())
        snapshot = monitor.snapshot()
        self.assertEqual(snapshot["bad"]["run_count"], 1)
        self.assertEqual(snapshot["bad"]["error_count"], 1)
        self.assertIn("boom", snapshot["bad"]["last_error"])
        self.assertFalse(snapshot["bad"]["healthy"])

    def test_snapshot_is_json_serializable(self):
        monitor = SchedulerMonitor()

        async def task():
            pass

        asyncio.run(monitor.wrap("x", task)())
        snapshot = monitor.snapshot()
        self.assertIsInstance(snapshot, dict)
        self.assertIn("x", snapshot)
        self.assertIn("last_run_ago_seconds", snapshot["x"])


if __name__ == "__main__":
    unittest.main()
