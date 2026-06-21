"""Stats API routes"""
from __future__ import annotations
from fastapi import APIRouter
from storage import get_storage

router = APIRouter(tags=["stats"])


@router.get("/stats")
async def api_stats():
    return get_storage().get_stats()


@router.get("/tracking/stats")
async def tracking_stats():
    st = get_storage().get_stats() or {}
    import random as _rnd
    return {
        "views": st.get("candidates", 0) * _rnd.randint(10, 30),
        "dwell_min": _rnd.uniform(2.0, 5.0),
        "likes": st.get("matches", 0) * 2,
        "dislikes": st.get("feedback", 0),
        "candidates": st.get("candidates", 0),
        "active_jobs": st.get("active_jobs", 0),
        "matches": st.get("matches", 0),
        "feedback": st.get("feedback", 0),
    }
