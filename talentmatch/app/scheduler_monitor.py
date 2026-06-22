"""Lightweight scheduler monitor for background asyncio tasks.

Tracks execution of background coroutines created in `app/__init__.py` and
exposes a status dict for the `/health/scheduler` endpoint.
"""
from __future__ import annotations

import time
import traceback
from dataclasses import dataclass, field
from typing import Callable, Dict

from loguru import logger


@dataclass
class TaskStatus:
    name: str
    last_run: float = 0.0
    last_error: str = ""
    run_count: int = 0
    error_count: int = 0


class SchedulerMonitor:
    """Global monitor for long-running background tasks."""

    def __init__(self):
        self._tasks: Dict[str, TaskStatus] = {}

    def register(self, name: str) -> TaskStatus:
        """Register a task before it starts."""
        status = TaskStatus(name=name)
        self._tasks[name] = status
        return status

    def wrap(self, name: str, coro_fn: Callable) -> Callable:
        """Wrap an async callable so its execution is tracked.

        Returns a new coroutine function that updates run_count / error_count.
        """
        status = self.register(name)

        async def tracked(*args, **kwargs):
            try:
                status.last_error = ""
                await coro_fn(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001
                status.error_count += 1
                status.last_error = f"{exc}\n{traceback.format_exc()}"
                logger.warning(f"Scheduled task '{name}' failed: {exc}")
                raise
            finally:
                status.last_run = time.time()
                status.run_count += 1

        return tracked

    def snapshot(self) -> Dict:
        """Return a JSON-serializable snapshot for health endpoints."""
        now = time.time()
        return {
            name: {
                "last_run": status.last_run,
                "last_run_ago_seconds": round(now - status.last_run, 1) if status.last_run else None,
                "last_error": status.last_error.splitlines()[0] if status.last_error else "",
                "run_count": status.run_count,
                "error_count": status.error_count,
                "healthy": status.error_count == 0 or status.last_error == "",
            }
            for name, status in self._tasks.items()
        }


# Singleton used by app lifespan and health endpoint
scheduler_monitor = SchedulerMonitor()
