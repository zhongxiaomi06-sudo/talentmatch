"""Candidate API routes — 搜索+分页，排除训练数据"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException, Query, Request
from storage import get_storage

router = APIRouter(tags=["candidates"])

# 前端展示排除的训练数据来源
EXCLUDE_SOURCES = ["rds_sync", "generated", "training"]


def _filtered_count(storage) -> int:
    """获取展示给用户的真实数据量"""
    conn = storage._get_conn()
    placeholders = ",".join(["?"] * len(EXCLUDE_SOURCES))
    row = conn.execute(
        f"SELECT COUNT(*) FROM candidates WHERE source NOT IN ({placeholders}) OR source IS NULL OR source = ''",
        EXCLUDE_SOURCES
    ).fetchone()
    conn.close()
    return row[0]


@router.get("/candidates")
async def list_candidates(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    q: str = "",
):
    """候选人列表，支持分页+搜索（排除训练数据）"""
    storage = get_storage()
    if q.strip():
        return storage.search_candidates(q.strip(), limit)
    
    conn = storage._get_conn()
    placeholders = ",".join(["?"] * len(EXCLUDE_SOURCES))
    rows = conn.execute(
        f"SELECT id, name, current_role, current_company, years_experience, skills, education, "
        f"ats_score, source FROM candidates "
        f"WHERE source NOT IN ({placeholders}) OR source IS NULL OR source = '' "
        f"ORDER BY created_at DESC LIMIT ? OFFSET ?",
        EXCLUDE_SOURCES + [limit, offset]
    ).fetchall()
    conn.close()
    
    return [
        {
            "id": r[0], "name": r[1], "current_role": r[2],
            "current_company": r[3], "years_experience": r[4],
            "skills": r[5], "education": r[6], "ats_score": r[7],
            "source": r[8] or "web",
        }
        for r in rows
    ]


@router.get("/candidates/my")
async def list_my_candidates(
    owner_id: str = "current",
    limit: int = 20,
    offset: int = 0,
):
    """获取我添加的候选人"""
    return get_storage().get_candidates_by_owner(owner_id, limit)


@router.get("/candidates/stats")
async def get_candidate_stats():
    """候选人统计（真实数据量）"""
    return {"total": _filtered_count(get_storage())}


@router.get("/candidates/{candidate_id}")
async def get_candidate(candidate_id: str):
    c = get_storage().get_candidate(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    return c


@router.get("/candidates/search/{query}")
async def search_candidates(query: str, limit: int = 20):
    return get_storage().search_candidates(query, limit)


@router.post("/candidates")
async def create_candidate(request: Request):
    """创建候选人"""
    data = await request.json()
    cid = get_storage().save_candidate(data)
    return {"id": cid, "status": "ok"}


@router.put("/candidates/{candidate_id}")
async def update_candidate(candidate_id: str, request: Request):
    """更新候选人"""
    data = await request.json()
    data["id"] = candidate_id
    cid = get_storage().save_candidate(data)
    return {"id": cid, "status": "ok"}


@router.delete("/candidates/{candidate_id}")
async def delete_candidate(candidate_id: str):
    ok = get_storage().delete_candidate(candidate_id)
    if not ok:
        raise HTTPException(404, "Candidate not found")
    return {"status": "ok"}
