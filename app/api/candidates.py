"""Candidate API routes"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException
from storage import get_storage

router = APIRouter(tags=["candidates"])


@router.get("/candidates")
async def list_candidates(limit: int = 50, offset: int = 0):
    return get_storage().list_candidates(limit, offset)


@router.get("/candidates/{candidate_id}")
async def get_candidate(candidate_id: str):
    c = get_storage().get_candidate(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    return c


@router.get("/candidates/search/{query}")
async def search_candidates(query: str, limit: int = 10):
    return get_storage().search_candidates(query, limit)


@router.delete("/candidates/{candidate_id}")
async def delete_candidate(candidate_id: str):
    ok = get_storage().delete_candidate(candidate_id)
    if not ok:
        raise HTTPException(404, "Candidate not found")
    return {"status": "ok"}
