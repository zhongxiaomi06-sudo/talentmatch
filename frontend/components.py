"""Reusable UI components"""
import streamlit as st
import pandas as pd
from datetime import datetime
from .config import MATCH_COLORS, COLORS


def score_badge(score: float, label: str = "") -> str:
    """Generate HTML for a score badge."""
    if score >= 80:
        color = MATCH_COLORS["high"]
        icon = "🟢"
    elif score >= 60:
        color = MATCH_COLORS["medium"]
        icon = "🟡"
    else:
        color = MATCH_COLORS["low"]
        icon = "🔴"
    label_text = f" {label}" if label else ""
    return f'<span style="background:{color};color:white;padding:2px 8px;border-radius:10px;font-size:0.8em">{icon}{score:.0f}{label_text}</span>'


def candidate_card(candidate: dict, expanded: bool = False):
    """Render a candidate card."""
    name = candidate.get("name", "Unknown")
    role = candidate.get("current_role", "")
    company = candidate.get("current_company", "")
    ats = candidate.get("ats_score", 0) or 0
    skills = candidate.get("skills", "")
    summary = candidate.get("summary", "")[:200] if candidate.get("summary") else ""
    
    with st.container(border=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown(f"**{name}**")
            if role or company:
                st.caption(f"{role} @ {company}" if role and company else role or company)
        with cols[1]:
            st.markdown(f"ATS: {ats:.0f}/100", help="简历质量评分")
        
        if skills:
            skill_list = skills.split(",")[:8]
            st.markdown(" ".join([f"`{s.strip()}`" for s in skill_list]))
        
        if summary and expanded:
            st.markdown(summary)
        
        return candidate.get("id", "")


def job_card(job: dict):
    """Render a job card."""
    title = job.get("title", "Unknown")
    company = job.get("company", "")
    dept = job.get("department", "")
    skills = job.get("required_skills", "")
    urgency = job.get("urgency", "normal")
    priority = job.get("priority_level", "medium")
    
    urgency_icons = {"urgent": "🔥", "high": "⚡", "normal": "📋"}
    priority_colors = {"high": "🔴", "medium": "🟡", "low": "🟢"}
    
    with st.container(border=True):
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown(f"**{title}**")
            loc = f"{company}" if company else ""
            if dept:
                loc += " · " + dept
            if loc:
                st.caption(loc)
        with cols[1]:
            st.markdown(f"{urgency_icons.get(urgency, '📋')} {priority_colors.get(priority, '🟡')}")
        
        if skills:
            skill_list = skills.split(",")[:6]
            st.markdown(" ".join([f"`{s.strip()}`" for s in skill_list]))
        
        return job.get("id", "")


def match_result_card(match: dict):
    """Render a match result card."""
    score = match.get("overall_score", 0) or 0
    name = match.get("candidate_name", match.get("candidate_id", ""))
    job_title = match.get("job_title", "")
    company = match.get("company", "")
    matched = match.get("matched_skills", "").split(",") if match.get("matched_skills") else []
    missing = match.get("missing_skills", "").split(",") if match.get("missing_skills") else []
    strengths = match.get("strengths", "")[:150]
    
    with st.container(border=True):
        cols = st.columns([1, 3, 1])
        with cols[0]:
            st.markdown(f"### {score:.0f}")
            st.caption("匹配度")
        with cols[1]:
            st.markdown(f"**{name}** -> {job_title}")
            if company:
                st.caption(company)
            if matched:
                st.markdown("✅ " + " ".join([f"`{s.strip()}`" for s in matched[:4]]))
            if missing:
                st.markdown("❌ " + " ".join([f"`{s.strip()}`" for s in missing[:3]]))
        with cols[2]:
            if strengths:
                st.caption(strengths)
        
        return match.get("id", "")


def stat_card(label: str, value, delta=None, help_text=""):
    """Render a stat card."""
    with st.container(border=True):
        st.metric(label=label, value=value, delta=delta, help=help_text)


def divider_with_text(text: str):
    """Styled divider with text."""
    border_color = COLORS.get("border", "#eee")
    text_color = COLORS.get("text_dim", "#888")
    st.markdown(
        f'<hr style="border-color:{border_color};"><div style="text-align:center;color:{text_color};font-size:0.85em">{text}</div>',
        unsafe_allow_html=True,
    )
