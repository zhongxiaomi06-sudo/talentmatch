"""Job API routes"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException, Request
from storage import get_storage

router = APIRouter(tags=["jobs"])


@router.get("/jobs")
async def list_jobs(status: str = "active", limit: int = 50):
    return get_storage().list_jobs(status, limit)


@router.post("/jobs")
async def create_job(request: Request):
    data = await request.json()
    jid = get_storage().save_job(data)
    return {"id": jid, "status": "ok"}


@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    j = get_storage().get_job(job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    return j


@router.get("/jobs/{job_id}/matches")
async def get_job_matches(job_id: str, limit: int = 20):
    return get_storage().get_job_matches(job_id, limit)
