"""DB migration: add missing TTC fields + update schema"""
from __future__ import annotations
import sqlite3
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DB_PATH = os.environ.get(
    "DB_PATH",
    os.environ.get("DEPLOY_PATH", "/opt/talentmatch") + "/data/sqlite/recruit.db"
)

MIGRATIONS = [
    # 7 TTC standard fields
    ("location", "ALTER TABLE candidates ADD COLUMN location TEXT DEFAULT ''"),
    ("company_tier", "ALTER TABLE candidates ADD COLUMN company_tier TEXT DEFAULT ''"),
    ("tags", "ALTER TABLE candidates ADD COLUMN tags TEXT DEFAULT '[]'"),
    ("contact_notes", "ALTER TABLE candidates ADD COLUMN contact_notes TEXT DEFAULT ''"),
    ("last_contacted_at", "ALTER TABLE candidates ADD COLUMN last_contacted_at TEXT DEFAULT ''"),
    ("salary_expectation_low", "ALTER TABLE candidates ADD COLUMN salary_expectation_low REAL DEFAULT 0.0"),
    ("salary_expectation_high", "ALTER TABLE candidates ADD COLUMN salary_expectation_high REAL DEFAULT 0.0"),
    # Jobs: add missing fields
    ("job_location", "ALTER TABLE jobs ADD COLUMN location TEXT DEFAULT ''"),
    ("job_salary_low", "ALTER TABLE jobs ADD COLUMN salary_low REAL DEFAULT 0.0"),
    ("job_salary_high", "ALTER TABLE jobs ADD COLUMN salary_high REAL DEFAULT 0.0"),
    ("job_tags", "ALTER TABLE jobs ADD COLUMN tags TEXT DEFAULT '[]'"),
]


def run_migrations():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get existing columns
    cursor.execute("PRAGMA table_info(candidates)")
    existing = {r[1] for r in cursor.fetchall()}
    
    cursor.execute("PRAGMA table_info(jobs)")
    existing_jobs = {r[1] for r in cursor.fetchall()}
    
    applied = 0
    skipped = 0
    errors = 0
    
    for name, sql in MIGRATIONS:
        table = "candidates" if "candidates" in sql else "jobs"
        existing_cols = existing if table == "candidates" else existing_jobs
        col_name = name.replace("job_", "")
        
        if col_name in existing_cols:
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
                print(f"  ⏭️  {col_name} — already exists")
                skipped += 1
            else:
                print(f"  ❌ {sql}: {e}")
                errors += 1
    
    conn.close()
    print(f"\n📊 Result: {applied} applied, {skipped} skipped, {errors} errors")


if __name__ == "__main__":
    print(f"Migrating: {DB_PATH}")
    run_migrations()
