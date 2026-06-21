"""Stats API routes — 真实数据统计"""
from __future__ import annotations
from fastapi import APIRouter
from storage import get_storage

router = APIRouter(tags=["stats"])

EXCLUDE_SOURCES = ["rds_sync", "generated", "training"]


@router.get("/stats")
async def api_stats():
    """系统统计（只展示真实数据量）"""
    storage = get_storage()
    conn = storage._get_conn()
    
    placeholders = ",".join(["?"] * len(EXCLUDE_SOURCES))
    
    cand = conn.execute(
        f"SELECT COUNT(*) FROM candidates WHERE source NOT IN ({placeholders}) OR source IS NULL OR source = ''",
        EXCLUDE_SOURCES
    ).fetchone()[0]
    
    jobs = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='active'").fetchone()[0]
    matches = conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
    feedback = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
    conn.close()
    
    # Total (all data incl. training)
    total_cand = conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
    conn.close()
    
    return {
        "candidates": cand,
        "total_candidates": total_cand,
        "active_jobs": jobs,
        "matches": matches,
        "feedback": feedback,
        "note": "candidates=真实数据(过滤训练样本), total_candidates=全部数据"
    }
