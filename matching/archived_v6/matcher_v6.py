"""Multi-dimensional matching engine with rule engine support"""
from __future__ import annotations
import json
import os
from typing import List, Optional
from loguru import logger

from .models import MatchScore
from .skill_normalizer import normalize_skills, normalize_skill
from resume_parser.llm_utils import get_llm_client as get_llm

DEFAULT_WEIGHTS = {"skill": 0.40, "experience": 0.25, "education": 0.10, "project": 0.15, "signal": 0.10}

DEFAULT_RULES = {
    "career_stability": {"稳定": 0.05, "一般": 0.0, "频繁跳槽": -0.10},
    "company_tier": {"FAANG": 0.10, "大厂": 0.05, "独角兽": 0.03, "上市公司": 0.02, "中小型": 0.0},
    "education_premium": {"985": 0.05, "211": 0.03, "QS50": 0.05, "QS100": 0.02},
    "tech_depth_senior": {"深": 0.05, "中": 0.0, "浅": -0.05},
}


class MatchEngine:
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None,
                 model: str = "deepseek-chat", rules: Optional[dict] = None):
        self.rules = rules or DEFAULT_RULES

    def compute_match(self, candidate: dict, job: dict) -> MatchScore:
        skill_result = self._match_skills(
            candidate.get("skills", []), job.get("required_skills", []), job.get("preferred_skills", []))
        exp_score = self._match_experience(
            candidate.get("years_experience", 0), job.get("min_years_experience", 0), job.get("max_years_experience"))
        edu_score = self._match_education(candidate.get("education", []), job.get("education", ""))
        proj_score = self._match_projects(candidate.get("projects", []), job.get("required_skills", []))
        signal_score = self._compute_signal(candidate)

        w = DEFAULT_WEIGHTS
        overall = w["skill"]*skill_result["score"] + w["experience"]*exp_score + w["education"]*edu_score + w["project"]*proj_score + w["signal"]*signal_score
        overall = self._apply_rules(candidate, overall)
        overall = max(0.0, min(1.0, overall))

        if overall >= 0.85: rec = "强推"
        elif overall >= 0.70: rec = "推荐"
        elif overall >= 0.50: rec = "可考虑"
        else: rec = "不推荐"

        return MatchScore(
            candidate_id=candidate.get("id", ""), candidate_name=candidate.get("name", candidate.get("candidate_name", "")),
            job_id=job.get("id", ""), job_title=job.get("title", ""),
            overall_score=round(overall, 3), skill_score=round(skill_result["score"], 3),
            experience_score=round(exp_score, 3), education_score=round(edu_score, 3),
            project_score=round(proj_score, 3), signal_score=round(signal_score, 3),
            matched_skills=skill_result["matched"], missing_skills=skill_result["missing"],
            strengths=skill_result["matched"][:5], gaps=skill_result["missing"][:5],
            reasoning=self._generate_reasoning(candidate, job, skill_result, overall),
            recommendation=rec)

    def _match_skills(self, candidate_skills, required, preferred):
        c_norm = set(normalize_skills(candidate_skills))
        r_norm = set(normalize_skills(required))
        p_norm = set(normalize_skills(preferred))
        matched_required = c_norm & r_norm
        matched_preferred = c_norm & p_norm
        missing = r_norm - c_norm
        req_score = len(matched_required) / len(r_norm) if r_norm else 1.0
        pref_score = len(matched_preferred) / len(p_norm) if p_norm else 0.5
        return {"score": 0.7*req_score + 0.3*pref_score, "matched": list(matched_required | matched_preferred), "missing": list(missing)}

    def _match_experience(self, candidate_years, min_years, max_years):
        if min_years == 0: return 0.7
        if candidate_years >= min_years:
            if max_years and candidate_years > max_years:
                return max(0.5, 1.0 - (candidate_years - max_years)/max_years * 0.2)
            return 1.0
        return max(0.0, 1.0 - (min_years - candidate_years)/min_years * 1.5)

    def _match_education(self, candidate_edu, required_edu):
        if not required_edu: return 0.7
        if not candidate_edu: return 0.3
        for edu in candidate_edu:
            degree = edu.get("degree", "").lower()
            if required_edu.lower() in degree or degree in required_edu.lower(): return 1.0
            if edu.get("is_985") or edu.get("is_qs50"): return 0.9
            if edu.get("is_211"): return 0.8
        return 0.4

    def _match_projects(self, projects, required_skills):
        if not projects or not required_skills: return 0.5
        r_norm = set(normalize_skills(required_skills))
        proj_skills = set()
        for proj in projects:
            for s in proj.get("tech_stack", []): proj_skills.add(normalize_skill(s))
        if not proj_skills: return 0.5
        overlap = proj_skills & r_norm
        return min(1.0, len(overlap) / max(len(r_norm), 1) * 1.2)

    def _compute_signal(self, candidate):
        score = 0.5
        stability = candidate.get("career_stability", "")
        score += self.rules.get("career_stability", {}).get(stability, 0.0)
        work = candidate.get("work_experience", [])
        if work:
            tier = work[0].get("company_tier", "")
            score += self.rules.get("company_tier", {}).get(tier, 0.0)
        return max(0.0, min(1.0, score))

    def _apply_rules(self, candidate, base_score):
        adjusted = base_score
        for edu in candidate.get("education", []):
            if edu.get("is_985"): adjusted += self.rules.get("education_premium", {}).get("985", 0.05)
            if edu.get("is_211"): adjusted += self.rules.get("education_premium", {}).get("211", 0.03)
            if edu.get("is_qs50"): adjusted += self.rules.get("education_premium", {}).get("QS50", 0.05)
        return adjusted

    def _generate_reasoning(self, candidate, job, skill_result, overall):
        parts = []
        name = candidate.get("name", candidate.get("candidate_name", "候选人"))
        title = job.get("title", "岗位")
        if overall >= 0.7: parts.append(f"{name}与{title}匹配度较高")
        elif overall >= 0.5: parts.append(f"{name}与{title}基本匹配")
        else: parts.append(f"{name}与{title}匹配度偏低")
        if skill_result["matched"]: parts.append(f"匹配技能: {', '.join(skill_result['matched'][:5])}")
        if skill_result["missing"]: parts.append(f"缺失技能: {', '.join(skill_result['missing'][:5])}")
        return "；".join(parts)

    def match_with_llm(self, candidate: dict, job: dict) -> MatchScore:
        base_match = self.compute_match(candidate, job)
        try:
            client, model = get_llm()
            if not client: return base_match
            prompt = f"""评估候选人与岗位的匹配度。

候选人：{candidate.get('name', candidate.get('candidate_name', ''))}
- 当前职位：{candidate.get('current_role', '')} @ {candidate.get('current_company', '')}
- 经验：{candidate.get('years_experience', 0)}年
- 技能：{', '.join(candidate.get('skills', [])[:15])}
- 亮点：{', '.join(candidate.get('highlights', [])[:5])}

岗位：{job.get('title', '')} @ {job.get('company', '')}
- 必要技能：{', '.join(job.get('required_skills', [])[:10])}
- 加分技能：{', '.join(job.get('preferred_skills', [])[:10])}

JSON格式：{{"reasoning":"","strengths":[],"gaps":[],"recommendation":""}}"""
            resp = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}],
                temperature=0.3, max_tokens=1000, response_format={"type": "json_object"})
            llm_result = json.loads(resp.choices[0].message.content)
            base_match.reasoning = llm_result.get("reasoning", base_match.reasoning)
            if llm_result.get("strengths"): base_match.strengths = llm_result["strengths"]
            if llm_result.get("gaps"): base_match.gaps = llm_result["gaps"]
            if llm_result.get("recommendation"): base_match.recommendation = llm_result["recommendation"]
        except Exception as e:
            logger.error(f"LLM match analysis failed: {e}")
        return base_match
