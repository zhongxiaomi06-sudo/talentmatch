"""Match Engine v2 — rule-based multi-dimensional scoring"""
from __future__ import annotations
import json
from typing import List, Optional, Dict
from loguru import logger

from .models import MatchScore
from .rules.base import MatchRule, RuleResult
from .rules.skill_rule import SkillRule
from .rules.company_rule import CompanyRule
from .rules.experience_rule import ExperienceRule
from .rules.salary_rule import SalaryRule
from .rules.stability_rule import StabilityRule
from .config.loader import reload_configs


class MatchEngine:
    """Scoring engine with pluggable rules and weight overrides."""

    def __init__(self, rules: List[MatchRule] = None, weights: Dict[str, float] = None):
        self.rules = rules or [
            SkillRule(),
            ExperienceRule(),
            CompanyRule(),
            SalaryRule(),
            StabilityRule(),
        ]
        self.weights = weights or {}

    def compute(self, candidate: dict, job: dict) -> MatchScore:
        result = RuleResult().compute(self.rules, candidate, job, self.weights)

        all_matched = []
        all_missing = []
        reasoning_parts = []

        for rule in self.rules:
            d = result.details.get(rule.name, {})
            if isinstance(d, dict):
                all_matched.extend(d.get("matched_skills", []))
                all_missing.extend(d.get("missing_skills", []))
                if d.get("note"):
                    reasoning_parts.append(d["note"])

        all_matched = list(dict.fromkeys(all_matched))
        all_missing = list(dict.fromkeys(all_missing))

        name = candidate.get("name", candidate.get("candidate_name", "候选人"))
        title = job.get("title", "岗位")
        if result.final_score >= 0.7:
            reasoning_parts.insert(0, f"{name}与{title}匹配度较高")
        elif result.final_score >= 0.5:
            reasoning_parts.insert(0, f"{name}与{title}基本匹配")
        else:
            reasoning_parts.insert(0, f"{name}与{title}匹配度偏低")

        # "三好标准" 三好打分：学历好 + 公司好 + 稳定性好
        education_score = self._compute_education_score(candidate)
        stability_score = round(result.scores.get("stability", 0.65), 3)
        company_score = round(result.scores.get("company", 0), 3)

        return MatchScore(
            candidate_id=candidate.get("id", ""),
            candidate_name=candidate.get("name", candidate.get("candidate_name", "")),
            job_id=job.get("id", ""),
            job_title=job.get("title", ""),
            overall_score=round(result.final_score, 3),
            skill_score=round(result.scores.get("skill", 0), 3),
            experience_score=round(result.scores.get("experience", 0), 3),
            education_score=round(education_score, 3),
            project_score=round(stability_score, 3),  # project_score 槽位复用为稳定性分
            signal_score=round(company_score, 3),
            matched_skills=all_matched,
            missing_skills=all_missing,
            strengths=all_matched[:5],
            gaps=all_missing[:5],
            reasoning="；".join(filter(None, reasoning_parts)),
            recommendation=result.recommendation,
        )

    def _compute_education_score(self, candidate: dict) -> float:
        """三好标准·学历好 — 根据教育背景动态打分"""
        import json
        edu = candidate.get("education", [])
        if isinstance(edu, str):
            try:
                edu = json.loads(edu)
            except Exception:
                edu = []
        if not edu or not isinstance(edu, list):
            return 0.5  # 无学历信息 → 中性分

        edu_text = " ".join(
            str(e) if isinstance(e, str) else " ".join(str(v) for v in e.values())
            for e in edu
        ).lower()

        # 层级加分
        score = 0.55  # baseline
        if any(k in edu_text for k in ("博士", "phd", "doctor")):
            score += 0.15
        if any(k in edu_text for k in ("硕士", "master", "ms ", "m.s.", "mba")):
            score += 0.10
        if any(k in edu_text for k in ("学士", "本科", "bachelor", "bs ", "b.s.", "b.a.")):
            score += 0.05

        # 学校档次加分 (国内顶尖)
        top_cn = ("清华", "北大", "浙江大学", "上海交大", "复旦", "南京大学", "中科大", "哈工大", "西安交大", "华中科大", "武汉大学", "中山大学", "中国人民大学", "同济", "北航", "北理工", "南开", "天津大学", "东南大学", "电子科大")
        if any(k in edu_text for k in top_cn):
            score += 0.12
        elif any(k in edu_text for k in ("985", "211")):
            score += 0.08

        # 海外顶尖
        top_ww = ("qs前50", "qs top 50", "常春藤", "ivy", "mit", "stanford", "harvard", "oxford", "cambridge", "berkeley", "cmu", "princeton", "yale", "columbia", "eth", "imperial")
        if any(k in edu_text for k in top_ww):
            score += 0.15

        return min(score, 1.0)

    def reload_rules(self):
        reload_configs()
        self.rules = [
            SkillRule(), ExperienceRule(), CompanyRule(),
            SalaryRule(), StabilityRule(),
        ]
        logger.info("Match rules reloaded from config")

    @staticmethod
    def default_engine() -> "MatchEngine":
        return MatchEngine()
