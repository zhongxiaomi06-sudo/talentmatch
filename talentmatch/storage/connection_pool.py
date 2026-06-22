"""Lightweight SQLite connection pool for single-server deployments.

SQLite handles concurrency best with WAL mode and short-lived connections. This
pool keeps a bounded set of connections open to avoid the overhead of repeatedly
opening the same file. Connections are returned to the pool on `close()` rather
than being destroyed.

The pool is thread-local: each thread gets its own connection, which avoids
SQLite threading issues while still reusing connections within a thread.
"""
from __future__ import annotations

import sqlite3
import threading
from typing import Dict, Optional

from loguru import logger


class PooledConnection:
    """Wrapper that returns the connection to its pool on close()."""

    def __init__(self, conn: sqlite3.Connection, pool: "SQLiteConnectionPool"):
        self._conn = conn
        self._pool = pool
        self._closed = False

    def __getattr__(self, name: str):
        return getattr(self._conn, name)

    def close(self):
        if not self._closed:
            self._closed = True
            self._pool._release(self._conn)

    def __enter__(self):
        return self._conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


class SQLiteConnectionPool:
    """Bounded, thread-local SQLite connection pool.

    Args:
        db_path: Path to SQLite file.
        setup: Callable applied to new connections (e.g. PRAGMA setup).
        max_size: Maximum number of idle connections to keep per thread.
    """

    def __init__(self, db_path: str, setup=None, max_size: int = 5):
        self.db_path = db_path
        self._setup = setup
        self._max_size = max(max_size, 1)
        self._local = threading.local()
        self._lock = threading.Lock()

    def _ensure_local_state(self) -> None:
        if not hasattr(self._local, "active"):
            self._local.active = 0
            self._local.idle: list[sqlite3.Connection] = []

    def get(self) -> PooledConnection:
        self._ensure_local_state()
        conn: Optional[sqlite3.Connection] = None
        with self._lock:
            if self._local.idle:
                conn = self._local.idle.pop()
        if conn is None:
            conn = sqlite3.connect(self.db_path)
            if self._setup:
                self._setup(conn)
            logger.debug(f"Created new SQLite connection for {self.db_path}")
        self._local.active += 1
        return PooledConnection(conn, self)

    def _release(self, conn: sqlite3.Connection) -> None:
        self._ensure_local_state()
        self._local.active = max(0, self._local.active - 1)
        with self._lock:
            if len(self._local.idle) < self._max_size:
                self._local.idle.append(conn)
                return
        try:
            conn.close()
        except Exception:
            pass

    def close_all(self) -> None:
        """Close all idle connections in the current thread."""
        self._ensure_local_state()
        with self._lock:
            idle = self._local.idle
            self._local.idle = []
        for conn in idle:
            try:
                conn.close()
            except Exception:
                pass


# Global pool registry keyed by db_path
_pools: Dict[str, SQLiteConnectionPool] = {}
_pool_lock = threading.Lock()


def get_pool(db_path: str, setup=None, max_size: int = 5) -> SQLiteConnectionPool:
    """Get or create a connection pool for a database path."""
    with _pool_lock:
        pool = _pools.get(db_path)
        if pool is None:
            pool = SQLiteConnectionPool(db_path, setup=setup, max_size=max_size)
            _pools[db_path] = pool
        return pool


def clear_pools() -> None:
    """Close all registered pools. Useful in tests."""
    global _pools
    with _pool_lock:
        for pool in _pools.values():
            pool.close_all()
        _pools = {}
