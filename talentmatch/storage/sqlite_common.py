"""Shared SQLite utilities used by all SQLite storage backends.

This module is the first step toward unifying the three storage backends
(`storage/sqlite_backend.py`, `storage/db.py`, `matching/sqlite_backend.py`).
It centralizes connection handling, PRAGMA configuration, and row conversion
so that the concrete backends only need to implement business logic.
"""
from __future__ import annotations

import json
import os
import sqlite3
from typing import Optional

from loguru import logger


DEFAULT_DB_PATH = "/opt/recruit-bot/data/sqlite/recruit.db"


from .connection_pool import get_pool


def _configure_connection(conn: sqlite3.Connection) -> None:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")


def get_sqlite_connection(db_path: str) -> sqlite3.Connection:
    """Create or reuse a consistently configured SQLite connection.

    All production SQLite backends should use this helper to ensure:
    - WAL mode (concurrency)
    - Foreign keys enabled
    - 30s busy timeout (lock contention mitigation)
    - Row factory enabled

    If the environment variable ``DISABLE_SQLITE_POOL`` is set, a fresh
    connection is opened each time; otherwise a thread-local pool is used.
    """
    if os.environ.get("DISABLE_SQLITE_POOL"):
        conn = sqlite3.connect(db_path)
        _configure_connection(conn)
        return conn
    return get_pool(db_path, setup=_configure_connection).get()


def ensure_db_directory(db_path: str) -> None:
    """Ensure the parent directory for the SQLite file exists."""
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)


def row_to_dict(row: sqlite3.Row) -> dict:
    """Convert sqlite3.Row to dict, auto-parsing JSON fields."""
    d = dict(row)
    for key, val in d.items():
        if isinstance(val, str) and val.startswith(("[", "{")):
            try:
                d[key] = json.loads(val)
            except Exception:
                pass
    return d


class SQLiteBackendBase:
    """Base class for SQLite storage backends.

    Subclasses must implement `_init_db()` to create their schema, but can reuse
    `self._get_conn()` for connection handling.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.environ.get("DB_PATH", DEFAULT_DB_PATH)
        ensure_db_directory(self.db_path)

    def _get_conn(self) -> sqlite3.Connection:
        return get_sqlite_connection(self.db_path)

    def _row_to_dict(self, row: sqlite3.Row) -> dict:
        return row_to_dict(row)

    def _init_db(self) -> None:
        raise NotImplementedError("Subclasses must implement _init_db()")


def execute_script(conn: sqlite3.Connection, script: str) -> None:
    """Execute a DDL script inside an open connection and commit."""
    conn.executescript(script)
    conn.commit()
    logger.info("SQLite schema initialized/verified")


def close_connection(conn: Optional[sqlite3.Connection]) -> None:
    """Safely close a connection, ignoring errors."""
    try:
        if conn:
            conn.close()
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════════════
# Unified SQLite schema used by all active storage backends.
# This is the single source of truth for table definitions.
# ═══════════════════════════════════════════════════════════════════════════

UNIFIED_SCHEMA = """
    CREATE TABLE IF NOT EXISTS candidates (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL DEFAULT '',
        email TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        current_role TEXT DEFAULT '',
        current_company TEXT DEFAULT '',
        years_experience INTEGER DEFAULT 0,
        skills TEXT DEFAULT '[]',
        skills_classified TEXT DEFAULT '{}',
        education TEXT DEFAULT '[]',
        work_experience TEXT DEFAULT '[]',
        projects TEXT DEFAULT '[]',
        summary TEXT DEFAULT '',
        highlights TEXT DEFAULT '[]',
        career_stability TEXT DEFAULT '',
        tech_depth TEXT DEFAULT '',
        industry_tags TEXT DEFAULT '[]',
        role_level TEXT DEFAULT '',
        role_type TEXT DEFAULT '',
        ats_score REAL DEFAULT 0.0,
        salary_current TEXT DEFAULT '',
        salary_expected TEXT DEFAULT '',
        salary_expectation_low INTEGER DEFAULT 0,
        salary_expectation_high INTEGER DEFAULT 0,
        source_file TEXT DEFAULT '',
        raw_text TEXT DEFAULT '',
        owner_id TEXT DEFAULT '',
        source TEXT DEFAULT '',
        implicit_score REAL DEFAULT 0.0,
        location TEXT DEFAULT '',
        company_tier TEXT DEFAULT '',
        tags TEXT DEFAULT '[]',
        contact_notes TEXT DEFAULT '',
        last_contacted_at TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL DEFAULT '',
        company TEXT DEFAULT '',
        company_tier TEXT DEFAULT '',
        department TEXT DEFAULT '',
        location TEXT DEFAULT '',
        employment_type TEXT DEFAULT '',
        description TEXT DEFAULT '',
        required_skills TEXT DEFAULT '[]',
        preferred_skills TEXT DEFAULT '[]',
        min_years_experience INTEGER DEFAULT 0,
        max_years_experience INTEGER,
        education TEXT DEFAULT '',
        salary_range TEXT DEFAULT '',
        industry TEXT DEFAULT '',
        urgency TEXT DEFAULT '中',
        priority_level TEXT DEFAULT '',
        status TEXT DEFAULT 'active',
        owner_id TEXT DEFAULT '',
        source_url TEXT DEFAULT '',
        source TEXT DEFAULT '',
        key_selling_points TEXT DEFAULT '[]',
        hidden_requirements TEXT DEFAULT '[]',
        raw_text TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS matches (
        id TEXT PRIMARY KEY,
        job_id TEXT DEFAULT '',
        candidate_id TEXT DEFAULT '',
        overall_score REAL DEFAULT 0.0,
        skill_score REAL DEFAULT 0.0,
        experience_score REAL DEFAULT 0.0,
        education_score REAL DEFAULT 0.0,
        project_score REAL DEFAULT 0.0,
        signal_score REAL DEFAULT 0.0,
        matched_skills TEXT DEFAULT '[]',
        missing_skills TEXT DEFAULT '[]',
        strengths TEXT DEFAULT '[]',
        gaps TEXT DEFAULT '[]',
        reasoning TEXT DEFAULT '',
        recommendation TEXT DEFAULT '',
        weight_version TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS feedback (
        id TEXT PRIMARY KEY,
        entity_type TEXT DEFAULT '',
        entity_id TEXT DEFAULT '',
        feedback_type TEXT DEFAULT '',
        feedback_text TEXT DEFAULT '',
        reason_tags TEXT DEFAULT '[]',
        user_id TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS interview_plans (
        id TEXT PRIMARY KEY,
        candidate_id TEXT DEFAULT '',
        candidate_name TEXT DEFAULT '',
        job_id TEXT DEFAULT '',
        job_title TEXT DEFAULT '',
        status TEXT DEFAULT 'pending',
        interviewer TEXT DEFAULT '',
        interview_date TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        feedback TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS tracking (
        id TEXT PRIMARY KEY,
        entity_type TEXT DEFAULT '',
        entity_id TEXT DEFAULT '',
        event_type TEXT DEFAULT '',
        user_id TEXT DEFAULT '',
        detail TEXT DEFAULT '{}',
        duration_seconds REAL DEFAULT 0.0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS weight_history (
        id TEXT PRIMARY KEY,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        sample_count INTEGER DEFAULT 0,
        old_weights TEXT DEFAULT '{}',
        new_weights TEXT DEFAULT '{}',
        note TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS bt_experiment_periods (
        id TEXT PRIMARY KEY,
        weight_version TEXT DEFAULT '',
        started_at TEXT DEFAULT CURRENT_TIMESTAMP,
        ended_at TEXT DEFAULT '',
        weights TEXT DEFAULT '{}',
        sample_count INTEGER DEFAULT 0
    );
    -- FTS5 (raw_text included to support full-text resume search)
    CREATE VIRTUAL TABLE IF NOT EXISTS candidates_fts USING fts5(
        name, current_role, current_company, skills, summary, raw_text,
        content='candidates', content_rowid='rowid'
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS jobs_fts USING fts5(
        title, company, description, required_skills, raw_text,
        content='jobs', content_rowid='rowid'
    );
    -- Keep FTS indexes in sync with main tables
    CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_insert AFTER INSERT ON candidates BEGIN
        INSERT INTO candidates_fts(rowid, name, current_role, current_company, skills, summary, raw_text)
        VALUES (new.rowid, new.name, new.current_role, new.current_company, new.skills, new.summary, new.raw_text);
    END;
    CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_delete AFTER DELETE ON candidates BEGIN
        INSERT INTO candidates_fts(candidates_fts, rowid, name, current_role, current_company, skills, summary, raw_text)
        VALUES ('delete', old.rowid, old.name, old.current_role, old.current_company, old.skills, old.summary, old.raw_text);
    END;
    CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_update AFTER UPDATE ON candidates BEGIN
        INSERT INTO candidates_fts(candidates_fts, rowid, name, current_role, current_company, skills, summary, raw_text)
        VALUES ('delete', old.rowid, old.name, old.current_role, old.current_company, old.skills, old.summary, old.raw_text);
        INSERT INTO candidates_fts(rowid, name, current_role, current_company, skills, summary, raw_text)
        VALUES (new.rowid, new.name, new.current_role, new.current_company, new.skills, new.summary, new.raw_text);
    END;
    CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_insert AFTER INSERT ON jobs BEGIN
        INSERT INTO jobs_fts(rowid, title, company, description, required_skills, raw_text)
        VALUES (new.rowid, new.title, new.company, new.description, new.required_skills, new.raw_text);
    END;
    CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_delete AFTER DELETE ON jobs BEGIN
        INSERT INTO jobs_fts(jobs_fts, rowid, title, company, description, required_skills, raw_text)
        VALUES ('delete', old.rowid, old.title, old.company, old.description, old.required_skills, old.raw_text);
    END;
    CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_update AFTER UPDATE ON jobs BEGIN
        INSERT INTO jobs_fts(jobs_fts, rowid, title, company, description, required_skills, raw_text)
        VALUES ('delete', old.rowid, old.title, old.company, old.description, old.required_skills, old.raw_text);
        INSERT INTO jobs_fts(rowid, title, company, description, required_skills, raw_text)
        VALUES (new.rowid, new.title, new.company, new.description, new.required_skills, new.raw_text);
    END;
    -- Indexes
    CREATE INDEX IF NOT EXISTS idx_candidates_name ON candidates(name);
    CREATE INDEX IF NOT EXISTS idx_candidates_company ON candidates(current_company);
    CREATE INDEX IF NOT EXISTS idx_candidates_created ON candidates(created_at);
    CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
    CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at);
    CREATE INDEX IF NOT EXISTS idx_matches_job ON matches(job_id);
    CREATE INDEX IF NOT EXISTS idx_matches_candidate ON matches(candidate_id);
    CREATE INDEX IF NOT EXISTS idx_tracking_event ON tracking(entity_type, entity_id);
    CREATE INDEX IF NOT EXISTS idx_weight_history_updated ON weight_history(updated_at);
"""
