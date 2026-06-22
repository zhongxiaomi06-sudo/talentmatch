"""Phase 4 migration: remove ChromaDB dependency, add jobs_fts and FTS triggers.

ChromaDB is removed due to CVE-2026-45829 (no patched release available).
Semantic search is now backed by SQLite FTS5.
"""
from __future__ import annotations
import sqlite3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DB_PATH = os.environ.get(
    "DB_PATH",
    "/opt/recruit-bot-v5/data/sqlite/recruit.db"
)

MIGRATION_SQL = """
-- Jobs FTS5 table (columns are chosen to exist on older DB schemas as well)
CREATE VIRTUAL TABLE IF NOT EXISTS jobs_fts USING fts5(
    title, company, description, required_skills,
    content='jobs', content_rowid='rowid'
);

-- Candidates FTS triggers (idempotent)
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

-- Jobs FTS triggers
CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_insert AFTER INSERT ON jobs BEGIN
    INSERT INTO jobs_fts(rowid, title, company, description, required_skills)
    VALUES (new.rowid, new.title, new.company, new.description, new.required_skills);
END;
CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_delete AFTER DELETE ON jobs BEGIN
    INSERT INTO jobs_fts(jobs_fts, rowid, title, company, description, required_skills)
    VALUES ('delete', old.rowid, old.title, old.company, old.description, old.required_skills);
END;
CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_update AFTER UPDATE ON jobs BEGIN
    INSERT INTO jobs_fts(jobs_fts, rowid, title, company, description, required_skills)
    VALUES ('delete', old.rowid, old.title, old.company, old.description, old.required_skills);
    INSERT INTO jobs_fts(rowid, title, company, description, required_skills)
    VALUES (new.rowid, new.title, new.company, new.description, new.required_skills);
END;
"""


def _get_fts_columns(cursor, fts_table: str) -> set:
    """Return the set of column names for an FTS5 virtual table."""
    try:
        cursor.execute(f"PRAGMA table_info({fts_table})")
        return {r[1] for r in cursor.fetchall()}
    except Exception:
        return set()


def run_migration():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print(f"Migrating: {DB_PATH}")

    # If an older jobs_fts with raw_text exists, drop it so we can recreate with
    # the compatible schema.
    jobs_fts_cols = _get_fts_columns(cursor, "jobs_fts")
    if jobs_fts_cols and "raw_text" in jobs_fts_cols:
        cursor.execute("DROP TABLE jobs_fts")
        conn.commit()
        print("  🗑️  Dropped legacy jobs_fts (raw_text column)")

    # Create FTS tables and triggers
    cursor.executescript(MIGRATION_SQL)
    conn.commit()
    print("  ✅ FTS tables and triggers ensured")

    # Backfill jobs_fts if empty
    count = cursor.execute("SELECT COUNT(*) FROM jobs_fts").fetchone()[0]
    if count == 0:
        print("  🔄 Backfilling jobs_fts...")
        # Older schemas may not have raw_text; fetch only known-common columns.
        cursor.execute("PRAGMA table_info(jobs)")
        job_cols = {r[1] for r in cursor.fetchall()}
        select_cols = ["rowid", "title", "company", "description", "required_skills"]
        rows = cursor.execute(
            f"SELECT {', '.join(select_cols)} FROM jobs"
        ).fetchall()
        for row in rows:
            cursor.execute(
                """INSERT INTO jobs_fts(rowid, title, company, description, required_skills)
                   VALUES (?, ?, ?, ?, ?)""",
                (row[0], row[1] or "", row[2] or "", row[3] or "", row[4] or "")
            )
        conn.commit()
        print(f"  ✅ Backfilled {len(rows)} jobs into jobs_fts")
    else:
        print(f"  ⏭️  jobs_fts already has {count} rows")

    # Backfill candidates_fts if empty (defensive)
    count_c = cursor.execute("SELECT COUNT(*) FROM candidates_fts").fetchone()[0]
    if count_c == 0:
        print("  🔄 Backfilling candidates_fts...")
        cursor.execute("PRAGMA table_info(candidates)")
        cand_cols = {r[1] for r in cursor.fetchall()}
        select_cols = ["rowid", "name", "current_role", "current_company", "skills", "summary"]
        if "raw_text" in cand_cols:
            select_cols.append("raw_text")
        rows = cursor.execute(
            f"SELECT {', '.join(select_cols)} FROM candidates"
        ).fetchall()
        for row in rows:
            values = list(row) + [""] * (7 - len(row))
            cursor.execute(
                """INSERT INTO candidates_fts(rowid, name, current_role, current_company, skills, summary, raw_text)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                values
            )
        conn.commit()
        print(f"  ✅ Backfilled {len(rows)} candidates into candidates_fts")
    else:
        print(f"  ⏭️  candidates_fts already has {count_c} rows")

    conn.close()
    print("\n📊 Migration complete")


if __name__ == "__main__":
    run_migration()
