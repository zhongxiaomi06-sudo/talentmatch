"""Phase 3 migration: BT feedback experiment tracking schema."""
from __future__ import annotations
import sqlite3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DB_PATH = os.environ.get(
    "DB_PATH",
    "/opt/recruit-bot-v5/data/sqlite/recruit.db"
)

MIGRATIONS = [
    ("match_records", "weight_version", "ALTER TABLE match_records ADD COLUMN weight_version TEXT DEFAULT ''"),
]

EXPERIMENT_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS bt_experiment_periods (
    id TEXT PRIMARY KEY,
    weight_version TEXT DEFAULT '',
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    ended_at TEXT DEFAULT '',
    weights TEXT DEFAULT '{}',
    sample_count INTEGER DEFAULT 0
);
"""


def run_migrations():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    applied = 0
    skipped = 0
    errors = 0

    for table, col_name, sql in MIGRATIONS:
        cursor.execute(f"PRAGMA table_info({table})")
        existing = {r[1] for r in cursor.fetchall()}

        if not existing:
            print(f"  ⏭️  {table} — table does not exist, skipping")
            skipped += 1
            continue

        if col_name in existing:
            print(f"  ⏭️  {table}.{col_name} — already exists")
            skipped += 1
            continue

        try:
            cursor.execute(sql)
            conn.commit()
            print(f"  ✅ {sql}")
            applied += 1
        except Exception as e:
            if "duplicate column" in str(e).lower():
                print(f"  ⏭️  {table}.{col_name} — already exists")
                skipped += 1
            else:
                print(f"  ❌ {sql}: {e}")
                errors += 1

    try:
        cursor.execute(EXPERIMENT_TABLE_SQL)
        conn.commit()
        print("  ✅ bt_experiment_periods table ensured")
        applied += 1
    except Exception as e:
        if "already exists" in str(e).lower():
            print("  ⏭️  bt_experiment_periods — already exists")
            skipped += 1
        else:
            print(f"  ❌ bt_experiment_periods: {e}")
            errors += 1

    conn.close()
    print(f"\n📊 Result: {applied} applied, {skipped} skipped, {errors} errors")


if __name__ == "__main__":
    print(f"Migrating: {DB_PATH}")
    run_migrations()
