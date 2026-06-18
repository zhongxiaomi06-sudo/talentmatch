"""
卡片构建器 — 飞书消息卡片模板
从 feishu_client.py 拆出，纯函数，无状态
"""
from __future__ import annotations
from typing import Optional, Dict, Any, List
from datetime import datetime

# ─── 工具函数 ──────────────────────────────────────

def _color(score: float) -> str:
    if score >= 80: return "green"
    if score >= 60: return "blue"
    if score >= 40: return "yellow"
    return "red"

def _level(score: float) -> str:
    if score >= 80: return "优秀"
    if score >= 60: return "良好"
    if score >= 40: return "待定"
    return "不合适"

def _s(s: str) -> str:
    return s if s and s != "None" else ""

def _tag(text: str, color: str = "blue") -> dict:
    return {"tag": "markdown", "content": f"<font color='{color}'>{text}</font>"}

# ─── 候选人卡片 ────────────────────────────────────

def build_resume_card(candidate: dict, match_info: Optional[dict] = None) -> dict:
    name = _s(candidate.get("name", "未知"))
    role = _s(candidate.get("current_role"))
    company = _s(candidate.get("current_company"))
    exp = candidate.get("years_experience", 0)
    edu = candidate.get("education", "")
    skills = _s(candidate.get("skills_formatted", candidate.get("skills_str", "")))
    score = match_info.get("overall_score", 0) if match_info else 0
    score_pct = round(score * 100)

    header = f"📄 {name}" + (f" | {score_pct}分" if score else "")
    lines = [f"**{role}** @ {company}" if role and company else f"**{role or company or '未知'}**"]
    lines.append(f"经验 {exp} 年" + (f" · {edu}" if edu else ""))
    if skills:
        lines.append(f"技能: {skills}")
    if match_info:
        lines.append(f"匹配度: {score_pct}% ({_level(score)})")

    elements = [{"tag": "markdown", "content": "\n".join(lines)}]
    if candidate.get("raw_text"):
        raw = candidate["raw_text"][:500]
        elements.append({"tag": "markdown", "content": f"简历摘要:\n{raw}"})

    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": header}, "template": _color(score_pct) if score else "blue"},
        "elements": elements,
    }

# ─── 匹配结果卡片 ──────────────────────────────────

def build_match_card(matches: list, job_title: str = "") -> dict:
    title = job_title or "人岗匹配"
    header_text = f"⚡ 匹配结果 — {title}"
    elements = []
    for m in matches[:10]:
        name = m.get("candidate_name", "?")
        score = round(m.get("overall_score", 0) * 100)
        role = m.get("current_role", "")
        company = m.get("current_company", "")
        color = _color(score)
        line = f"**{name}** · <font color='{color}'>{score}分</font>"
        if role:
            line += f"\n{role} @ {company}" if company else f"\n{role}"
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": line}})

    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": header_text}, "template": "blue"},
        "elements": elements,
    }

# ─── 进度卡片 ──────────────────────────────────────

def build_progress_card(task_id: str, status: str, progress: float, message: str = "") -> dict:
    bar = "▓" * int(progress * 10) + "░" * (10 - int(progress * 10))
    elements = [{"tag": "markdown", "content": f"任务: `{task_id}`\n进度: [{bar}] {int(progress*100)}%\n状态: {status}"}]
    if message:
        elements.append({"tag": "markdown", "content": message})
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": "⏳ 处理中"}, "template": "blue"},
        "elements": elements,
    }

# ─── Agent 结果卡片 ────────────────────────────────

def build_agent_result_card(result: dict) -> dict:
    agent = result.get("agent", "未知")
    status = result.get("status", "unknown")
    output = result.get("output", "")
    color = "green" if status == "ok" else "red"
    elements = [{"tag": "markdown", "content": f"Agent: {agent}\n状态: {status}\n\n{str(output)[:1000]}"}]
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": f"🤖 {agent}"}, "template": color},
        "elements": elements,
    }

# ─── 面试卡片 ──────────────────────────────────────

def build_interview_card(plan: dict) -> dict:
    name = plan.get("candidate_name", "?")
    job = plan.get("job_title", "?")
    date = plan.get("interview_date", "待定")
    status = plan.get("status", "pending")
    color_map = {"pending": "blue", "confirmed": "green", "completed": "purple", "cancelled": "red"}
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": f"🎯 面试安排 — {name}"}, "template": color_map.get(status, "blue")},
        "elements": [
            {"tag": "markdown", "content": f"候选人: {name}\n职位: {job}\n时间: {date}\n状态: {status}"},
        ],
    }

# ─── 外联草稿卡片 ──────────────────────────────────

def build_outreach_card(draft: dict) -> dict:
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": "✉️ 外联草稿"}, "template": "blue"},
        "elements": [{"tag": "markdown", "content": draft.get("content", "无内容")[:2000]}],
    }

# ─── 偏见审计卡片 ──────────────────────────────────

def build_bias_audit_card(audit: dict) -> dict:
    issues = audit.get("issues", [])
    score = audit.get("fairness_score", 100)
    color = "green" if score >= 80 else ("yellow" if score >= 60 else "red")
    elements = [{"tag": "markdown", "content": f"公平性评分: {score}/100"}]
    for issue in issues[:5]:
        elements.append({"tag": "markdown", "content": f"⚠️ {issue}"})
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": "⚖️ 偏见审计"}, "template": color},
        "elements": elements,
    }

# ─── 职位卡片 ──────────────────────────────────────

def build_job_card(job: dict) -> dict:
    title = job.get("title", "未知职位")
    company = _s(job.get("company"))
    salary = _s(job.get("salary_range"))
    desc = job.get("description", "")[:500]
    lines = [f"**{company}**" if company else "", f"薪资: {salary}" if salary else "", f"\n{desc}" if desc else ""]
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": f"📋 {title}"}, "template": "blue"},
        "elements": [{"tag": "markdown", "content": "\n".join(filter(None, lines))}],
    }

# ─── 候选人详情卡片 ────────────────────────────────

def build_candidate_card(candidate: dict) -> dict:
    return build_resume_card(candidate)

# ─── 仪表盘卡片 ────────────────────────────────────

def build_dashboard_card(stats: dict) -> dict:
    elements = [
        {"tag": "markdown", "content": f"📊 人才库: {stats.get('candidates', 0)} 人\n📋 活跃职位: {stats.get('active_jobs', 0)} 个\n⚡ 匹配记录: {stats.get('matches', 0)} 条\n💬 反馈: {stats.get('feedback', 0)} 条"},
    ]
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": "📈 系统概览"}, "template": "blue"},
        "elements": elements,
    }

# ─── 错误卡片 ──────────────────────────────────────

def build_error_card(message: str, details: str = "") -> dict:
    elements = [{"tag": "markdown", "content": f"❌ {message}"}]
    if details:
        elements.append({"tag": "markdown", "content": f"详情: {details[:500]}"})
    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": "⚠️ 错误"}, "template": "red"},
        "elements": elements,
    }
