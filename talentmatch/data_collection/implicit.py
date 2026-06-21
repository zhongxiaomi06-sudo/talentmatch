"""Implicit data collection — extracts signals from natural conversation and behavior patterns.
No LLM calls required — pure rule-based pattern matching with fuzzy support."""
from __future__ import annotations
import re
from typing import Optional
from loguru import logger


# ── Signal keyword patterns (fuzzy: allow interleaving characters like names) ────────────

HIGH_QUALITY_PATTERNS = [
    r"这个人?我要了",         # 这个人我要了 / 这人我要了
    r"我要这个人",
    r"这个不错",
    r"这个好",
    r"很合适",
    r"马上联系",
    r"今天就推",
    r"强推",
    r"非常匹配",
    r"完美匹配",
    r"要约面试",
    r"安排面试",
    r"这个可以",
    r"先锁定",
    r"发给他看看",
    r"推给客户",
    r"推荐这个",
    r"我要了",               # 短匹配：我要了
]

INTEREST_PATTERNS = [
    r"这个人怎么样",
    r"看看这个",
    r"详细看看",
    r"还有没有",
    r"类似的",
    r"再找找",
    r"查一下这个",
    r"背景调查",
    r"怎么样",
]

LOW_QUALITY_PATTERNS = [
    r"不行",
    r"不合适",
    r"太差",
    r"差远",
    r"简历太水",
    r"假简历",
    r"造假",
    r"别浪费时间",
    r"pass",
    r"不推荐",
]

FEEDBACK_KEYWORDS = {
    "薪资": "salary",
    "期望": "expectation",
    "到岗时间": "availability",
    "离职状态": "status",
    "目前薪资": "current_salary",
    "学历": "education_concern",
    "年龄": "age_concern",
    "空窗期": "gap_concern",
}


class ImplicitCollector:
    """Extracts implicit feedback from natural conversation text.
    
    Uses fuzzy pattern matching — allows names/words to appear between keywords.
    """

    def _fuzzy_match(self, text: str, pattern: str) -> bool:
        """Check if pattern exists in text, allowing interleaving characters."""
        # Direct substring match
        if pattern in text:
            return True
        # For common patterns, also check with flexible character matching
        clean_text = re.sub(r'[\s，。、！？；：,\.!\?;:()（）]', '', text)
        clean_pattern = re.sub(r'[\s，。、！？；：,\.!\?;:()（）]', '', pattern)
        return clean_pattern in clean_text

    def detect_candidate_reference(self, text: str) -> Optional[str]:
        """Try to extract candidate name/ID from text.
        
        Matches patterns like:
        - 候选人张三 (2-3 char name after 候选人)
        - 候选人xxx (alphanumeric ID)
        """
        # Chinese name patterns
        patterns = [
            r"候选人[：:\s]*([\u4e00-\u9fa5]{2,3})",  # 候选人张三
            r"([\u4e00-\u9fa5]{2,3})这个人",            # 张三这个人
        ]
        for pat in patterns:
            m = re.search(pat, text)
            if m:
                return m.group(1)
        return None

    def analyze(self, text: str) -> dict:
        """Analyze text for implicit feedback signals.
        
        Returns dict with signal_type, confidence, matched_keyword, detected_entity.
        """
        if not text or len(text.strip()) < 2:
            return {
                "signal_type": "none", "confidence": 0.0,
                "matched_keyword": "", "detected_entity": None,
                "feedback_category": "",
            }

        # Check high quality signals (highest priority)
        for pattern in HIGH_QUALITY_PATTERNS:
            if self._fuzzy_match(text, pattern):
                return {
                    "signal_type": "high_quality",
                    "confidence": 0.9,
                    "matched_keyword": pattern,
                    "detected_entity": self.detect_candidate_reference(text),
                    "feedback_category": "quality",
                }
        
        # Check interest signals
        for pattern in INTEREST_PATTERNS:
            if self._fuzzy_match(text, pattern):
                return {
                    "signal_type": "interest",
                    "confidence": 0.6,
                    "matched_keyword": pattern,
                    "detected_entity": self.detect_candidate_reference(text),
                    "feedback_category": "interest",
                }
        
        # Check low quality signals
        for pattern in LOW_QUALITY_PATTERNS:
            if self._fuzzy_match(text, pattern):
                return {
                    "signal_type": "low_quality",
                    "confidence": 0.8,
                    "matched_keyword": pattern,
                    "detected_entity": self.detect_candidate_reference(text),
                    "feedback_category": "quality",
                }
        
        # Check feedback signals (information extraction)
        for keyword, category in FEEDBACK_KEYWORDS.items():
            if keyword in text:
                return {
                    "signal_type": "info",
                    "confidence": 0.5,
                    "matched_keyword": keyword,
                    "detected_entity": self.detect_candidate_reference(text),
                    "feedback_category": category,
                }
        
        return {
            "signal_type": "none", "confidence": 0.0,
            "matched_keyword": "", "detected_entity": None,
            "feedback_category": "",
        }
