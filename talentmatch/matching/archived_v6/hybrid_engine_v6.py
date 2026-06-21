"""
Hybrid Match Engine — 规则引擎 + ML 混合评分
将 lightweight_predictor 注入现有 MatchEngineV2
"""
from __future__ import annotations
import json
from typing import List, Optional, Dict
from loguru import logger

from .models import MatchScore
from .engine import MatchEngine as RuleEngine
from training.lightweight_predictor import LightweightPredictor


class HybridEngine:
    """
    混合评分引擎
    final_score = 0.6 × rule_score + 0.4 × ml_score
    
    规则引擎：可解释，覆盖显性匹配（技能/经验/公司）
    ML模型：泛化能力，覆盖隐性匹配（职级含金量/公司层级）
    """

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.rule_engine = RuleEngine()
        self.ml_predictor = LightweightPredictor()
        self.weights = weights or {
            "rule": 0.6,   # 规则引擎权重
            "ml": 0.4,     # ML模型权重
        }
        logger.info(f"HybridEngine initialized (rule={self.weights['rule']}, ml={self.weights['ml']})")

    def compute(self, candidate: dict, job: dict) -> MatchScore:
        """混合评分"""
        # 规则引擎评分
        rule_score = self.rule_engine.compute(candidate, job)
        
        # ML 评分
        ml_raw = self.ml_predictor.predict(candidate, job)
        
        # 混合
        blended = (
            self.weights["rule"] * rule_score.overall_score +
            self.weights["ml"] * ml_raw
        )
        blended = max(0.0, min(1.0, blended))
        
        # 推荐级别
        if blended >= 0.85: rec = "强推"
        elif blended >= 0.70: rec = "推荐"
        elif blended >= 0.50: rec = "可考虑"
        else: rec = "不推荐"
        
        # 合并 reasoning
        rule_reason = rule_score.reasoning
        ml_note = f"ML模型评分: {ml_raw:.2f}"
        combined_reasoning = f"{rule_reason} | {ml_note}" if rule_reason else ml_note
        
        # 中文自然语言解释
        explanation = self._generate_explanation(
            candidate.get("name", candidate.get("candidate_name", "候选人")),
            job.get("title", "岗位"),
            rule_score, ml_raw, blended
        )
        
        return MatchScore(
            candidate_id=candidate.get("id", ""),
            candidate_name=candidate.get("name", candidate.get("candidate_name", "")),
            job_id=job.get("id", ""),
            job_title=job.get("title", ""),
            overall_score=round(blended, 3),
            skill_score=rule_score.skill_score,
            experience_score=rule_score.experience_score,
            education_score=rule_score.education_score,
            project_score=rule_score.project_score,
            signal_score=rule_score.signal_score,
            matched_skills=rule_score.matched_skills,
            missing_skills=rule_score.missing_skills,
            strengths=rule_score.strengths,
            gaps=rule_score.gaps,
            reasoning=combined_reasoning,
            explanation=explanation,
            recommendation=rec,
        )

    def _generate_explanation(self, name: str, title: str, 
                              rule_score: MatchScore, ml_raw: float, final: float) -> str:
        """生成猎头可读的自然语言解释"""
        parts = []
        
        # 整体判断
        if final >= 0.8:
            parts.append(f"🎯 {name}与{title}高度匹配，强烈推荐推进面试")
        elif final >= 0.6:
            parts.append(f"✅ {name}基本符合{title}要求，推荐进一步沟通")
        elif final >= 0.4:
            parts.append(f"🤔 {name}与{title}部分匹配，建议评估可培养空间")
        else:
            parts.append(f"❌ {name}与{title}匹配度较低，不建议推进")
        
        # 技能维度
        matched = rule_score.matched_skills[:4]
        missing = rule_score.missing_skills[:4]
        if matched:
            parts.append(f"  技能优势: {'、'.join(matched)}")
        if missing:
            parts.append(f"  技能差距: {'、'.join(missing)}")
        
        # 经验维度
        exp = rule_score.experience_score
        if exp >= 0.8:
            parts.append(f"  经验匹配度高")
        elif exp <= 0.4:
            parts.append(f"  经验不太匹配")
        
        # ML 补充
        if ml_raw > 0.7 and rule_score.overall_score < 0.6:
            parts.append(f"  💡 ML模型发现隐性匹配: 候选人技能含金量高于表面")
        elif ml_raw < 0.4 and rule_score.overall_score > 0.7:
            parts.append(f"  ⚠️ ML模型提示: 技能表面匹配但深度不足")
        
        return "\n".join(parts)


# 更新 MatchScore 添加 explanation 字段
# 注: 需要在 models.py 同步更新
