"""消息通知 API"""
from __future__ import annotations
from fastapi import APIRouter, Query, Request, HTTPException
from storage import get_storage

router = APIRouter(tags=["messages"])


@router.get("/messages")
async def list_messages(
    user_id: str = "",
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
):
    """获取消息列表"""
    return get_storage().get_messages(user_id, limit, offset)


@router.get("/messages/unread")
async def unread_count(user_id: str = ""):
    """未读消息数"""
    return {"count": get_storage().get_unread_count(user_id)}


@router.post("/messages")
async def create_message(request: Request):
    """发送新消息（可由系统自动触发）"""
    data = await request.json()
    mid = get_storage().save_message(
        user_id=data.get("user_id", ""),
        title=data.get("title", ""),
        message_type=data.get("message_type", "system"),
        content=data.get("content", ""),
        related_type=data.get("related_type", ""),
        related_id=data.get("related_id", ""),
    )
    return {"id": mid, "status": "ok"}


@router.put("/messages/{message_id}/read")
async def mark_read(message_id: str):
    """标记消息已读"""
    ok = get_storage().mark_message_read(message_id)
    if not ok:
        raise HTTPException(404, "Message not found")
    return {"status": "ok"}
