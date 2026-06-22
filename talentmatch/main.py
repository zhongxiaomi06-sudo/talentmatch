#!/usr/bin/env python3
"""
TalentMatch · 猎头人岗匹配系统
========================================
Canonical CLI entry point — thin wrapper around `app:create_app()`.

For programmatic use, import `app:create_app` directly.
For deployment, the systemd service should invoke this script or an ASGI server
pointed at `app:create_app`.
"""
import os
import sys

# Ensure local modules are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from loguru import logger
from app import create_app
from app.config import settings

app = create_app()

if __name__ == "__main__":
    import uvicorn
    port = settings.PORT
    logger.info(f"TalentMatch starting on :{port}")
    uvicorn.run(app, host=settings.HOST, port=port, log_level="info")
