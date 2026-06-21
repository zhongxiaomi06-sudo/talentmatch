"""Phase 2 migration: ats_score backfill + role_type column + FTS5 rebuild"""
import json, sys, os
sys.path.insert(0, "/opt/recruit-bot-v5")
os.environ["DB_PATH"] = "/opt/recruit-bot-v5/data/sqlite/recruit.db"

DB_PATH = "/opt/recruit-bot-v5/data/sqlite/recruit.db"

import sqlite3

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("=== 1. Add role_type column ===")
try:
    cursor.execute("ALTER TABLE candidates ADD COLUMN role_type TEXT DEFAULT ''")
    print("  ✅ role_type column added")
except Exception as e:
    if "duplicate" in str(e).lower():
        print("  ⏭️  role_type already exists")
    else:
        print(f"  ❌ {e}")

print("\n=== 2. Rebuild FTS5 with raw_text ===")
try:
    # SQLite doesn't support ALTER VIRTUAL TABLE, so we recreate
    cursor.execute("DROP TABLE IF EXISTS candidates_fts")
    cursor.execute("""CREATE VIRTUAL TABLE candidates_fts USING fts5(
        name, current_role, current_company, skills, summary, raw_text,
        content='candidates', content_rowid='rowid'
    )""")
    # Rebuild from candidates table
    cursor.execute("""INSERT INTO candidates_fts(rowid, name, current_role, current_company, summary, skills, raw_text)
        SELECT rowid, name, current_role, current_company, summary, skills, raw_text FROM candidates""")
    # Recreate triggers
    cursor.executescript("""
        CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_insert AFTER INSERT ON candidates BEGIN
            INSERT INTO candidates_fts(rowid, name, current_role, current_company, summary, skills, raw_text)
            VALUES (new.rowid, new.name, new.current_role, new.current_company, new.summary, new.skills, new.raw_text);
        END;
        CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_delete AFTER DELETE ON candidates BEGIN
            INSERT INTO candidates_fts(candidates_fts, rowid, name, current_role, current_company, summary, skills, raw_text)
            VALUES ("delete", old.rowid, old.name, old.current_role, old.current_company, old.summary, old.skills, old.raw_text);
        END;
        CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_update AFTER UPDATE ON candidates BEGIN
            INSERT INTO candidates_fts(candidates_fts, rowid, name, current_role, current_company, summary, skills, raw_text)
            VALUES ("delete", old.rowid, old.name, old.current_role, old.current_company, old.summary, old.skills, old.raw_text);
            INSERT INTO candidates_fts(rowid, name, current_role, current_company, summary, skills, raw_text)
            VALUES (new.rowid, new.name, new.current_role, new.current_company, new.summary, new.skills, new.raw_text);
        END;
    """)
    print("  ✅ FTS5 rebuilt with raw_text column")
except Exception as e:
    print(f"  ❌ {e}")

conn.commit()

print("\n=== 3. Compute baseline ats_score for zero-score candidates ===")
sys.path.insert(0, "/opt/recruit-bot-v5")
from matching.baseline_scorer import compute_baseline_score

rows = cursor.execute(
    "SELECT * FROM candidates WHERE ats_score IS NULL OR ats_score = 0"
).fetchall()

from storage.sqlite_backend import SqliteBackend
storage = SqliteBackend()

updated = 0
for row in rows:
    cand = storage._row_to_dict(row)
    cid = cand["id"]
    score = compute_baseline_score(cand)
    if score > 0:
        cursor.execute("UPDATE candidates SET ats_score = ? WHERE id = ?", (score, cid))
        updated += 1

conn.commit()
print(f"  ✅ Updated {updated}/{len(rows)} candidates with baseline scores")

print("\n=== 4. Classify role_type for all candidates ===")
from matching.role_classifier import classify_role

all_rows = cursor.execute("SELECT * FROM candidates WHERE source NOT IN ('rds_sync', 'legacy_test')").fetchall()
role_updated = 0
for row in all_rows:
    cand = storage._row_to_dict(row)
    cid = cand["id"]
    skills_raw = cand.get("skills", "[]")
    if isinstance(skills_raw, str):
        try:
            skills = json.loads(skills_raw) if skills_raw.startswith("[") else []
        except (json.JSONDecodeError, TypeError):
            skills = []
    else:
        skills = skills_raw or []
    role_type = classify_role(current_role=cand.get("current_role", ""), skills=skills)
    if role_type and role_type != "其他":
        cursor.execute("UPDATE candidates SET role_type = ? WHERE id = ?", (role_type, cid))
        role_updated += 1

conn.commit()
print(f"  ✅ Classified {role_updated} candidates with role_type")

conn.close()
print("\n=== Migration complete ===")
