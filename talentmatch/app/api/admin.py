"""Admin monitoring panel API — database stats, logs, system health"""
from __future__ import annotations
import os, time, json, sqlite3
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from loguru import logger

router = APIRouter(tags=["admin"])

DB_PATH = os.environ.get("DB_PATH", "/opt/recruit-bot-v5/data/sqlite/recruit.db")
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "/opt/recruit-bot-v5/data/uploads")
DATA_DIR = "/opt/recruit-bot-v5/data"

def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=3000")
    return conn

@router.get("/admin/dashboard")
async def admin_dashboard():
    """Admin overview: all key metrics in one call"""
    conn = _get_conn()
    
    # Table counts
    tables = ["candidates", "jobs", "matches", "feedback", "tracking", "messages", "interview_plans"]
    counts = {}
    for t in tables:
        try:
            counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        except sqlite3.OperationalError:
            counts[t] = 0
        except Exception as exc:
            logger.warning(f"admin_dashboard count {t} failed: {exc}")
            counts[t] = 0

    # Source distribution
    sources = {}
    try:
        for row in conn.execute("SELECT source, COUNT(*) as cnt FROM candidates GROUP BY source ORDER BY cnt DESC"):
            sources[row["source"] or "(empty)"] = row["cnt"]
    except sqlite3.OperationalError:
        pass
    except Exception as exc:
        logger.warning(f"admin_dashboard source distribution failed: {exc}")
    
    # Recent 24h activity
    recent = {}
    try:
        recent["candidates_24h"] = conn.execute(
            "SELECT COUNT(*) FROM candidates WHERE created_at > datetime(now, -1 day)"
        ).fetchone()[0]
        recent["matches_24h"] = conn.execute(
            "SELECT COUNT(*) FROM matches WHERE created_at > datetime(now, -1 day)"
        ).fetchone()[0]
        recent["feedback_24h"] = conn.execute(
            "SELECT COUNT(*) FROM feedback WHERE created_at > datetime(now, -1 day)"
        ).fetchone()[0]
    except sqlite3.OperationalError:
        pass
    except Exception as exc:
        logger.warning(f"admin_dashboard recent activity failed: {exc}")

    # Score distribution
    score_dist = {"90+": 0, "80-89": 0, "70-79": 0, "60-69": 0, "<60": 0}
    try:
        for row in conn.execute("SELECT ats_score FROM candidates WHERE ats_score > 0"):
            s = row["ats_score"]
            if s >= 90: score_dist["90+"] += 1
            elif s >= 80: score_dist["80-89"] += 1
            elif s >= 70: score_dist["70-79"] += 1
            elif s >= 60: score_dist["60-69"] += 1
            else: score_dist["<60"] += 1
    except sqlite3.OperationalError:
        pass
    except Exception as exc:
        logger.warning(f"admin_dashboard score distribution failed: {exc}")
    
    # DB file size
    db_size = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    
    # Uploads
    upload_count = 0
    upload_size = 0
    if os.path.exists(UPLOAD_DIR):
        for f in os.listdir(UPLOAD_DIR):
            fp = os.path.join(UPLOAD_DIR, f)
            if os.path.isfile(fp):
                upload_count += 1
                upload_size += os.path.getsize(fp)
    
    # Disk usage
    disk = os.statvfs(DATA_DIR)
    disk_total = disk.f_frsize * disk.f_blocks
    disk_free = disk.f_frsize * disk.f_bavail
    disk_used_pct = round((1 - disk_free / disk_total) * 100, 1)
    
    conn.close()
    
    return {
        "timestamp": datetime.now().isoformat(),
        "counts": counts,
        "sources": sources,
        "recent_24h": recent,
        "score_distribution": score_dist,
        "storage": {
            "db_size_bytes": db_size,
            "db_size_mb": round(db_size / 1024 / 1024, 2),
            "uploads_count": upload_count,
            "uploads_size_mb": round(upload_size / 1024 / 1024, 2),
            "disk_used_pct": disk_used_pct,
            "disk_free_gb": round(disk_free / 1024 / 1024 / 1024, 2),
        },
    }

@router.get("/admin/tables")
async def admin_tables():
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type=? AND name NOT LIKE ? AND name NOT LIKE ? ORDER BY name", ("table", "sqlite_%", "%_fts%"))
    tables = cur.fetchall()
    result = {}
    for (tname,) in tables:
        try:
            cur.execute("SELECT COUNT(*) FROM [{}]".format(tname))
            count = cur.fetchone()[0]
            cur.execute("PRAGMA table_info({})".format(tname))
            cols = cur.fetchall()
        except sqlite3.OperationalError as exc:
            logger.warning(f"admin_tables count failed for {tname}: {exc}")
            count = 0
            cols = []
        result[tname] = {
            "columns": [{"name": c[1], "type": c[2], "pk": bool(c[5])} for c in cols],
            "row_count": count,
        }
    conn.close()
    return result

@router.get("/admin/logs")
async def admin_logs(lines: int = Query(default=100, ge=10, le=1000), filter: str = ""):
    """Recent server logs from journalctl"""
    import subprocess
    cmd = ["journalctl", "-u", "recruit-bot", "--no-pager", "-n", str(lines), "-o", "short-iso"]
    if filter:
        cmd.extend(["-g", filter])
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        log_lines = result.stdout.strip().split("\n") if result.stdout.strip() else []
        return {"lines": log_lines[-lines:], "total": len(log_lines)}
    except Exception as e:
        return {"lines": [], "error": str(e)}

@router.get("/admin/recent-candidates")
async def admin_recent_candidates(limit: int = 20):
    """Recently uploaded/parsed candidates"""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT id, name, current_role, current_company, source, ats_score, created_at FROM candidates ORDER BY created_at DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/admin/recent-matches")
async def admin_recent_matches(limit: int = 20):
    """Recent match records"""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT m.id, m.candidate_id, m.candidate_name, m.job_title, m.overall_score, m.created_at FROM matches m ORDER BY m.created_at DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/admin/errors")
async def admin_errors():
    """Recent errors from logs"""
    return await admin_logs(lines=200, filter="ERROR|WARNING|Traceback|exception")

@router.get("/admin/table/{table_name}")
async def admin_table_data(table_name: str, page: int = 1, page_size: int = 50):
    """Browse data in any table with pagination"""
    conn = _get_conn()
    conn.row_factory = sqlite3.Row
    
    # Validate table exists
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type=? AND name=?", ("table", table_name))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(404, f"Table {table_name} not found")
    
    # Get columns
    cols = [c[1] for c in conn.execute(f"PRAGMA table_info({table_name})").fetchall()]
    
    # Get total
    total = conn.execute(f"SELECT COUNT(*) FROM [{table_name}]").fetchone()[0]
    
    # Get rows
    offset = (page - 1) * page_size
    rows = conn.execute(f"SELECT * FROM [{table_name}] LIMIT {page_size} OFFSET {offset}").fetchall()
    
    conn.close()
    return {
        "table": table_name,
        "columns": cols,
        "total": total,
        "page": page,
        "page_size": page_size,
        "rows": [dict(r) for r in rows],
    }

@router.get("/admin/query")
async def admin_query(sql: str = ""):
    """Execute a read-only SQL query (for admin inspection only)"""
    if not sql.strip():
        raise HTTPException(400, "No SQL provided")
    
    sql_upper = sql.strip().upper()
    forbidden = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "VACUUM", "ATTACH", "DETACH", "PRAGMA"]
    if any(sql_upper.startswith(w) or f" {w} " in f" {sql_upper} " for w in forbidden):
        raise HTTPException(403, "Only SELECT queries are allowed")
    
    conn = _get_conn()
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(sql)
        if sql_upper.startswith("SELECT") or sql_upper.startswith("WITH") or sql_upper.startswith("EXPLAIN"):
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []
            return {"columns": cols, "rows": [dict(r) for r in rows[:500]], "total": len(rows)}
        else:
            return {"result": "OK"}
    except Exception as e:
        raise HTTPException(400, str(e))
    finally:
        conn.close()
