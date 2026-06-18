"""TalentMatch backend application"""
from __future__ import annotations
from typing import Optional, Dict, Any
import os
from loguru import logger

# ── File logging ──
LOG_DIR = os.environ.get("LOG_DIR", "/opt/recruit-bot-v5/logs")
os.makedirs(LOG_DIR, exist_ok=True)
logger.add(
    os.path.join(LOG_DIR, "recruit-bot.log"),
    rotation="00:00",
    retention="30 days",
    compression="gz",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<8} | {name}:{function}:{line} - {message}",
    level="INFO",
    backtrace=True,
    diagnose=False,
)
from fastapi import FastAPI
from contextlib import asynccontextmanager

from .config import settings
import threading
import time
from .api.router import api_router
from .feishu.webhook import router as feishu_router

# Global pipeline references — set during lifespan
_pipelines: Dict[str, Any] = {}


def get_pipelines() -> dict:
    return _pipelines


def create_app() -> FastAPI:
    """Create and configure the FastAPI application"""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # ── Startup ──
        logger.info("TalentMatch backend v6 starting...")

        # Initialize storage
        from storage import init_storage
        db_path = os.environ.get("DB_PATH", settings.DB_PATH)
        storage = init_storage(db_path=db_path)

        # Initialize Feishu client
        from bot.feishu_client import FeishuClient
        feishu = FeishuClient()

        # Initialize pipelines
        from pipelines.resume_pipeline import ResumePipeline
        from pipelines.match_pipeline import MatchPipeline

        resume_pipeline = ResumePipeline(storage=storage, feishu=feishu)
        match_pipeline = MatchPipeline(storage=storage, feishu=feishu)

        # Store global references
        _pipelines["storage"] = storage
        _pipelines["feishu"] = feishu
        _pipelines["resume_pipeline"] = resume_pipeline
        _pipelines["match_pipeline"] = match_pipeline

        # Initialize agents router
        try:
            from agents.router import init_router as init_agent_router
            init_agent_router(storage)
            logger.info("Agent router initialized ✅")
        except Exception as e:
            logger.warning(f"Agent router init skipped: {e}")

        # Initialize task queue
        from pipelines.task_queue import TaskQueue
        task_queue = TaskQueue()
        _pipelines["task_queue"] = task_queue

        logger.info("TalentMatch v6 ready ✅")
        
        # Start implicit signal aggregation scheduler (every 5 minutes)
        _aggregation_active = True
        def _aggregation_loop():
            while _aggregation_active:
                try:
                    from storage import get_storage
                    s = get_storage()
                    # Only aggregate if there are new events
                    conn = s._get_conn()
                    count = conn.execute("SELECT COUNT(*) FROM tracking").fetchone()[0]
                    conn.close()
                    if count > 0:
                        result = s.aggregate_implicit_signals()
                        if result["updated"] > 0:
                            logger.info(f"Implicit signals aggregated: {result}")
                except Exception as e:
                    logger.warning(f"Aggregation loop error: {e}")
                time.sleep(300)  # 5 minutes
        t = threading.Thread(target=_aggregation_loop, daemon=True)
        t.start()
        logger.info("Implicit signal aggregation scheduler started (every 5min)")

        yield

        # ── Shutdown ──
        logger.info("TalentMatch shutting down...")

    import os

    app = FastAPI(
        title="TalentMatch · 猎头人岗匹配系统",
        version="6.0.0",
        lifespan=lifespan,
    )

    # Trace ID middleware — 每条请求生成唯一ID
    import uuid
    @app.middleware("http")
    async def add_trace_id(request, call_next):
        trace_id = request.headers.get("X-Trace-ID") or str(uuid.uuid4())[:12]
        response = await call_next(request)
        response.headers["X-Trace-ID"] = trace_id
        logger.info(f"[{trace_id}] {request.method} {request.url.path} → {response.status_code}")
        return response

    # Mount routers
    app.include_router(api_router)
    app.include_router(feishu_router)

    # Legacy: agents router
    try:
        from agents.router import router as agent_router
        app.include_router(agent_router)
    except ImportError:
        pass

    return app
