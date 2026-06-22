"""Feishu bot message handlers — extracted from old main.py"""
from __future__ import annotations
import json
import os
import time
import re
from typing import Optional, Dict, List, Any
from loguru import logger
from openai import OpenAI

from app.config import settings
from storage import get_storage

import threading

# Conversation context store (in-memory)
_conversations: Dict[str, dict] = {}
_conversations_lock = threading.Lock()

AI_SYSTEM_PROMPT = """你是猎头简历助手「小猎」，帮助猎头分析简历、匹配岗位、回答招聘相关问题。

你的核心能力：
1. 📄 简历分析：解析简历中的技能、经验、项目，给出专业评估
2. 🎯 岗位匹配：比较候选人与岗位的匹配度，给出推荐
3. 📊 市场洞察：分析技术栈的行业趋势、薪资水平
4. 💡 招聘建议：提供面试问题、评估建议、谈薪策略

回复风格：专业简洁，用短段落和要点，使用中文。不确定的信息要标注出来。"""

HELP_TEXT = """🤖 小猎 · 命令列表

📄 简历：直接发送 PDF/Word/图片
/batch → 批量模式  /done → 开始解析
🎯 匹配：/match + JD 文本
🔍 搜索：/search <关键词>
📊 查看：/stats /jobs /candidates
💬 其他：/feedback /help
"""


def get_context(chat_id: str) -> dict:
    """Get or create conversation context for a chat"""
    if chat_id not in _conversations:
        _conversations[chat_id] = {"mode": "", "history": [], "files": [], "context": {}}
    ctx = _conversations[chat_id]
    ctx["last_activity"] = time.time()
    return ctx


def cleanup_stale_contexts(max_age: int = 3600):
    """Remove conversation contexts older than max_age seconds"""
    now = time.time()
    stale = [k for k, v in _conversations.items()
             if now - v.get("last_activity", 0) > max_age]
    for k in stale:
        del _conversations[k]


async def handle_file_message(feishu, message_id, chat_id, user_id, chat_type,
                              resume_pipeline, content: dict):
    file_key = content.get("file_key", "")
    file_name = content.get("file_name", "resume.pdf")

    feishu.reply_message(message_id, f"📄 收到 {file_name}，解析中...")

    file_path = feishu.download_file(message_id, file_key, file_name)
    if not file_path:
        feishu.reply_message(message_id, "❌ 文件下载失败，请重试")
        return

    ctx = get_context(chat_id)
    if ctx.get("mode") == "batch":
        batch = ctx.setdefault("files", [])
        batch.append(file_path)
        feishu.reply_message(message_id, f"📦 已加入批量队列（{len(batch)} 份），发送 /done 开始解析")
        return

    result = resume_pipeline.process_file(file_path, chat_id=chat_id, owner_id=user_id)
    if result.get("status") != "ok":
        feishu.reply_message(message_id, f"❌ 解析失败：{result.get('error', '原因未知')[:200]}")


async def handle_image_message(feishu, message_id, chat_id, user_id,
                               resume_pipeline, content: dict):
    image_key = content.get("image_key", "")

    feishu.reply_message(message_id, "🖼️ 收到图片，正在识别...")

    file_path = feishu.download_image(message_id, image_key)
    if not file_path:
        feishu.reply_message(message_id, "❌ 图片下载失败")
        return

    result = resume_pipeline.process_file(file_path, chat_id=chat_id, owner_id=user_id)
    if result.get("status") != "ok":
        feishu.reply_message(message_id, f"❌ 识别失败：{result.get('error', '原因未知')[:200]}")


async def handle_text_message(feishu, message_id, chat_id, user_id, chat_type,
                              match_pipeline, resume_pipeline, content: dict):
    text = content.get("text", "").strip()
    text = re.sub(r'@_user_\d+', '', text).strip()

    if not text:
        return

    if text.startswith("/"):
        await handle_command(feishu, text, message_id, chat_id, user_id,
                             match_pipeline, resume_pipeline)
        return

    ctx = get_context(chat_id)

    if ctx.get("mode") == "waiting_jd":
        _conversations[chat_id] = {"mode": "", "history": [], "files": [], "context": {},
                                   "last_activity": time.time()}
        feishu.reply_message(message_id, "🔍 匹配中...")
        match_pipeline.match_jd(text, chat_id=chat_id, source="feishu")
        return

    if ctx.get("mode") == "waiting_feedback":
        entity_id = ctx.get("context", {}).get("entity_id", "")
        get_storage().save_feedback("candidate", entity_id, "text", text, user_id)
        _conversations[chat_id] = {"mode": "", "history": [], "files": [], "context": {},
                                   "last_activity": time.time()}
        feishu.reply_message(message_id, "✅ 反馈已记录，谢谢！")
        return

    await handle_ai_conversation(feishu, text, message_id, chat_id, user_id)


async def handle_command(feishu, text, message_id, chat_id, user_id,
                         match_pipeline, resume_pipeline):
    cmd = text.split()[0].lower()
    args = text[len(cmd):].strip()

    if cmd in ("/help", "/帮助"):
        feishu.reply_message(message_id, HELP_TEXT)

    elif cmd == "/batch":
        _conversations[chat_id] = {"mode": "batch", "files": [],
                                   "history": [], "context": {},
                                   "last_activity": time.time()}
        feishu.reply_message(message_id, "📦 批量模式已开启，逐个发送简历，发完输入 /done")

    elif cmd == "/done":
        ctx = get_context(chat_id)
        files = ctx.get("files", [])
        if not files:
            feishu.reply_message(message_id, "⚠️ 队列为空，请先发送简历")
            return
        feishu.reply_message(message_id, f"🚀 开始解析 {len(files)} 份简历...")
        result = resume_pipeline.process_batch(files, chat_id=chat_id, owner_id=user_id)
        _conversations[chat_id] = {"mode": "", "history": [], "files": [], "context": {},
                                   "last_activity": time.time()}

    elif cmd == "/match":
        _conversations[chat_id] = {"mode": "waiting_jd", "history": [], "files": [],
                                   "context": {}, "last_activity": time.time()}
        feishu.reply_message(message_id, "📝 请发送职位描述（JD）")

    elif cmd == "/search":
        if not args:
            feishu.reply_message(message_id, "⚠️ 请输入关键词，例如 /search Python 后端")
            return
        results = get_storage().search_candidates(args, limit=10)
        if not results:
            feishu.reply_message(message_id, f"未找到「{args}」相关候选人")
            return
        lines = [f"• {c.get('name', '')} · {c.get('current_role', '')} @ {c.get('current_company', '')}"
                 for c in results]
        feishu.reply_message(message_id, f"🔍「{args}」结果：\n" + "\n".join(lines))

    elif cmd == "/stats":
        stats = get_storage().get_stats()
        feishu.reply_message(message_id,
                             f"📊 系统统计\n"
                             f"候选人 {stats['candidates']} · 岗位 {stats['active_jobs']}\n"
                             f"匹配 {stats['matches']} · 反馈 {stats['feedback']}")

    elif cmd == "/jobs":
        jobs = get_storage().list_jobs(limit=10)
        if not jobs:
            feishu.reply_message(message_id, "暂无活跃岗位")
            return
        lines = [f"• {j.get('title', '')} @ {j.get('company', '')}"
                 for j in jobs]
        feishu.reply_message(message_id, "💼 活跃岗位：\n" + "\n".join(lines))

    elif cmd == "/candidates":
        cands = get_storage().list_candidates(limit=10)
        if not cands:
            feishu.reply_message(message_id, "人才库暂无数据")
            return
        lines = [f"• {c.get('name', '')} · {c.get('current_role', '')} @ {c.get('current_company', '')}"
                 for c in cands]
        feishu.reply_message(message_id, "👤 最近入库：\n" + "\n".join(lines))

    elif cmd == "/feedback":
        _conversations[chat_id] = {"mode": "waiting_feedback", "history": [], "files": [],
                                   "context": {"entity_id": args}, "last_activity": time.time()}
        feishu.reply_message(message_id, "📝 请描述你的反馈")

    else:
        feishu.reply_message(message_id, f"未知命令 {cmd}，输入 /help 查看帮助")


async def handle_ai_conversation(feishu, text: str, message_id: str,
                                 chat_id: str, user_id: str):
    feishu.reply_message(message_id, "🤔 思考中...")

    try:
        client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.LLM_BASE_URL,
        )

        ctx = get_context(chat_id)
        history = ctx.get("history", [])

        messages = [{"role": "system", "content": AI_SYSTEM_PROMPT}]
        for h in history[-6:]:
            messages.append(h)
        messages.append({"role": "user", "content": text})

        resp = client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=2048,
        )
        reply = resp.choices[0].message.content

        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": reply})
        ctx["history"] = history[-20:]
        ctx["mode"] = ""

        feishu.reply_message(message_id, reply)

    except Exception as e:
        logger.error(f"AI conversation error: {e}")
        feishu.reply_message(message_id, f"❌ 回复失败：{str(e)[:100]}")
