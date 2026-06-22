"""Health check routes"""
from __future__ import annotations
from fastapi import APIRouter
from storage import get_storage
from app.scheduler_monitor import scheduler_monitor

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    stats = get_storage().get_stats()
    return {"status": "ok", "app": "recruit-bot", "version": "6.0.0", "stats": stats}


@router.get("/health/scheduler")
async def scheduler_health():
    """Return background task execution status."""
    return {"status": "ok", "tasks": scheduler_monitor.snapshot()}
