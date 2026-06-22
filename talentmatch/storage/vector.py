"""Vector/semantic search shim now backed by SQLite FTS5.

ChromaDB has been removed due to CVE-2026-45829.  This module is kept for
backward compatibility; its methods delegate to SQLite FTS5 when a DB path is
available, otherwise they return empty results.
"""
from __future__ import annotations
import os
import sqlite3
from typing import List, Optional, Callable
from loguru import logger


class VectorSearch:
    """SQLite FTS5 backed semantic search (formerly ChromaDB)."""

    def __init__(self, persist_dir: str = "", host: str = "", port: int = 0, db_path: str = ""):
        # persist_dir/host/port are legacy ChromaDB args and are ignored.
        self.db_path = db_path or os.environ.get(
            "DB_PATH", "/opt/recruit-bot-v5/data/sqlite/recruit.db"
        )
        self._disabled = not self.db_path

    def _get_conn(self) -> Optional[sqlite3.Connection]:
        if self._disabled or not os.path.exists(self.db_path):
            return None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception as exc:
            logger.warning(f"VectorSearch SQLite connect failed: {exc}")
            return None

    @staticmethod
    def _build_fts_query(query: str) -> Optional[str]:
        parts = [w for w in query.split() if w.strip()]
        if not parts:
            return None
        return ' OR '.join(f'"{w}"' for w in parts)

    def upsert_candidate(self, cid: str, data: dict) -> None:
        # FTS index is maintained by triggers on the candidates table.
        pass

    def upsert_job(self, jid: str, data: dict) -> None:
        # FTS index is maintained by triggers on the jobs table.
        pass

    def delete_candidate(self, cid: str) -> None:
        # FTS index is maintained by triggers on the candidates table.
        pass

    def search_candidates(
        self, query: str, limit: int = 10, getter: Optional[Callable[[str], Optional[dict]]] = None
    ) -> List[dict]:
        conn = self._get_conn()
        if conn is None:
            return []
        fts_query = self._build_fts_query(query)
        if fts_query is None:
            return []
        try:
            rows = conn.execute(
                """SELECT c.* FROM candidates_fts f
                   JOIN candidates c ON c.rowid = f.rowid
                   WHERE candidates_fts MATCH ?
                   ORDER BY rank LIMIT ?""",
                (fts_query, limit),
            ).fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as exc:
            logger.warning(f"VectorSearch candidate FTS failed: {exc}")
            conn.close()
            return []

    def search_jobs(
        self, query: str, limit: int = 10, getter: Optional[Callable[[str], Optional[dict]]] = None
    ) -> List[dict]:
        conn = self._get_conn()
        if conn is None:
            return []
        fts_query = self._build_fts_query(query)
        if fts_query is None:
            return []
        try:
            rows = conn.execute(
                """SELECT j.* FROM jobs_fts f
                   JOIN jobs j ON j.rowid = f.rowid
                   WHERE jobs_fts MATCH ?
                   ORDER BY rank LIMIT ?""",
                (fts_query, limit),
            ).fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as exc:
            logger.warning(f"VectorSearch job FTS failed: {exc}")
            conn.close()
            return []
