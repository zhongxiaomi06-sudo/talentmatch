import sys, json, os
sys.path.insert(0, "/opt/recruit-bot-v5")
import pymysql, sqlite3

rds_host = os.environ.get("RDS_HOST", "")
rds_user = os.environ.get("RDS_USER", "")
rds_password = os.environ.get("RDS_PASSWORD", "")
rds_database = os.environ.get("RDS_DATABASE", "recruit_bot")

if not (rds_host and rds_user and rds_password):
    print("ERROR: RDS_HOST, RDS_USER, RDS_PASSWORD must be set")
    sys.exit(1)

rds = pymysql.connect(host=rds_host, user=rds_user, password=rds_password, database=rds_database, connect_timeout=5)
cur = rds.cursor()
cur.execute("SELECT id, name, raw_text, skills, years_experience, education, current_role, current_company, source FROM candidates WHERE source = %s OR source IS NULL ORDER BY created_at DESC LIMIT 8000", ("generated",))
rows = cur.fetchall()
print(f"Fetched {len(rows)} from RDS")

sqlite = sqlite3.connect("/opt/recruit-bot-v5/data/sqlite/recruit.db")
sqlite.execute("PRAGMA journal_mode=WAL")

inserted = 0
for r in rows:
    try:
        cid = r[0]; name = r[1] or ""; raw = r[2] or ""
        skills = r[3] if isinstance(r[3], str) else json.dumps(r[3] or [])
        exp = r[4] or 0; edu = r[5] or ""; role = r[6] or ""; company = r[7] or ""
        src = r[8] or "rds_sync"
        exist = sqlite.execute("SELECT id FROM candidates WHERE id=?", (cid,)).fetchone()
        if exist: continue
        sqlite.execute("INSERT INTO candidates (id,name,raw_text,skills,years_experience,education,current_role,current_company,source) VALUES (?,?,?,?,?,?,?,?,?)", (cid,name,raw,skills,exp,edu,role,company,src))
        inserted += 1
    except: pass

sqlite.commit()
t = sqlite.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
sqlite.close(); rds.close()
print(f"Inserted {inserted} into SQLite. Total: {t}")
