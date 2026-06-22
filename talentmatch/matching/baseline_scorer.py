"""Baseline ATS scorer for candidates — called on save_candidate and batch migration.
Pure rules, no LLM needed."""
from __future__ import annotations
import json
import re
from typing import Optional, List, Dict, Any


def compute_baseline_score(candidate: dict) -> float:
    """Compute a baseline ATS score from candidate data.

    Score 0-100, based on:
    - Years experience (0-25)
    - Skills count & quality (0-30)
    - Education level (0-20)
    - Role seniority (0-15)
    - Career stability (0-10)
    - AI skill bonus (0-15)
    """
    score = 0.0
    
    # ── 1. Years experience (0-25) ──
    years = _safe_int(candidate.get("years_experience", 0))
    if years <= 0:
        score += 2
    elif years <= 2:
        score += 8
    elif years <= 5:
        score += 15
    elif years <= 10:
        score += 22
    elif years <= 15:
        score += 25
    else:
        score += 22  # over 15 slightly lower (may be overqualified)
    
    # ── 2. Skills (0-30) ──
    skills_raw = candidate.get("skills", "[]")
    if isinstance(skills_raw, str):
        try:
            skills = json.loads(skills_raw) if skills_raw.startswith("[") else []
        except (json.JSONDecodeError, TypeError):
            skills = []
    else:
        skills = skills_raw or []
    
    tech_keywords = {
        "python", "java", "javascript", "typescript", "go", "rust", "c++", "c#",
        "react", "vue", "angular", "node.js", "flask", "fastapi", "spring",
        "docker", "kubernetes", "k8s", "aws", "gcp", "azure", "terraform",
        "sql", "mysql", "postgresql", "mongodb", "redis", "kafka",
        "pytorch", "tensorflow", "nlp", "llm", "aigc", "machine learning",
        "deep learning", "data science", "spark", "hadoop", "flink",
        "git", "ci/cd", "linux", "devops", "sre",
    }
    tech_count = sum(1 for s in skills if s.strip().lower() in tech_keywords)
    soft_count = len(skills) - tech_count
    
    total_skills = len(skills)
    if total_skills == 0:
        score += 2
    elif total_skills <= 3:
        score += 8 + tech_count * 2
    elif total_skills <= 6:
        score += 15 + tech_count * 1.5
    elif total_skills <= 10:
        score += 22 + tech_count
    else:
        score += 28
    
    score = min(score, 30)  # cap skills portion
    
    # ── 3. Education (0-20) ──
    edu_raw = candidate.get("education", "[]")
    if isinstance(edu_raw, str):
        try:
            edu_list = json.loads(edu_raw) if edu_raw.startswith("[") else []
        except (json.JSONDecodeError, TypeError):
            edu_list = []
    else:
        edu_list = edu_raw or []
    
    edu_text = " ".join(str(e) for e in edu_list) if isinstance(edu_list, list) else str(edu_list)
    
    if "博士" in edu_text or "phd" in edu_text.lower():
        score += 18
    elif "硕士" in edu_text or "master" in edu_text.lower():
        score += 15
    elif "研究生" in edu_text:
        score += 15
    elif "本科" in edu_text or "bachelor" in edu_text.lower():
        score += 10
    elif "大专" in edu_text or "专科" in edu_text:
        score += 5
    else:
        score += 3
    
    if "清华" in edu_text or "北大" in edu_text or "tsinghua" in edu_text.lower() or "pku" in edu_text.lower():
        score += 5
    elif "985" in edu_text or "211" in edu_text:
        score += 3
    
    # ── 4. Role seniority (0-15) ──
    role = (candidate.get("current_role", "") or "").lower()
    if any(kw in role for kw in ["总监", "director", "vp", "副总裁", "cto", "首席"]):
        score += 14
    elif any(kw in role for kw in ["经理", "manager", "lead", "leader", "负责人", "架构", "architect"]):
        score += 10
    elif any(kw in role for kw in ["高级", "senior", "staff", "principal"]):
        score += 7
    elif any(kw in role for kw in ["中级", "mid", "engineer", "开发", "developer"]):
        score += 4
    elif any(kw in role for kw in ["初级", "junior", "助理", "assistant", "实习", "intern"]):
        score += 2
    else:
        score += 3  # unknown role
    
    # ── 5. Career stability (0-10) ──
    stability = candidate.get("career_stability", "") or ""
    if "稳定" in stability or "长期" in stability:
        score += 8
    elif "一般" in stability:
        score += 5
    
    # ── 6. AI skill bonus (0-15) ──
    ai_keywords = {
        "llm", "大模型", "大语言模型", "aigc", "rag", "langchain", "fine-tune", "微调", "rlhf",
        "agent", "prompt engineering",
        "推荐系统", "推荐算法", "搜索算法", "nlp", "自然语言处理", "计算机视觉", "cv",
        "语音识别", "transformer", "bert", "gpt", "diffusion", "stable diffusion",
        "machine learning", "deep learning", "pytorch", "tensorflow", "jax",
        "scikit-learn", "onnx", "机器学习", "深度学习", "数据科学",
        "ml", "dl",
    }
    ai_hit = sum(1 for s in skills if s.strip().lower() in ai_keywords)
    if ai_hit >= 5:
        score += 15
    elif ai_hit >= 3:
        score += 12
    elif ai_hit >= 2:
        score += 8
    elif ai_hit >= 1:
        score += 4

    # ── Company name presence bonus ──
    if candidate.get("current_company") and len(candidate["current_company"].strip()) > 1:
        score += 2
    
    # ── Summary presence ──
    if candidate.get("summary") and len(candidate["summary"].strip()) > 10:
        score += 3
    
    return min(round(score, 1), 100.0)


def _safe_int(v, default=0) -> int:
    try:
        return int(float(v))
    except (ValueError, TypeError):
        return default


def batch_migrate() -> Dict[str, Any]:
    """Run as a standalone script to backfill ats_score."""
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from storage.sqlite_backend import SqliteBackend
    
    storage = SqliteBackend()
    conn = storage._get_conn()
    
    # Get all candidates with zero or NULL ats_score
    rows = conn.execute(
        "SELECT * FROM candidates WHERE ats_score IS NULL OR ats_score = 0"
    ).fetchall()
    
    updated = 0
    errors = 0
    for row in rows:
        try:
            cand = storage._row_to_dict(row)
            cid = cand["id"]
            score = compute_baseline_score(cand)
            if score > 0:
                conn.execute("UPDATE candidates SET ats_score = ? WHERE id = ?", (score, cid))
                updated += 1
        except Exception as e:
            errors += 1
    
    conn.commit()
    conn.close()
    return {"total_candidates": len(rows), "updated": updated, "errors": errors}


if __name__ == "__main__":
    result = batch_migrate()
    print(f"Migration result: {result}")
