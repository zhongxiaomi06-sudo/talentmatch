"""垂类分析 API — industry, skill, source, salary 分布统计"""
from __future__ import annotations
from fastapi import APIRouter
from storage import get_storage

router = APIRouter(prefix="/analytics", tags=["analytics"])

EXCLUDE_SOURCES = ("rds_sync", "legacy_test", "generated", "training")


@router.get("/industry")
async def industry_distribution():
    """行业分布 — 基于 industry_tags 字段"""
    storage = get_storage()
    conn = storage._get_conn()
    rows = conn.execute("""
        SELECT industry_tags, COUNT(*) as cnt FROM candidates
        WHERE industry_tags IS NOT NULL AND industry_tags != ''
          AND industry_tags != '[]'
          AND source NOT IN ('rds_sync')
        GROUP BY industry_tags ORDER BY cnt DESC LIMIT 20
    """).fetchall()
    conn.close()
    result = []
    for r in rows:
        try:
            import json
            tags = json.loads(r[0]) if isinstance(r[0], str) else r[0]
            for tag in tags if isinstance(tags, list) else [tags]:
                result.append({"industry": tag, "count": r[1]})
        except (json.JSONDecodeError, TypeError):
            result.append({"industry": str(r[0]), "count": r[1]})
    # 聚合同行业
    aggregated = {}
    for item in result:
        key = item["industry"]
        aggregated[key] = aggregated.get(key, 0) + item["count"]
    return [{"industry": k, "count": v} for k, v in sorted(aggregated.items(), key=lambda x: -x[1])]


@router.get("/skill")
async def skill_distribution(limit: int = 30):
    """技能分布 — 解析 skills JSON 数组统计"""
    storage = get_storage()
    conn = storage._get_conn()
    rows = conn.execute("""
        SELECT skills FROM candidates
        WHERE skills IS NOT NULL AND skills != ''
          AND skills != '[]'
          AND source NOT IN ('rds_sync')
    """).fetchall()
    conn.close()
    
    import json
    from collections import Counter
    counter = Counter()
    for (skills_raw,) in rows:
        try:
            skills = json.loads(skills_raw) if isinstance(skills_raw, str) else skills_raw
            if isinstance(skills, list):
                counter.update(skills)
        except (json.JSONDecodeError, TypeError):
            pass
    return [{"skill": k, "count": v} for k, v in counter.most_common(limit)]


@router.get("/source")
async def source_distribution():
    """渠道来源分布"""
    storage = get_storage()
    conn = storage._get_conn()
    rows = conn.execute("""
        SELECT CASE 
          WHEN source IS NULL OR source = '' THEN 'web'
          ELSE source
        END as src, COUNT(*) as cnt
        FROM candidates
        WHERE source NOT IN ('rds_sync', 'legacy_test', 'generated', 'training')
        GROUP BY src ORDER BY cnt DESC
    """).fetchall()
    conn.close()
    return [{"source": r[0], "count": r[1]} for r in rows]


@router.get("/salary")
async def salary_distribution():
    """薪资分布 — 解析 salary_expected 区间"""
    storage = get_storage()
    conn = storage._get_conn()
    rows = conn.execute("""
        SELECT salary_expected FROM candidates
        WHERE salary_expected IS NOT NULL AND salary_expected != ''
          AND source NOT IN ('rds_sync')
    """).fetchall()
    conn.close()
    
    ranges = {"0-10K": 0, "10-20K": 0, "20-35K": 0, "35-50K": 0, "50K+": 0}
    import re
    for (sal,) in rows:
        nums = re.findall(r'\d+', str(sal))
        if nums:
            avg = sum(int(n) for n in nums) / len(nums)
            if avg <= 10: ranges["0-10K"] += 1
            elif avg <= 20: ranges["10-20K"] += 1
            elif avg <= 35: ranges["20-35K"] += 1
            elif avg <= 50: ranges["35-50K"] += 1
            else: ranges["50K+"] += 1
    return [{"range": k, "count": v} for k, v in ranges.items()]


@router.get("/education")
async def education_distribution():
    """学历分布"""
    storage = get_storage()
    conn = storage._get_conn()
    rows = conn.execute("""
        SELECT education FROM candidates
        WHERE education IS NOT NULL AND education != ''
          AND education != '[]'
          AND source NOT IN ('rds_sync')
    """).fetchall()
    conn.close()
    
    levels = {"博士": 0, "硕士": 0, "本科": 0, "大专": 0, "其他": 0}
    import json
    for (edu_raw,) in rows:
        try:
            edu_list = json.loads(edu_raw) if isinstance(edu_raw, str) else edu_raw
            if isinstance(edu_list, list):
                edu_text = " ".join(str(e) for e in edu_list)
            else:
                edu_text = str(edu_list)
        except (json.JSONDecodeError, TypeError):
            edu_text = str(edu_raw)
        
        if "博士" in edu_text: levels["博士"] += 1
        elif "硕士" in edu_text: levels["硕士"] += 1
        elif "本科" in edu_text: levels["本科"] += 1
        elif "大专" in edu_text: levels["大专"] += 1
        else: levels["其他"] += 1
    return [{"level": k, "count": v} for k, v in levels.items()]
