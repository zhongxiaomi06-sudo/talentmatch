#!/usr/bin/env python3
"""
TalentMatch · 猎头人岗匹配系统 v6
Entry point — bootstrap the application

Run: python3 main.py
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
    logger.info(f"TalentMatch v6 starting on :{port}")
    uvicorn.run(app, host=settings.HOST, port=port, log_level="info")
