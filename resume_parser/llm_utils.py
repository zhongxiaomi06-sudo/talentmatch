"""Shared LLM utilities - multi-provider fallback with enhanced retry"""
from __future__ import annotations
import os
import time
from loguru import logger

_llm_cache = {"client": None, "model": "", "provider": "", "last_fail": 0}


def get_llm_client():
    """Get LLM client with fallback providers. Returns (client, model) or (None, '')"""
    from openai import OpenAI

    # 最新的有效 key (Mia 2026-06-15)
    VALID_KEY = "sk-a2b2965f62014476b140929d48e80569"

    providers = [
        # Provider 1: DeepSeek (第一时间尝试你给的新 key)
        {
            "api_key": os.environ.get("DEEPSEEK_API_KEY", VALID_KEY),
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "name": "DeepSeek"
        },
        # Provider 2: DashScope (Qwen)
        {
            "api_key": os.environ.get("DASHSCOPE_API_KEY", VALID_KEY),
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": "qwen-plus",
            "name": "DashScope-Qwen"
        },
        # Provider 3: SiliconFlow (free-tier Qwen 72B)
        {
            "api_key": os.environ.get("SILICONFLOW_API_KEY", ""),
            "base_url": "https://api.siliconflow.cn/v1",
            "model": "Qwen/Qwen2.5-72B-Instruct",
            "name": "SiliconFlow"
        },
        # Provider 4: Ollama local (edge deployment)
        {
            "api_key": "ollama",
            "base_url": os.environ.get("OLLAMA_URL", "http://localhost:11434/v1"),
            "model": os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"),
            "name": "Ollama"
        },
    ]

    for p in providers:
        if not p["api_key"] or not p["base_url"]:
            continue
        try:
            client = OpenAI(api_key=p["api_key"], base_url=p["base_url"])
            # Quick health check
            resp = client.chat.completions.create(
                model=p["model"],
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=5,
                temperature=0
            )
            if resp and resp.choices:
                logger.info(f"LLM active: {p['name']} ({p['model']})")
                _llm_cache["provider"] = p["name"]
                _llm_cache["last_fail"] = 0
                return client, p["model"]
        except Exception as e:
            err = str(e)[:100]
            logger.warning(f"LLM {p['name']} offline: {err}")
            continue

    logger.error("No LLM provider available — using rule-only mode")
    _llm_cache["last_fail"] = time.time()
    return None, ""


def get_llm():
    """Get cached LLM client. Auto-retry after 60s if previous attempt failed."""
    # If last fail was > 60s ago, try again (provider might have recovered)
    if _llm_cache["client"] is None and time.time() - _llm_cache.get("last_fail", 0) > 60:
        client, model = get_llm_client()
        _llm_cache["client"] = client
        _llm_cache["model"] = model
    elif _llm_cache["client"] is None:
        pass  # Still in cooldown, skip
    return _llm_cache["client"], _llm_cache["model"]


def reset_llm():
    """Reset LLM cache to try next provider"""
    _llm_cache["client"] = None
    _llm_cache["model"] = ""
    _llm_cache["last_fail"] = 0
    logger.info("LLM cache reset, will retry on next call")
