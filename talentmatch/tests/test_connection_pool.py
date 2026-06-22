"""Tests for the SQLite connection pool."""
from __future__ import annotations
import os
import sqlite3
import tempfile
import unittest

from storage.connection_pool import SQLiteConnectionPool, get_pool, clear_pools


class TestSQLiteConnectionPool(unittest.TestCase):
    """Test connection pool behavior."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.db")

        def setup(conn):
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")

        self.pool = SQLiteConnectionPool(
            self.db_path,
            setup=setup,
            max_size=2,
        )

    def tearDown(self):
        self.pool.close_all()
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_connection_is_reused(self):
        """Closing a pooled connection returns it to the pool."""
        c1 = self.pool.get()
        raw1 = c1._conn
        c1.close()
        c2 = self.pool.get()
        self.assertIs(c2._conn, raw1)
        c2.close()

    def test_pool_respects_max_size(self):
        """Pool only keeps max_size idle connections."""
        conns = [self.pool.get() for _ in range(3)]
        raw = [c._conn for c in conns]
        for c in conns:
            c.close()
        # With max_size=2, at most 2 connections should be idle
        idle = self.pool._local.idle
        self.assertLessEqual(len(idle), 2)

    def test_pool_query_works(self):
        """Pooled connections can execute SQL."""
        conn = self.pool.get()
        conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO t VALUES (1)")
        conn.commit()
        row = conn.execute("SELECT * FROM t").fetchone()
        self.assertEqual(row["id"], 1)
        conn.close()

    def test_context_manager(self):
        """PooledConnection works as a context manager."""
        with self.pool.get() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS t2 (id INTEGER)")
            conn.commit()
        # After exiting, connection should be returned to pool
        self.assertEqual(self.pool._local.active, 0)

    def test_global_pool_registry(self):
        """get_pool returns the same pool for the same db_path."""
        clear_pools()
        p1 = get_pool(self.db_path)
        p2 = get_pool(self.db_path)
        self.assertIs(p1, p2)
        clear_pools()


if __name__ == "__main__":
    unittest.main()
