"""批量填充现有候选人的 industry_tags"""
from __future__ import annotations
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DB_PATH", "/opt/recruit-bot-v5/data/sqlite/recruit.db")

from storage.sqlite_backend import SqliteBackend
from matching.industry_classifier import enrich_with_llm

storage = SqliteBackend()

# 获取所有真实候选人（非 rds_sync）
conn = storage._get_conn()
rows = conn.execute(
    "SELECT * FROM candidates WHERE source NOT IN ('rds_sync', 'legacy_test')"
).fetchall()
conn.close()

updated = 0
for row in rows:
    cand = storage._row_to_dict(row)
    cid = cand["id"]
    
    skills_raw = cand.get("skills", "[]")
    if isinstance(skills_raw, str):
        try:
            skills = json.loads(skills_raw) if skills_raw.startswith("[") else []
        except (json.JSONDecodeError, TypeError):
            skills = []
    else:
        skills = skills_raw or []
    
    current_tags_raw = cand.get("industry_tags", "[]")
    if isinstance(current_tags_raw, str):
        try:
            current_tags = json.loads(current_tags_raw) if current_tags_raw.startswith("[") else []
        except (json.JSONDecodeError, TypeError):
            current_tags = []
    else:
        current_tags = current_tags_raw or []
    
    new_tags = enrich_with_llm(
        current_company=cand.get("current_company", ""),
        current_role=cand.get("current_role", ""),
        skills=skills,
        summary=cand.get("summary", ""),
        current_tags=current_tags,
    )
    
    if new_tags != current_tags and new_tags != ["未分类"]:
        storage.update_candidate(cid, {"industry_tags": json.dumps(new_tags, ensure_ascii=False)})
        print(f"  {cand['name']:16s} → {new_tags}")
        updated += 1
    elif new_tags == ["未分类"] and current_tags == ["未分类"]:
        pass  # 已标记但无信息
    elif current_tags:
        print(f"  {cand['name']:16s} ✅ 已有: {current_tags}")

print(f"\n更新了 {updated} 条候选人的行业标签")
