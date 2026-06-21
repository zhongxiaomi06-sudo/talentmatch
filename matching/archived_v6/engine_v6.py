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

        return MatchScore(
            candidate_id=candidate.get("id", ""),
            candidate_name=candidate.get("name", candidate.get("candidate_name", "")),
            job_id=job.get("id", ""),
            job_title=job.get("title", ""),
            overall_score=round(result.final_score, 3),
            skill_score=round(result.scores.get("skill", 0), 3),
            experience_score=round(result.scores.get("experience", 0), 3),
            education_score=0.7,
            project_score=0.5,
            signal_score=round(result.scores.get("company", 0), 3),
            matched_skills=all_matched,
            missing_skills=all_missing,
            strengths=all_matched[:5],
            gaps=all_missing[:5],
            reasoning="；".join(filter(None, reasoning_parts)),
            recommendation=result.recommendation,
        )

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
