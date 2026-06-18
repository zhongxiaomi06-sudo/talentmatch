"""飞书绑定登录 API — 验证码登录 + 飞书ID绑定"""
from __future__ import annotations
import os, json, random, hashlib, secrets, time
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from loguru import logger

router = APIRouter(tags=["auth_feishu"])

JWT_SECRET = os.environ.get("JWT_SECRET", secrets.token_hex(32))

# 验证码存储: {code: {"open_id": str, "created_at": float, "used": bool}}
_verify_codes: dict = {}

USERS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "users")
USERS_FILE = os.path.join(USERS_DIR, "users.json")


def _load_users() -> dict:
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE) as f:
            return json.load(f)
    return {}


def _save_users(users: dict):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def _create_token(user_id: str) -> str:
    payload = {"user_id": user_id, "exp": (datetime.utcnow().isoformat())}
    token = hashlib.sha256((json.dumps(payload, sort_keys=True) + JWT_SECRET).encode()).hexdigest()
    return f"{user_id}:{token}"


# ── 提供给 Bot 调用的函数 ──

def generate_verify_code(open_id: str) -> str:
    """生成4位验证码并存储"""
    code = f"{random.randint(1000, 9999)}"
    _verify_codes[code] = {
        "open_id": open_id,
        "created_at": time.time(),
        "used": False,
    }
    # 清理过期验证码（5分钟）
    now = time.time()
    expired = [k for k, v in _verify_codes.items() if now - v["created_at"] > 300]
    for k in expired:
        _verify_codes.pop(k, None)
    return code


def get_open_id_by_code(code: str) -> str:
    """通过验证码获取飞书 open_id"""
    record = _verify_codes.get(code)
    if not record:
        return ""
    if record["used"]:
        return ""
    if time.time() - record["created_at"] > 300:
        _verify_codes.pop(code, None)
        return ""
    return record["open_id"]


# ── API 端点 ──

class VerifyCodeRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=10)


@router.post("/auth/feishu/verify-code")
async def verify_code(req: VerifyCodeRequest):
    """验证码登录：输入飞书 Bot 发送的验证码，自动登录+绑定"""
    code = req.code.strip()
    open_id = get_open_id_by_code(code)
    if not open_id:
        raise HTTPException(401, "验证码无效或已过期，请重新在飞书 Bot 发送「登录」获取")

    # 标记已使用
    _verify_codes[code]["used"] = True

    # 查找是否已有绑定此 open_id 的用户
    users = _load_users()
    for username, user_data in users.items():
        if user_data.get("feishu_open_id") == open_id:
            token = _create_token(user_data["user_id"])
            logger.info(f"飞书用户 {open_id} 绑定登录: {username}")
            return {
                "token": token,
                "user_id": user_data["user_id"],
                "username": username,
                "display_name": user_data.get("display_name", username),
                "role": user_data.get("role", "猎头顾问"),
                "feishu_bound": True,
            }

    # 未绑定 — 返回 open_id 让前端走注册流程
    logger.info(f"飞书用户 {open_id} 验证通过，未绑定系统账号")
    return {
        "status": "new_user",
        "open_id": open_id,
        "message": "验证通过，请设置用户名和密码完成注册",
    }


class BindFeishuRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)
    open_id: str = Field(..., min_length=1)
    display_name: str = Field(default="", max_length=50)
    role: str = Field(default="猎头顾问", max_length=30)


@router.post("/auth/feishu/bind")
async def bind_feishu(req: BindFeishuRequest):
    """飞书用户绑定：用验证码确认身份后，创建/绑定系统账号"""
    users = _load_users()

    # 检查 open_id 是否已被绑定
    for u_name, u_data in users.items():
        if u_data.get("feishu_open_id") == req.open_id:
            raise HTTPException(409, "该飞书账号已被其他用户绑定")

    # 检查用户名是否已存在
    if req.username in users:
        raise HTTPException(409, "用户名已存在")

    user_id = str(hashlib.md5(req.username.encode()).hexdigest())[:8]
    password_hash = hashlib.sha256((req.password + JWT_SECRET).encode()).hexdigest()

    users[req.username] = {
        "user_id": user_id,
        "username": req.username,
        "password": password_hash,
        "display_name": req.display_name or req.username,
        "role": req.role,
        "feishu_open_id": req.open_id,
        "created_at": datetime.utcnow().isoformat(),
    }
    _save_users(users)

    token = _create_token(user_id)
    logger.info(f"飞书绑定成功: {req.username} <-> {req.open_id}")
    return {
        "token": token,
        "user_id": user_id,
        "username": req.username,
        "display_name": req.display_name or req.username,
        "role": req.role,
        "feishu_bound": True,
    }


@router.get("/auth/feishu/status")
async def feishu_status(username: str = ""):
    """查询飞书绑定状态"""
    if not username:
        return {"bound": False}
    users = _load_users()
    user = users.get(username)
    if user and user.get("feishu_open_id"):
        return {"bound": True, "feishu_open_id": user["feishu_open_id"]}
    return {"bound": False}
