"""简历采集助手 - 数据接收API"""
import os
from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import Any, Dict, Optional
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/collect", tags=["collect"])

class CollectData(BaseModel):
    platform: str
    url: str
    data: Any
    timestamp: Optional[str] = None

@router.post("/resume")
async def collect_resume(item: CollectData, request: Request):
    """接收浏览器插件采集的简历数据"""
    try:
        # 提取候选人信息
        raw = item.data if isinstance(item.data, dict) else {}
        
        # 根据不同平台提取结构化数据
        candidate = extract_candidate(item.platform, raw)
        
        if candidate:
            # 写入文件存储（后续可改成数据库）
            filename = f"data/collected_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{candidate.get('id','unknown')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    'platform': item.platform,
                    'url': item.url,
                    'extracted': candidate,
                    'raw': raw,
                    'timestamp': item.timestamp or datetime.now().isoformat()
                }, f, ensure_ascii=False, indent=2)
            
            logger.info(f"已采集: {candidate.get('name', '未知')} - {item.platform}")
            return {"status": "ok", "candidate": candidate.get('name')}
        
        return {"status": "skipped", "reason": "无法提取候选人信息"}
    
    except Exception as e:
        logger.error(f"采集失败: {e}")
        return {"status": "error", "message": str(e)}

def extract_candidate(platform: str, data: dict) -> Optional[dict]:
    """从不同平台的数据中提取结构化候选人信息"""
    candidate = {}
    
    if platform == 'BOSS直聘':
        # Boss直聘 API返回结构示例
        geek_card = data.get('data', {}).get('geekCard', {}) or data.get('geekCard', {})
        if geek_card:
            candidate['id'] = geek_card.get('geekId') or geek_card.get('id')
            candidate['name'] = geek_card.get('name')
            candidate['title'] = geek_card.get('jobName') or geek_card.get('title')
            candidate['salary'] = geek_card.get('salary') or geek_card.get('expectSalary')
            # 联系方式可能在另一个API里
            contact = data.get('data', {}).get('contactInfo', {})
            if contact:
                candidate['phone'] = contact.get('phone')
                candidate['email'] = contact.get('email')
            # 工作经历
            exp = geek_card.get('workExperiences', []) or data.get('workExperiences', [])
            if exp:
                candidate['workExperiences'] = [{
                    'company': e.get('companyName'),
                    'title': e.get('title'),
                    'start': e.get('startTime'),
                    'end': e.get('endTime'),
                    'description': e.get('description')
                } for e in (exp if isinstance(exp, list) else [exp])]
            # 教育经历
            edu = geek_card.get('educations', []) or data.get('educations', [])
            if edu:
                candidate['educations'] = [{
                    'school': e.get('schoolName'),
                    'major': e.get('major'),
                    'degree': e.get('degree'),
                    'start': e.get('startTime'),
                    'end': e.get('endTime')
                } for e in (edu if isinstance(edu, list) else [edu])]
            # 技能
            skills = geek_card.get('skills', []) or data.get('skills', [])
            if skills:
                candidate['skills'] = [s.get('name') for s in (skills if isinstance(skills, list) else [skills])]
    
    elif platform == '脉脉':
        profile = data.get('data', {}).get('profile', {}) or data.get('profile', {})
        if profile:
            candidate['id'] = profile.get('userId')
            candidate['name'] = profile.get('name')
            candidate['title'] = profile.get('title')
            candidate['company'] = profile.get('company')
    
    elif platform == '猎聘':
        resume = data.get('data', {})
        candidate['id'] = resume.get('resIdEncode') or resume.get('usercIdEncode')
        candidate['name'] = resume.get('name')
        candidate['title'] = resume.get('title')
        candidate['phone'] = resume.get('phone')
        candidate['email'] = resume.get('email')
    
    return candidate if candidate.get('name') or candidate.get('id') else None


# ====== 行为追踪API ======

@router.post("/tracking")
async def track_event(request: Request):
    """接收猎头在子系统中的操作事件（点击、页面浏览、API调用等）"""
    try:
        data = await request.json()
        
        # 追加写入追踪日志
        log_file = "data/tracking.log"
        os.makedirs("data", exist_ok=True)
        with open(log_file, "a", encoding='utf-8') as f:
            f.write(json.dumps(data, ensure_ascii=False) + "\n")
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"追踪失败: {e}")
        return {"status": "error", "message": str(e)}

@router.post("/tracking/session")
async def track_session(request: Request):
    """接收猎头完整的访问会话（页面关闭时上报）"""
    try:
        data = await request.json()
        session_id = data.get('sessionId', 'unknown')
        
        # 保存完整会话
        filename = f"data/sessions/session_{session_id}.json"
        os.makedirs("data/sessions", exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 汇总统计
        click_count = sum(1 for e in data.get('events', []) if e.get('type') == 'click')
        api_count = sum(1 for e in data.get('events', []) if e.get('type') == 'api_call')
        duration_sec = data.get('sessionDuration', 0) // 1000
        
        logger.info(
            f"📊 会话结束: {session_id} | "
            f"时长: {duration_sec}秒 | "
            f"点击: {click_count}次 | "
            f"API: {api_count}次"
        )
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"会话保存失败: {e}")
        return {"status": "error", "message": str(e)}

@router.get("/tracking/stats")
async def tracking_stats():
    """查询追踪统计概览"""
    try:
        session_dir = "data/sessions"
        if not os.path.exists(session_dir):
            return {"sessions": 0, "events": 0}
        
        sessions = os.listdir(session_dir)
        total_events = 0
        total_duration = 0
        
        for s in sessions[-50:]:  # 只看最近50个
            try:
                with open(os.path.join(session_dir, s), 'r') as f:
                    data = json.load(f)
                total_events += len(data.get('events', []))
                total_duration += data.get('sessionDuration', 0)
            except (json.JSONDecodeError, IOError, KeyError):
                pass
        
        return {
            "sessions": len(sessions),
            "events": total_events,
            "total_hours": round(total_duration / 3600000, 1)
        }
    except Exception as e:
        return {"error": str(e)}
