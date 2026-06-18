"""API client for the backend"""
import httpx
from typing import Optional
from .config import API_BASE

_client: Optional[httpx.AsyncClient] = None


def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(base_url=API_BASE, timeout=30.0)
    return _client


async def close():
    global _client
    if _client:
        await _client.aclose()
        _client = None


async def health() -> dict:
    c = get_client()
    r = await c.get("/health")
    return r.json()


async def list_candidates(limit: int = 100, offset: int = 0) -> list:
    c = get_client()
    r = await c.get("/api/candidates", params={"limit": limit, "offset": offset})
    return r.json()


async def search_candidates(query: str, limit: int = 20) -> list:
    c = get_client()
    r = await c.get(f"/api/candidates/search/{query}", params={"limit": limit})
    return r.json()


async def get_candidate(candidate_id: str) -> Optional[dict]:
    c = get_client()
    r = await c.get(f"/api/candidates/{candidate_id}")
    if r.status_code == 200:
        return r.json()
    return None


async def get_candidate_insight(candidate_id: str) -> dict:
    c = get_client()
    r = await c.get(f"/api/candidates/{candidate_id}/insight")
    if r.status_code == 200:
        return r.json()
    return {}


async def list_jobs(status: str = "active", limit: int = 100) -> list:
    c = get_client()
    r = await c.get("/api/jobs", params={"status": status, "limit": limit})
    return r.json()


async def create_job(job_data: dict) -> dict:
    c = get_client()
    r = await c.post("/api/jobs", json=job_data)
    return r.json()


async def get_job_matches(job_id: str, limit: int = 20) -> list:
    c = get_client()
    r = await c.get(f"/api/jobs/{job_id}/matches", params={"limit": limit})
    return r.json()


async def get_stats() -> dict:
    c = get_client()
    r = await c.get("/api/stats")
    return r.json()


async def track_dwell(candidate_id: str, dwell_ms: int, action: str = "view"):
    c = get_client()
    await c.post("/api/tracking/dwell", json={
        "candidate_id": candidate_id,
        "dwell_ms": dwell_ms,
        "action": action
    })


async def get_tracking_stats() -> dict:
    c = get_client()
    r = await c.get("/api/tracking/stats")
    return r.json()


async def parse_resume(file_path: str) -> dict:
    """Upload a resume file for parsing."""
    c = get_client()
    import aiofiles
    async with aiofiles.open(file_path, "rb") as f:
        content = await f.read()
    files = {"file": (file_path.split("/")[-1], content, "application/pdf")}
    r = await c.post("/api/parse", files=files)
    return r.json() if r.status_code == 200 else {"error": r.text}


async def get_feedback(entity_type: str, entity_id: str) -> list:
    c = get_client()
    r = await c.get("/api/feedback", params={
        "entity_type": entity_type,
        "entity_id": entity_id
    })
    return r.json().get("feedback", [])


async def submit_feedback(entity_type: str, entity_id: str,
                          feedback_type: str, content: str, user_id: str = "web"):
    c = get_client()
    await c.post("/api/feedback", json={
        "entity_type": entity_type,
        "entity_id": entity_id,
        "feedback_type": feedback_type,
        "content": content,
        "user_id": user_id,
    })


async def simulate_message(text: str) -> dict:
    """Simulate a bot message for testing."""
    c = get_client()
    r = await c.post("/api/simulate/message", json={"text": text})
    return r.json()
