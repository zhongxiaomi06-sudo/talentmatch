"""Feedback API — 用户反馈（显式标注匹配准确/不准确 + 理由）"""
from __future__ import annotations
from fastapi import APIRouter, Request, Query, HTTPException
import json
from storage import get_storage
from loguru import logger

router = APIRouter(tags=["feedback"])

FEEDBACK_TAGS = {
    "match": [
        "技能不匹配",
        "经验不足",
        "薪资不匹配",
        "行业不对口",
        "职级不匹配",
        "稳定性差",
        "学历要求不符",
        "地点不合适",
    ],
    "candidate": [
        "联系不上",
        "已离职但无意向",
        "已入职其他公司",
        "薪资期望过高",
        "资质造假怀疑",
        "沟通能力差",
    ],
}


@router.get("/feedback/tags")
async def get_feedback_tags(category: str = "match"):
    """获取反馈标签选项"""
    return {"tags": FEEDBACK_TAGS.get(category, FEEDBACK_TAGS["match"])}


@router.post("/feedback")
async def create_feedback(request: Request):
    """提交反馈: entity_type/entity_id 对应候选人/职位/匹配记录"""
    data = await request.json()
    storage = get_storage()
    reason_tags = data.get("reason_tags", [])
    fid = storage.save_feedback(
        entity_type=data.get("entity_type", ""),
        entity_id=data.get("entity_id", ""),
        feedback_type=data.get("feedback_type", "dislike"),
        feedback_text=data.get("feedback_text", ""),
        user_id=data.get("user_id", ""),
        reason_tags=reason_tags,
    )
    
    logger.info(f"Feedback saved: {data.get('entity_type')}/{data.get('entity_id')} type={data.get('feedback_type')} tags={reason_tags}")
    return {"id": fid, "status": "ok"}


@router.get("/feedback")
async def list_feedback(
    entity_type: str = "",
    entity_id: str = "",
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
):
    """获取反馈列表"""
    storage = get_storage()
    conn = storage._get_conn()
    
    conditions = []
    params = []
    if entity_type:
        conditions.append("entity_type=?")
        params.append(entity_type)
    if entity_id:
        conditions.append("entity_id=?")
        params.append(entity_id)
    
    where = " AND ".join(conditions) if conditions else "1=1"
    
    rows = conn.execute(
        f"SELECT * FROM feedback WHERE {where} ORDER BY created_at DESC LIMIT ? OFFSET ?",
        params + [limit, offset],
    ).fetchall()
    total = conn.execute(f"SELECT COUNT(*) FROM feedback WHERE {where}", params).fetchone()[0]
    conn.close()
    
    return {
        "total": total,
        "items": [dict(r) for r in rows],
    }


@router.get("/feedback/stats")
async def feedback_stats():
    """反馈统计"""
    storage = get_storage()
    conn = storage._get_conn()
    
    total = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
    likes = conn.execute("SELECT COUNT(*) FROM feedback WHERE feedback_type='like'").fetchone()[0]
    dislikes = conn.execute("SELECT COUNT(*) FROM feedback WHERE feedback_type='dislike'").fetchone()[0]
    
    # 按实体类型分组
    by_type = conn.execute(
        "SELECT entity_type, feedback_type, COUNT(*) as cnt FROM feedback GROUP BY entity_type, feedback_type"
    ).fetchall()
    
    # 标签统计
    tags_raw = conn.execute("SELECT reason_tags FROM feedback WHERE reason_tags IS NOT NULL AND reason_tags != '[]'").fetchall()
    tag_counter = {}
    for row in tags_raw:
        try:
            tags = json.loads(row["reason_tags"])
            for t in tags:
                tag_counter[t] = tag_counter.get(t, 0) + 1
        except (json.JSONDecodeError, TypeError):
            pass
    
    conn.close()
    
    return {
        "total": total,
        "likes": likes,
        "dislikes": dislikes,
        "accuracy_pct": round(likes / (likes + dislikes) * 100, 1) if (likes + dislikes) > 0 else 0,
        "by_type": [dict(r) for r in by_type],
        "top_tags": sorted(tag_counter.items(), key=lambda x: -x[1])[:10],
    }
