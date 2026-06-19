"""修复 fast-match — 支持 JSON body + 修复 FK 约束"""
import re, json, uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Body, Query
from pydantic import BaseModel, Field
from loguru import logger
from storage import get_storage
from matching.engine import MatchEngine

router = APIRouter(tags=["match"])
_engine = MatchEngine.default_engine()

COMMON_TECH_SKILLS = [
    'Python', 'Java', 'React', 'SQL', 'PyTorch', 'TensorFlow', 'Spring',
    'Docker', 'K8s', 'TypeScript', 'Node.js', 'Redis', 'Kafka', 'AWS',
    'GCP', 'NLP', 'RAG', 'LangChain', 'Go', 'Rust', 'Flutter', 'Vue',
    'Angular', 'MongoDB', 'PostgreSQL', 'MySQL', 'Spark', 'Flink',
    'Hadoop', '微服务', '高并发', '分布式',
]


class FastMatchRequest(BaseModel):
    jd_text: str = Field(..., min_length=1, description="JD描述文本")
    limit: int = Field(default=10, ge=1, le=50, description="返回结果数量")


@router.post("/fast-match")
async def fast_match(req: FastMatchRequest):
    """快速匹配：输入JD文本 → 匹配最合适的候选人"""
    jd_text = req.jd_text
    limit = req.limit
    try:
        skill_keywords = re.findall(r'[A-Za-z#+.-]+(?:\s*[A-Za-z#+.-]+)*', jd_text)
        skill_keywords = [s.strip() for s in skill_keywords if len(s.strip()) > 1]
        found = [s for s in COMMON_TECH_SKILLS
                 if any(s.lower() in kw.lower() for kw in skill_keywords)]

        seen = set()
        cands = []
        for skill in found[:5]:
            for c in get_storage().search_candidates(skill, limit=3):
                if c['id'] not in seen:
                    seen.add(c['id'])
                    cands.append(c)
        if len(cands) < 3:
            for word in [w for w in jd_text.split() if len(w) > 1][:10]:
                for c in get_storage().search_candidates(word, limit=3):
                    if c['id'] not in seen:
                        seen.add(c['id'])
                        cands.append(c)

        if not cands:
            return {"matches": [], "total": 0, "message": "未找到匹配候选人"}

        job = {
            "title": "JD快速匹配", "company": "",
            "required_skills": found, "preferred_skills": [],
            "min_years_experience": _extract_years(jd_text),
            "max_years_experience": None,
            "salary_range": _extract_salary_range(jd_text),
        }

        results = []
        for c in cands:
            full = get_storage().get_candidate(c['id'])
            if not full:
                continue
            ms = _engine.compute(full, job)
            results.append({
                "candidate_id": c['id'],
                "candidate_name": full.get("name", "未知"),
                "current_role": full.get("current_role", ""),
                "current_company": full.get("current_company", ""),
                "overall_score": ms.overall_score,
                "skill_score": ms.skill_score,
                "experience_score": ms.experience_score,
                "matched_skills": ms.matched_skills,
                "missing_skills": ms.missing_skills,
                "strengths": ms.strengths,
                "gaps": ms.gaps,
                "recommendation": ms.recommendation,
            })

        results.sort(key=lambda m: m["overall_score"], reverse=True)

        # 保存匹配记录 — 用 INSERT OR IGNORE 避免 FK 约束错误
        try:
            conn = get_storage()._get_conn()
            now = datetime.now().isoformat()
            job_id = f"fast_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            for r in results[:limit]:
                mid = str(uuid.uuid4())
                conn.execute(
                    """INSERT OR IGNORE INTO matches 
                       (id, candidate_id, job_id, overall_score, skill_score, experience_score,
                        matched_skills, missing_skills, strengths, gaps, reasoning, recommendation, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (mid, r["candidate_id"], job_id,
                     r["overall_score"], r["skill_score"], r["experience_score"],
                     json.dumps(r["matched_skills"]), json.dumps(r["missing_skills"]),
                     json.dumps(r["strengths"]), json.dumps(r["gaps"]),
                     f"快速匹配: {r['candidate_name']} ({r['recommendation']})",
                     r["recommendation"], now)
                )
            conn.commit()
            conn.close()
        except Exception as save_err:
            logger.warning(f"保存匹配记录到数据库失败: {save_err}")

        return {"matches": results[:limit], "total": len(results)}

    except Exception as e:
        logger.error(f"fast-match 内部错误: {e}")
        raise HTTPException(500, f"匹配失败: {str(e)[:200]}")


@router.post("/reload-rules")
async def reload_rules():
    try:
        _engine.reload_rules()
        return {"status": "ok", "message": "规则配置已重新加载"}
    except Exception as e:
        raise HTTPException(500, f"规则重载失败: {str(e)[:200]}")


@router.get("/match-rules")
async def get_match_rules():
    rules_info = [{"name": r.name, "weight": r.weight} for r in _engine.rules]
    return {"rules": rules_info, "total_rules": len(rules_info),
            "total_weight": round(sum(r.weight for r in _engine.rules), 2)}


def _extract_years(text: str) -> int:
    nums = re.findall(r'(\d+)[-\s]*年', text)
    return int(nums[0]) if nums else 0


def _extract_salary_range(text: str) -> str:
    match = re.search(r'(\d+[Kk]?[-\s~到至]+[\d.]+[Kk万]?)', text)
    return match.group(1) if match else ""


__all__ = ["router"]

@router.get("/history")
async def match_history(limit: int = 20):
    """最近匹配历史"""
    conn = get_storage()._get_conn()
    rows = conn.execute(
        "SELECT * FROM matches ORDER BY created_at DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
