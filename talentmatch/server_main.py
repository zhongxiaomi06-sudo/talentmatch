#!/usr/bin/env python3
"""
猎头简历智能解析系统 · Main entry point v5
Feishu Bot + Resume Parser + Job Matcher + Talent/Job Database

Run: python3 main.py
"""
import json
import os
import sys
import time
import re
from typing import Optional
from contextlib import asynccontextmanager

# Ensure local modules are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from loguru import logger

# Load .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from bot.feishu_client import FeishuClient
from resume_parser.parser import ResumeParser
from job_parser.parser import JobParser
from matching.unified_engine import UnifiedMatchEngine
from storage.db import Storage
from pipelines.resume_pipeline import ResumePipeline
from pipelines.match_pipeline import MatchPipeline
from pipelines.task_queue import TaskQueue

from agents.router import router as agent_router, init_router as init_agent_router
from data_collection.implicit import ImplicitCollector
from data_collection.feedback import FeedbackCollector
from constants import HELP_TEXT, AI_SYSTEM_PROMPT, ERROR_SUGGESTIONS
# ── Globals ──────────────────────────────────────

storage: Optional[Storage] = None
feishu: Optional[FeishuClient] = None
resume_pipeline: Optional[ResumePipeline] = None
match_pipeline: Optional[MatchPipeline] = None
task_queue: Optional[TaskQueue] = None
tracking_middleware = None
feedback_collector = None
analytics = None

# In-memory conversation context per chat
_conversations: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global storage, feishu, resume_pipeline, match_pipeline, task_queue
    logger.info("Starting recruit-bot v5...")

    db_path = os.environ.get("DB_PATH", os.environ.get("DEPLOY_PATH", "/opt/talentmatch") + "/data/sqlite/recruit.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    storage = Storage(db_path=db_path)

    feishu = FeishuClient()

    resume_pipeline = ResumePipeline(storage=storage, feishu=feishu)
    match_pipeline = MatchPipeline(storage=storage, feishu=feishu)

    task_queue = TaskQueue()

    # Initialize agent pipeline router with storage
    init_agent_router(storage)
    logger.info("Agent pipeline (v6) initialized ✅")

    # Initialize tracking and analytics
    from tracking.middleware import TrackingMiddleware
    from tracking.analytics import Analytics
    global tracking_middleware, feedback_collector, analytics
    tracking_middleware = TrackingMiddleware(storage=storage)
    feedback_collector = FeedbackCollector(storage=storage) if storage else None
    analytics = Analytics(storage=storage, tracker=tracking_middleware)
    logger.info("Tracking & Analytics initialized ✅")

    # Initialize matching notifier
    from notify.matcher_notifier import MatcherNotifier
    global matcher_notifier
    matcher_notifier = MatcherNotifier(storage=storage, feishu=feishu, interval_seconds=300)
    matcher_notifier.start()
    logger.info("MatcherNotifier started (5min interval) ✅")

    logger.info("All components initialized ✅")
    yield
    logger.info("Shutting down...")

app = FastAPI(title="猎头简历智能解析系统", version="5.0.0", lifespan=lifespan)

# ── Friendly Error Messages ──────────────────────────────────────


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler with friendly Chinese messages."""
    from fastapi.responses import JSONResponse
    err_str = str(exc)
    
    # Map common errors to friendly messages
    for pattern, suggestion in ERROR_SUGGESTIONS.items():
        if pattern.lower() in err_str.lower():
            logger.warning(f"Handled error: {err_str[:100]} -> {suggestion}")
            return JSONResponse(
                status_code=200,
                content={
                    "code": -1,
                    "error": err_str[:200],
                    "message": f"❌ {suggestion}",
                    "detail": err_str[:300],
                }
            )
    
    # Unknown error
    logger.error(f"Unhandled exception: {err_str[:200]}")
    return JSONResponse(
        status_code=200,
        content={
            "code": -1,
            "error": err_str[:200],
            "message": "❌ 操作失败，请重试或联系管理员。",
            "detail": err_str[:300],
        }
    )



app.include_router(agent_router)
from data_collection.collect_api import router as collect_router
app.include_router(collect_router)

# ── Agent Pipeline Router (v6) ───────────────────────────
_agent_storage_ready = False


# ── Feishu Webhook ──────────────────────────────────────

@app.post("/webhook/event")
async def webhook_event(request: Request):
    body = await request.json()

    if body.get("type") == "url_verification":
        return JSONResponse({"challenge": body["challenge"]})

    header = body.get("header", {})
    event = body.get("event", {})
    event_type = header.get("event_type", "")

    if event_type != "im.message.receive_v1":
        return JSONResponse({"code": 0})

    message = event.get("message", {})
    sender = event.get("sender", {})
    message_id = message.get("message_id", "")
    chat_id = message.get("chat_id", "")
    chat_type = message.get("chat_type", "")
    msg_type = message.get("message_type", "")
    user_id = sender.get("sender_id", {}).get("open_id", "")

    logger.info(f"[EVENT] type={msg_type} chat={chat_type} user={user_id[:12]}...")

    try:
        if msg_type == "file":
            await _handle_file_message(message, message_id, chat_id, user_id, chat_type)
        elif msg_type == "image":
            await _handle_image_message(message, message_id, chat_id, user_id, chat_type)
        elif msg_type == "text":
            await _handle_text_message(message, message_id, chat_id, user_id, chat_type)
        elif msg_type == "post":
            await _handle_post_message(message, message_id, chat_id, user_id, chat_type)
        elif msg_type == "audio":
            await _handle_audio_message(message, message_id, chat_id, user_id, chat_type)
        else:
            feishu.reply_message(message_id, f"暂不支持 {msg_type} 类型消息，请发送简历文件或文本。")
    except Exception as e:
        logger.error(f"Event handler error: {e}")
        feishu.reply_message(message_id, f"❌ 处理失败: {str(e)[:100]}")

    return JSONResponse({"code": 0})


# ── Message Handlers ──────────────────────────────────────

async def _handle_file_message(message, message_id, chat_id, user_id, chat_type):
    content = json.loads(message.get("content", "{}"))
    file_key = content.get("file_key", "")
    file_name = content.get("file_name", "resume.pdf")

    feishu.reply_message(message_id, f"📥 收到文件: {file_name}\n🔍 正在解析...")

    file_path = feishu.download_file(message_id, file_key, file_name)
    if not file_path:
        feishu.reply_message(message_id, "❌ 文件下载失败，请重试")
        return

    ctx = _conversations.get(chat_id, {})
    if ctx.get("mode") == "batch":
        batch = ctx.setdefault("files", [])
        batch.append(file_path)
        feishu.reply_message(message_id, f"📦 已加入批量队列 ({len(batch)} 份)，发送 /done 开始解析")
        return

    result = resume_pipeline.process_file(file_path, chat_id=chat_id, owner_id=user_id)
    if result.get("status") == "ok":
        logger.info(f"Processed: {result['name']} ({result['candidate_id']})")
    else:
        feishu.reply_message(message_id, f"❌ 解析失败: {result.get('error', '未知错误')[:200]}")


async def _handle_image_message(message, message_id, chat_id, user_id, chat_type):
    content = json.loads(message.get("content", "{}"))
    image_key = content.get("image_key", "")

    feishu.reply_message(message_id, "🖼️ 收到图片，正在OCR识别...")

    file_path = feishu.download_image(message_id, image_key)
    if not file_path:
        feishu.reply_message(message_id, "❌ 图片下载失败")
        return

    result = resume_pipeline.process_file(file_path, chat_id=chat_id, owner_id=user_id)
    if result.get("status") == "ok":
        logger.info(f"OCR processed: {result['name']}")
    else:
        feishu.reply_message(message_id, f"❌ OCR解析失败: {result.get('error', '')[:200]}")


async def _handle_text_message(message, message_id, chat_id, user_id, chat_type):
    content = json.loads(message.get("content", "{}"))
    text = content.get("text", "").strip()
    text = re.sub(r'@_user_\d+', '', text).strip()

    if not text:
        return

    # Implicit signal detection — extract feedback from natural conversation
    try:
        collector = ImplicitCollector()
        signal = collector.analyze(text)
        if signal["signal_type"] != "none" and storage:
            logger.info(f"[IMPLICIT] signal={signal['signal_type']} confidence={signal['confidence']} "
                       f"keyword={signal['matched_keyword']}")
            if signal["detected_entity"]:
                # Try to find candidate by name and auto-tag
                candidates = storage.search_candidates_text(signal["detected_entity"], limit=1)
                if candidates:
                    cid = candidates[0].get("id", "")
                    # Save implicit feedback
                    fb_type = f"implicit_{signal['signal_type']}"
                    storage.save_feedback("candidate", cid, fb_type, 
                                         json.dumps({"keyword": signal["matched_keyword"], 
                                                      "text": text[:100]}, ensure_ascii=False),
                                         user_id)
                    # Auto-bump quality score for high-quality signals
                    if signal["signal_type"] == "high_quality":
                        c = storage.get_candidate(cid)
                        if c:
                            current = float(c.get("ats_score", 50)) if c.get("ats_score") else 50
                            storage.update_candidate(cid, {"ats_score": min(100, current + 10)})
    except Exception as e:
        logger.error(f"Implicit collection error: {e}")

    # Intent recognition for natural language commands
    intent = _detect_intent(text)
    if intent["type"] != "chat":
        logger.info(f"[INTENT] type={intent['type']} text={text[:40]}")
    
    if intent["type"] == "match_similar":
        # "还有没有类似的" → search for similar candidates
        ctx = _conversations.get(chat_id, {})
        last_jd = ctx.get("last_jd", "")
        if last_jd:
            feishu.reply_message(message_id, "🔍 正在搜索类似候选人...")
            match_pipeline.match_jd(last_jd, chat_id=chat_id, source="feishu_conversation")
        else:
            feishu.reply_message(message_id, "请先发送一个岗位描述（JD），然后我才能找类似的候选人。")
        return
    
    if intent["type"] == "ask_about_candidate":
        # "这个人怎么样" → get candidate info
        name = intent.get("candidate_name", "")
        if name and storage:
            candidates = storage.search_candidates_text(name, limit=1)
            if candidates:
                card = FeishuClient.build_candidate_card(candidates[0])
                feishu.send_card(chat_id, card)
            else:
                feishu.reply_message(message_id, f"没有找到名为「{name}」的候选人。")
        else:
            feishu.reply_message(message_id, "请告诉我你想了解哪位候选人？（发送候选人姓名）")
        return
    
    if intent["type"] == "quick_match":
        # "推荐几个" → return top N
        ctx = _conversations.get(chat_id, {})
        last_jd = ctx.get("last_jd", "")
        if last_jd:
            feishu.reply_message(message_id, "🎯 正在找最佳匹配...")
            match_pipeline.match_jd(last_jd, chat_id=chat_id, source="feishu_conversation")
        else:
            feishu.reply_message(message_id, "请先 /match 输入岗位描述。")
        return

    if text.startswith("/"):
        await _handle_command(text, message_id, chat_id, user_id)
        return

    ctx = _conversations.get(chat_id, {})

    if ctx.get("mode") == "waiting_jd":
        _conversations[chat_id] = {"mode": "", "context": {}, "last_activity": time.time()}
        feishu.reply_message(message_id, "🔍 正在匹配候选人...")
        match_pipeline.match_jd(text, chat_id=chat_id, source="feishu")
        return

    if ctx.get("mode") == "waiting_feedback":
        entity_id = ctx.get("context", {}).get("entity_id", "")
        storage.save_feedback("candidate", entity_id, "text", text, user_id)
        _conversations[chat_id] = {"mode": "", "context": {}, "last_activity": time.time()}
        feishu.reply_message(message_id, "✅ 反馈已记录，谢谢！系统会根据反馈持续优化。")
        return

    await _handle_ai_conversation(text, message_id, chat_id, user_id)


async def _handle_post_message(message, message_id, chat_id, user_id, chat_type):
    content = json.loads(message.get("content", "{}"))
    text_parts = []
    for line in content.get("content", []):
        for elem in line:
            if elem.get("tag") == "text":
                text_parts.append(elem.get("text", ""))
    text = " ".join(text_parts).strip()
    if text:
        await _handle_text_message(
            {"content": json.dumps({"text": text})},
            message_id, chat_id, user_id, chat_type
        )


async def _handle_audio_message(message, message_id, chat_id, user_id, chat_type):
    feishu.reply_message(message_id, "🎤 语音消息功能开发中，敬请期待！")


def _detect_intent(text: str) -> dict:
    """Detect user intent from natural language text — no LLM, pure rule matching."""
    t = text.strip()
    
    # Match similar candidates
    if any(kw in t for kw in ["还有没有", "类似的", "再找找", "有没有其他", "还有吗"]):
        return {"type": "match_similar", "candidate_name": "", "confidence": 0.8}
    
    # Ask about a specific candidate
    for prefix in ["这个人怎么样", "看看这个人", "帮我看看"]:
        if prefix in t:
            return {"type": "ask_about_candidate", "candidate_name": "", "confidence": 0.7}
    
    # More specific: "张三怎么样"
    import re
    m = re.search(r'([\u4e00-\u9fa5]{2,4})怎么样', t)
    if m:
        return {"type": "ask_about_candidate", "candidate_name": m.group(1), "confidence": 0.9}
    m = re.search(r'([\u4e00-\u9fa5]{2,4})这个人', t)
    if m:
        return {"type": "ask_about_candidate", "candidate_name": m.group(1), "confidence": 0.8}
    
    # Quick match / recommend
    if any(kw in t for kw in ["推荐几个", "推几个", "匹配一下", "帮我匹配"]):
        return {"type": "quick_match", "candidate_name": "", "confidence": 0.7}
    
    return {"type": "chat", "candidate_name": "", "confidence": 0.0}


async def _handle_command(text: str, message_id: str, chat_id: str, user_id: str):
    cmd = text.split()[0].lower()
    args = text[len(cmd):].strip()

    if cmd in ("/help", "/帮助"):
        feishu.reply_message(message_id, HELP_TEXT)

    elif cmd == "/batch":
        _conversations[chat_id] = {"mode": "batch", "files": [], "last_activity": time.time()}
        feishu.reply_message(message_id, "📦 批量模式已开启！\n请逐个发送简历文件，发送 /done 开始解析")

    elif cmd == "/done":
        ctx = _conversations.get(chat_id, {})
        files = ctx.get("files", [])
        if not files:
            feishu.reply_message(message_id, "⚠️ 批量队列为空，请先发送简历文件")
            return
        feishu.reply_message(message_id, f"🚀 开始批量解析 {len(files)} 份简历...")
        result = resume_pipeline.process_batch(files, chat_id=chat_id, owner_id=user_id)
        _conversations[chat_id] = {"mode": "", "context": {}, "last_activity": time.time()}

    elif cmd == "/match":
        _conversations[chat_id] = {"mode": "waiting_jd", "context": {}, "last_activity": time.time()}
        feishu.reply_message(message_id, "📋 请发送岗位需求(JD)文本，我将匹配最合适的候选人")

    elif cmd == "/search":
        if not args:
            feishu.reply_message(message_id, "请输入搜索关键词，如: /search Python后端")
            return
        results = storage.search_candidates_vector(args, limit=5)
        if not results:
            feishu.reply_message(message_id, f"未找到与「{args}」相关的候选人")
            return
        matches_data = []
        for r in results:
            skills = r.get("skills", [])
            if isinstance(skills, str):
                try:
                    skills = json.loads(skills)
                except Exception:
                    skills = []
            matches_data.append({
                "candidate_name": r.get("name", ""),
                "overall_score": r.get("_relevance", 0.5),
                "matched_skills": skills[:5],
                "missing_skills": [],
                "recommendation": "可考虑"
            })
        card = FeishuClient.build_match_card(matches_data, args)
        feishu.send_card(chat_id, card)

    elif cmd == "/stats":
        stats = storage.get_stats()
        feishu.reply_message(message_id,
            f"📊 系统统计\n"
            f"👤 候选人: {stats['candidates']} 人\n"
            f"💼 活跃岗位: {stats['active_jobs']} 个\n"
            f"🎯 匹配记录: {stats['matches']} 条\n"
            f"💬 反馈: {stats['feedback']} 条"
        )

    elif cmd == "/jobs":
        jobs = storage.list_jobs(limit=10)
        if not jobs:
            feishu.reply_message(message_id, "暂无活跃岗位")
            return
        lines = [f"• {j.get('title', '')} @ {j.get('company', '')} ({j.get('industry', '')})" for j in jobs]
        feishu.reply_message(message_id, "💼 活跃岗位:\n" + "\n".join(lines))

    elif cmd == "/candidates":
        candidates = storage.list_candidates(limit=10)
        if not candidates:
            feishu.reply_message(message_id, "人才库暂无数据")
            return
        lines = [f"• {c.get('name', '')} - {c.get('current_role', '')} @ {c.get('current_company', '')}" for c in candidates]
        feishu.reply_message(message_id, "👤 最近入库:\n" + "\n".join(lines))

    elif cmd == "/feedback":
        _conversations[chat_id] = {"mode": "waiting_feedback", "context": {"entity_id": args}, "last_activity": time.time()}
        feishu.reply_message(message_id, "📝 请描述你的反馈，系统会据此持续优化")

    else:
        feishu.reply_message(message_id, f"未知命令: {cmd}\n输入 /help 查看帮助")


async def _handle_ai_conversation(text: str, message_id: str, chat_id: str, user_id: str):
    feishu.reply_message(message_id, "🤔 思考中...")

    try:
        from openai import OpenAI
        client = OpenAI(
            api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
            base_url="https://api.deepseek.com/v1"
        )

        ctx = _conversations.get(chat_id, {})
        history = ctx.get("history", [])

        messages = [{"role": "system", "content": AI_SYSTEM_PROMPT}]
        for h in history[-6:]:
            messages.append(h)
        messages.append({"role": "user", "content": text})

        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            temperature=0.7,
            max_tokens=2048
        )
        reply = resp.choices[0].message.content

        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": reply})
        _conversations[chat_id] = {
            "mode": "",
            "history": history[-20:],
            "last_activity": time.time()
        }

        feishu.reply_message(message_id, reply)

    except Exception as e:
        logger.error(f"AI conversation error: {e}")
        feishu.reply_message(message_id, f"❌ AI回复失败: {str(e)[:100]}")


  /jobs → 查看活跃岗位
  /candidates → 查看最近入库人才

💬 其他:
  /feedback → 提交反馈
  /help → 显示此帮助

💡 提示: 直接发简历文件即可自动解析！"""


# ── Card Action Handler ──────────────────────────────────────

@app.post("/webhook/card")
async def card_action(request: Request):
    """Handle card button clicks — enhanced with tracking, feedback, and actions."""
    body = await request.json()
    action = body.get("action", {})
    value = action.get("value", {})
    action_type = value.get("action", "")
    entity_id = value.get("candidate_id", "")
    user_id = body.get("open_id", "")
    open_chat_id = body.get("open_chat_id", "")

    logger.info(f"[CARD] action={action_type} entity={entity_id[:12] if entity_id else ''} user={user_id[:12] if user_id else ''}")

    # Track the action
    if tracking_middleware:
        tracking_middleware.track_card_action(action_type, entity_id)

    # Handle each action type
    if action_type == "like":
        if storage and entity_id:
            storage.save_feedback("candidate", entity_id, "like", "", user_id)
            # Bump ATS score
            c = storage.get_candidate(entity_id)
            if c:
                current = float(c.get("ats_score", 50)) if c.get("ats_score") else 50
                new_score = min(100, current + 5)
                storage.update_candidate(entity_id, {"ats_score": new_score})
        return JSONResponse({
            "code": 0,
            "toast": "感谢反馈！已记录为准确 ✅"
        })

    elif action_type == "dislike":
        if storage and entity_id:
            storage.save_feedback("candidate", entity_id, "dislike", "", user_id)
            c = storage.get_candidate(entity_id)
            if c:
                current = float(c.get("ats_score", 50)) if c.get("ats_score") else 50
                new_score = max(0, current - 5)
                storage.update_candidate(entity_id, {"ats_score": new_score})
        return JSONResponse({
            "code": 0,
            "toast": "已记录偏差，系统将持续优化 👎"
        })

    elif action_type == "raw":
        """Show raw resume text"""
        if storage and entity_id:
            candidate = storage.get_candidate(entity_id)
            if candidate and candidate.get("raw_text"):
                return JSONResponse({"content": {"text": candidate["raw_text"][:2000]}, "msg_type": "text"})
        return JSONResponse({"code": 0, "toast": "未找到原文"})

    elif action_type == "star":
        """Mark as key candidate"""
        if storage and entity_id:
            storage.save_feedback("candidate", entity_id, "star", "", user_id)
            storage.update_candidate(entity_id, {"role_level": "starred"})
        return JSONResponse({
            "code": 0,
            "toast": "已标记为重点关注候选人 ⭐"
        })

    elif action_type == "send":
        """Mark as sent to client"""
        if storage and entity_id:
            storage.save_feedback("candidate", entity_id, "sent_to_client", "", user_id)
            c = storage.get_candidate(entity_id)
            if c:
                current = float(c.get("ats_score", 50)) if c.get("ats_score") else 50
                new_score = min(100, current + 8)
                storage.update_candidate(entity_id, {"ats_score": new_score})
        return JSONResponse({
            "code": 0,
            "toast": "已记录推荐 ✅ +8分"
        })

    elif action_type == "contact":
        """Mark as contacted"""
        if storage and entity_id:
            storage.save_feedback("candidate", entity_id, "contacted", "", user_id)
        return JSONResponse({
            "code": 0,
            "toast": "已记录沟通 💬"
        })

    elif action_type == "detail":
        """Show candidate detail card"""
        if storage and entity_id:
            candidate = storage.get_candidate(entity_id)
            if candidate:
                card = FeishuClient.build_candidate_card(candidate)
                if open_chat_id:
                    feishu.send_card(open_chat_id, card)
        return JSONResponse({"code": 0})

    elif action_type == "dashboard":
        """Show system dashboard"""
        stats = storage.get_stats() if storage else {}
        card = FeishuClient.build_dashboard_card(stats)
        if open_chat_id:
            feishu.send_card(open_chat_id, card)
        return JSONResponse({"code": 0})

    elif action_type == "dismiss":
        """Dismiss notification"""
        return JSONResponse({
            "code": 0,
            "toast": "已忽略"
        })

    else:
        logger.warning(f"Unknown card action: {action_type}")
        return JSONResponse({"code": 0})


# ── REST API ──────────────────────────────────────

@app.get("/health")
async def health():
    stats = storage.get_stats() if storage else {}
    return {"status": "ok", "app": "recruit-bot", "version": "5.0.0", "stats": stats}


@app.post("/api/parse")
async def api_parse_resume(file: UploadFile = File(...)):
    upload_dir = os.environ.get("UPLOAD_DIR", os.environ.get("DEPLOY_PATH", "/opt/talentmatch") + "/data/uploads")
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    result = resume_pipeline.process_file(file_path)
    if result.get("status") == "ok":
        return storage.get_candidate(result["candidate_id"]) or result
    return JSONResponse(status_code=500, content=result)


@app.post("/api/match")
async def api_match(jd_text: str = Form(...)):
    return match_pipeline.match_jd(jd_text, source="api")


@app.post("/api/candidates")
async def api_create_candidate(request: Request):
    """插件导入候选人"""
    import json
    data = await request.json()
    try:
        cid = storage.save_candidate({
            "name": data.get("name", ""),
            "current_role": data.get("current_role", ""),
            "current_company": data.get("current_company", ""),
            "years_experience": data.get("years_experience", 0),
            "skills": json.dumps(data.get("skills", [])) if isinstance(data.get("skills", []), list) else data.get("skills", "[]"),
            "education": json.dumps(data.get("education", [])) if isinstance(data.get("education", []), list) else data.get("education", "[]"),
            "source": data.get("source", "plugin"),
            "phone": data.get("phone", ""),
            "email": data.get("email", ""),
            "location": data.get("location", ""),
        })
        return {"status": "ok", "candidate_id": cid}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/candidates")
async def api_list_candidates(limit: int = 50, offset: int = 0):
    return storage.list_candidates(limit, offset)


@app.post("/api/collect/resume")
async def api_collect_resume(request: Request):
    """浏览器插件采集简历数据"""
    import json
    data = await request.json()
    platform = data.get("platform", "unknown")
    url = data.get("url", "")
    raw = data.get("data", {})
    
    # 保存原始数据
    import datetime
    filename = f"data/collected_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{platform}.json"
    try:
        os.makedirs("data", exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"💾 采集数据已保存: {filename}")
    except Exception as e:
        logger.error(f"保存采集数据失败: {e}")
    
    return {"status": "ok", "platform": platform}


@app.get("/api/candidates/{candidate_id}")
async def api_get_candidate(candidate_id: str):
    c = storage.get_candidate(candidate_id)
    if not c:
        raise HTTPException(404, "Candidate not found")
    return c


@app.get("/api/candidates/search/{query}")
async def api_search_candidates(query: str, limit: int = 10):
    return storage.search_candidates_vector(query, limit)


@app.get("/api/jobs")
async def api_list_jobs(status: str = "active", limit: int = 50):
    return storage.list_jobs(status, limit)


@app.post("/api/jobs")
async def api_create_job(request: Request):
    data = await request.json()
    jid = storage.save_job(data)
    return {"id": jid, "status": "ok"}


@app.get("/api/jobs/{job_id}/matches")
async def api_get_job_matches(job_id: str, limit: int = 20):
    return storage.get_job_matches(job_id, limit)


@app.get("/api/stats")
async def api_stats():
    return storage.get_stats()


# ── Entry point ──────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "8878"))
    logger.info(f"Starting recruit-bot v5 on :{port}")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
