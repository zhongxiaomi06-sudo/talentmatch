"""Tracking API — 隐式反馈事件上报 + 聚合统计"""
from __future__ import annotations
from fastapi import APIRouter, Request
from storage import get_storage
from loguru import logger

router = APIRouter(tags=["tracking"])


@router.post("/tracking/event")
async def track_event(request: Request):
    """上报单条隐式反馈事件"""
    data = await request.json()
    storage = get_storage()
    tid = storage.save_tracking_event(
        entity_type=data.get("entity_type", ""),
        entity_id=data.get("entity_id", ""),
        event_type=data.get("event_type", ""),
        user_id=data.get("user_id", ""),
        detail=data.get("detail", {}),
        duration=float(data.get("duration", 0)),
    )
    return {"id": tid, "status": "ok"}


@router.post("/tracking/batch")
async def track_batch(request: Request):
    """批量上报事件（页面离开时一次性发送）"""
    events = await request.json()
    if not isinstance(events, list):
        return {"status": "error", "detail": "expected list"}
    storage = get_storage()
    count = 0
    for ev in events:
        storage.save_tracking_event(
            entity_type=ev.get("entity_type", ""),
            entity_id=ev.get("entity_id", ""),
            event_type=ev.get("event_type", ""),
            user_id=ev.get("user_id", ""),
            detail=ev.get("detail", {}),
            duration=float(ev.get("duration", 0)),
        )
        count += 1
    return {"count": count, "status": "ok"}


@router.get("/tracking/stats")
async def tracking_stats():
    """隐式反馈统计"""
    storage = get_storage()
    conn = storage._get_conn()
    total = conn.execute("SELECT COUNT(*) FROM tracking").fetchone()[0]
    dwell = conn.execute("SELECT COALESCE(AVG(duration_seconds),0) FROM tracking WHERE event_type='view'").fetchone()[0]
    # 按event_type分组
    rows = conn.execute(
        "SELECT event_type, COUNT(*) as cnt FROM tracking GROUP BY event_type ORDER BY cnt DESC"
    ).fetchall()
    breakdown = {r["event_type"]: r["cnt"] for r in rows}
    conn.close()
    return {
        "total": total,
        "dwell_avg_seconds": round(dwell, 1),
        "dwell_avg_minutes": round(dwell / 60, 1),
        "breakdown": breakdown,
    }
