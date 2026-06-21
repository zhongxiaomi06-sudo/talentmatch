"""修复 fast-match — 支持 JSON body + 修复 FK 约束"""
import re, json, uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Body, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from fastapi import UploadFile, File
import os
from loguru import logger
from storage import get_storage
from matching.unified_engine import UnifiedMatchEngine, candidate_from_storage, job_from_storage

router = APIRouter(tags=["match"])
_engine = UnifiedMatchEngine()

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
            cv = candidate_from_storage(full)
            jv = job_from_storage({"required_skills": job["required_skills"],
                                   "preferred_skills": job["preferred_skills"],
                                   "min_years_experience": job["min_years_experience"],
                                   "max_years_experience": job.get("max_years_experience", 99),
                                   "salary_range": job.get("salary_range", ""),
                                   "title": job["title"],
                                   "company": job["company"]})
            result = _engine.compute_match(cv, jv)
            results.append({
                "candidate_id": c['id'],
                "candidate_name": full.get("name", "未知"),
                "current_role": full.get("current_role", ""),
                "current_company": full.get("current_company", ""),
                "overall_score": result.overall_score,
                "matched_skills": result.matched_skills,
                "missing_skills": result.missing_skills,
                "recommendation": result.recommendation,
                "explanation": result.explanation,
                "dimensions": [{"name": d.name, "score": d.score, "weight": d.weight, "evidence": d.evidence}
                               for d in result.dimensions],
            })

        results.sort(key=lambda m: m["overall_score"], reverse=True)

        # 保存匹配记录 — 用 INSERT OR IGNORE 避免 FK 约束错误
        try:
            conn = get_storage()._get_conn()
            now = datetime.now().isoformat()
            job_id = f"fast_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            for r in results[:limit]:
                mid = str(uuid.uuid4())
                dim_score = {d.name: d.score for d in result.dimensions}
                conn.execute(
                    """INSERT OR IGNORE INTO matches
                       (id, candidate_id, job_id, overall_score, skill_score, experience_score,
                        matched_skills, missing_skills, reasoning, recommendation, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (mid, r["candidate_id"], job_id,
                     r["overall_score"],
                     dim_score.get("skill_match", 0.0),
                     dim_score.get("experience", 0.0),
                     json.dumps(r["matched_skills"]), json.dumps(r["missing_skills"]),
                     r.get("explanation", "")[:500],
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
        _engine.save_weights()
        return {"status": "ok", "message": "权重已保存到 scoring_weights.json"}
    except Exception as e:
        raise HTTPException(500, f"权重保存失败: {str(e)[:200]}")


@router.get("/match-rules")
async def get_match_rules():
    return {"weights": _engine.weights, "total_weight": round(sum(_engine.weights.values()), 2)}


def _extract_years(text: str) -> int:
    nums = re.findall(r'(\d+)[-\s]*年', text)
    return int(nums[0]) if nums else 0


def _extract_salary_range(text: str) -> str:
    match = re.search(r'(\d+[Kk]?[-\s~到至]+[\d.]+[Kk万]?)', text)
    return match.group(1) if match else ""



@router.post("/parse")
async def api_parse_resume(file: UploadFile = File(...)):
    """上传简历文件（PDF/DOCX/TXT），解析并入库"""
    from app import _pipelines
    upload_dir = os.environ.get("UPLOAD_DIR", "/opt/recruit-bot-v5/data/uploads")
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, file.filename)
    try:
        content_bytes = await file.read()
        with open(file_path, "wb") as f:
            f.write(content_bytes)
    except Exception as e:
        raise HTTPException(500, f"文件保存失败: {str(e)[:200]}")
    
    resume_pipeline = _pipelines.get("resume_pipeline")
    if not resume_pipeline:
        raise HTTPException(500, "简历解析管道未初始化")
    
    try:
        result = resume_pipeline.process_file(file_path)
    except Exception as e:
        raise HTTPException(500, f"简历解析失败: {str(e)[:200]}")
    
    if result.get("status") == "ok":
        storage = get_storage()
        candidate = storage.get_candidate(result.get("candidate_id", ""))
        if candidate:
            return {"status": "ok", "candidate": candidate, "candidate_id": candidate.get("id")}
        return {"status": "ok", "candidate_id": result.get("candidate_id")}
    return JSONResponse(status_code=500, content=result)

__all__ = ["router"]
