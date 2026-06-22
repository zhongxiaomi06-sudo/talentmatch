"""Feishu API client - handles auth, messaging, file download, cards"""
from __future__ import annotations
import json
import os
import time
import hashlib
import requests
from typing import Optional, List
from loguru import logger


class FeishuClient:
    """Unified Feishu API client"""

    BASE_URL = "https://open.feishu.cn/open-apis"

    def __init__(self, app_id: Optional[str] = None, app_secret: Optional[str] = None):
        self.app_id = app_id or os.environ.get("FEISHU_APP_ID", "")
        self.app_secret = app_secret or os.environ.get("FEISHU_APP_SECRET", "")
        self._token_cache = {"token": None, "expires_at": 0}
        self.upload_dir = os.environ.get("UPLOAD_DIR", "/opt/recruit-bot-v5/data/uploads")
        os.makedirs(self.upload_dir, exist_ok=True)

    # ── Auth ──────────────────────────────────────

    def get_tenant_token(self) -> str:
        now = time.time()
        if self._token_cache["token"] and now < self._token_cache["expires_at"] - 60:
            return self._token_cache["token"]

        url = f"{self.BASE_URL}/auth/v3/tenant_access_token/internal"
        resp = requests.post(url, json={
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }, timeout=10)
        data = resp.json()
        if data.get("code") != 0:
            logger.error(f"Token error: {data}")
            return ""

        self._token_cache["token"] = data["tenant_access_token"]
        self._token_cache["expires_at"] = now + data.get("expire", 7200)
        return self._token_cache["token"]

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.get_tenant_token()}", "Content-Type": "application/json"}

    # ── Messaging ──────────────────────────────────────

    def reply_message(self, message_id: str, text: str):
        url = f"{self.BASE_URL}/im/v1/messages/{message_id}/reply"
        body = {"content": json.dumps({"text": text}), "msg_type": "text"}
        try:
            resp = requests.post(url, headers=self._headers(), json=body, timeout=10)
            if resp.json().get("code") != 0:
                logger.warning(f"Reply failed: {resp.json()}")
        except Exception as e:
            logger.error(f"reply_message error: {e}")

    def send_message(self, chat_id: str, msg_type: str, content: dict):
        """Send message to a chat"""
        url = f"{self.BASE_URL}/im/v1/messages?receive_id_type=chat_id"
        body = {
            "receive_id": chat_id,
            "msg_type": msg_type,
            "content": json.dumps(content)
        }
        try:
            resp = requests.post(url, headers=self._headers(), json=body, timeout=10)
            if resp.json().get("code") != 0:
                logger.warning(f"Send message failed: {resp.json()}")
        except Exception as e:
            logger.error(f"send_message error: {e}")

    def send_card(self, chat_id: str, card: dict):
        """Send interactive card message"""
        self.send_message(chat_id, "interactive", card)

    def send_text(self, chat_id: str, text: str):
        """Send plain text message"""
        self.send_message(chat_id, "text", {"text": text})

    # ── File download ──────────────────────────────────────

    def download_file(self, message_id: str, file_key: str, filename: str = "") -> Optional[str]:
        """Download file from Feishu message"""
        token = self.get_tenant_token()
        if not token:
            return None

        url = f"{self.BASE_URL}/im/v1/messages/{message_id}/resources/{file_key}"
        headers = {"Authorization": f"Bearer {token}"}
        params = {"type": "file"}

        try:
            resp = requests.get(url, headers=headers, params=params, timeout=30, stream=True)
            if resp.status_code != 200:
                logger.error(f"Download failed: {resp.status_code}")
                return None

            # Determine filename
            if not filename:
                cd = resp.headers.get("Content-Disposition", "")
                if "filename=" in cd:
                    filename = cd.split("filename=")[-1].strip('"')
                else:
                    filename = f"file_{int(time.time())}"

            filepath = os.path.join(self.upload_dir, filename)
            with open(filepath, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Downloaded: {filepath} ({os.path.getsize(filepath)} bytes)")
            return filepath

        except Exception as e:
            logger.error(f"download_file error: {e}")
            return None

    def download_image(self, message_id: str, image_key: str) -> Optional[str]:
        """Download image from Feishu message"""
        token = self.get_tenant_token()
        if not token:
            return None

        url = f"{self.BASE_URL}/im/v1/messages/{message_id}/resources/{image_key}"
        headers = {"Authorization": f"Bearer {token}"}
        params = {"type": "image"}

        try:
            resp = requests.get(url, headers=headers, params=params, timeout=30)
            if resp.status_code != 200:
                return None

            filename = f"img_{image_key[:16]}_{int(time.time())}.png"
            filepath = os.path.join(self.upload_dir, filename)
            with open(filepath, "wb") as f:
                f.write(resp.content)
            return filepath
        except Exception as e:
            logger.error(f"download_image error: {e}")
            return None

    # ── Card builders ──────────────────────────────────────

    @staticmethod
    def build_resume_card(candidate: dict, match_info: Optional[dict] = None) -> dict:
        """Build a concise, readable resume card for Feishu."""
        name = candidate.get("name", candidate.get("candidate_name", "未知"))
        role = candidate.get("current_role", "")
        company = candidate.get("current_company", "")
        years = candidate.get("years_experience", 0) or 0
        location = candidate.get("location", "")
        phone = candidate.get("phone", "")
        email = candidate.get("email", "")
        ats = candidate.get("ats_score", 0) or 0

        # Skills
        skills = candidate.get("skills", [])
        if isinstance(skills, str):
            try:
                skills = json.loads(skills)
            except (json.JSONDecodeError, TypeError):
                skills = []
        skill_text = ", ".join(skills[:10])
        if len(skills) > 10:
            skill_text += f" +{len(skills) - 10}"

        # Education
        edu = candidate.get("education", [])
        if isinstance(edu, str):
            try:
                edu = json.loads(edu)
            except (json.JSONDecodeError, TypeError):
                edu = []
        edu_text = ""
        if edu:
            parts = []
            for e in edu[:2]:
                school = e.get("institution", "")
                degree = e.get("degree", "")
                if school and degree:
                    parts.append(f"{school} · {degree}")
                elif school:
                    parts.append(school)
            edu_text = " | ".join(parts)

        # Summary (truncated)
        summary = candidate.get("summary", "")
        if summary:
            summary = summary[:200] + "..." if len(summary) > 200 else summary

        # Build compact info line
        info_parts = []
        if role:
            info_parts.append(role)
        if company:
            info_parts.append(f"@{company}")
        if years:
            info_parts.append(f"{years}年")
        if location:
            info_parts.append(location)
        info_line = " | ".join(info_parts)

        contact_parts = []
        if phone:
            contact_parts.append(phone)
        if email:
            contact_parts.append(email)
        contact_line = " | ".join(contact_parts)

        elements = []

        # Header: name + role/company
        header_md = f"**{name}**"
        if info_line:
            header_md += f"<br>{info_line}"
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": header_md}})

        # ATS score bar
        if ats:
            filled = min(10, max(1, round(ats / 10)))
            bar = "█" * filled + "░" * (10 - filled)
            label = "高匹配" if ats >= 70 else "中等" if ats >= 50 else "待定"
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"ATS {ats}/100 {bar} {label}"}})

        # Contact
        if contact_line:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": contact_line}})

        # Education
        if edu_text:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"教育: {edu_text}"}})

        # Skills
        if skill_text:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"技能: {skill_text}"}})

        # Summary
        if summary:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"摘要: {summary}"}})

        # Match info
        if match_info:
            score = match_info.get("overall_score", 0) or 0
            rec = match_info.get("recommendation", "")
            matched = match_info.get("matched_skills", [])
            gaps = match_info.get("missing_skills", [])
            if isinstance(matched, str):
                try:
                    matched = json.loads(matched)
                except (json.JSONDecodeError, TypeError):
                    matched = []
            if isinstance(gaps, str):
                try:
                    gaps = json.loads(gaps)
                except (json.JSONDecodeError, TypeError):
                    gaps = []
            elements.append({"tag": "hr"})
            pct = score * 100 if score <= 1 else score
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"匹配度: {pct:.0f}% ({rec})"}})
            if matched:
                elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"匹配: {', '.join(matched[:5])}"}})
            if gaps:
                elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"缺口: {', '.join(gaps[:4])}"}})

        # Actions: one compact row
        cid = candidate.get("id", candidate.get("candidate_id", ""))
        actions = []
        if cid:
            actions = [
                {"tag": "button", "text": {"tag": "plain_text", "content": "准确"}, "type": "primary",
                 "value": {"action": "like", "candidate_id": cid}},
                {"tag": "button", "text": {"tag": "plain_text", "content": "有偏差"}, "type": "default",
                 "value": {"action": "dislike", "candidate_id": cid}},
                {"tag": "button", "text": {"tag": "plain_text", "content": "关注"}, "type": "default",
                 "value": {"action": "star", "candidate_id": cid}},
                {"tag": "button", "text": {"tag": "plain_text", "content": "匹配岗位"}, "type": "primary",
                 "value": {"action": "quick_match", "candidate_id": cid, "candidate_name": name}},
            ]

        if actions:
            elements.append({"tag": "hr"})
            elements.append({"tag": "action", "actions": actions})

        ats_val = int(ats) if ats else 50
        template = "wathet" if ats_val >= 70 else "yellow" if ats_val >= 40 else "carmine"
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": name or "简历解析"},
                "template": template,
            },
            "elements": elements,
        }

    @staticmethod
    def build_match_card(matches: list, job_title: str = "") -> dict:
        """Build a concise match-result card for Feishu."""
        elements = []

        if not matches:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": "未找到匹配候选人。"}})
            return {
                "config": {"wide_screen_mode": True},
                "header": {
                    "title": {"tag": "plain_text", "content": f"匹配结果 — {job_title or '岗位'}"},
                    "template": "blue",
                },
                "elements": elements,
            }

        top_scores = [m.get("overall_score", 0) or 0 for m in matches[:5]]
        avg_score = sum(top_scores) / len(top_scores)
        best_name = matches[0].get("candidate_name", "") if matches else ""

        filled = min(10, max(1, round(avg_score * 10))) if avg_score else 0
        bar = "█" * filled + "░" * (10 - filled)
        summary = f"找到 {len(matches)} 位候选人  平均 {avg_score*100:.0f}%"
        if best_name:
            summary += f"  最佳: {best_name}"
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"{bar}<br>{summary}"}})

        for i, m in enumerate(matches[:5]):
            name = m.get("candidate_name", "未知")
            score = m.get("overall_score", 0) or 0
            rec = m.get("recommendation", "")
            role = m.get("current_role", "")
            company = m.get("current_company", "")
            matched = m.get("matched_skills", [])
            if isinstance(matched, str):
                try:
                    matched = json.loads(matched)
                except (json.JSONDecodeError, TypeError):
                    matched = []
            gaps = m.get("missing_skills", [])
            if isinstance(gaps, str):
                try:
                    gaps = json.loads(gaps)
                except (json.JSONDecodeError, TypeError):
                    gaps = []
            years_exp = m.get("years_experience", 0) or 0

            pct = score * 100 if score <= 1 else score
            subtitle = " | ".join(p for p in [role, company, f"{years_exp}年"] if p)
            rec_label = {"强推": "强推", "推荐": "推荐", "可考虑": "可考虑", "不推荐": "不推荐"}.get(rec, rec)

            lines = [f"{i+1}. **{name}**  {pct:.0f}%  {rec_label}"]
            if subtitle:
                lines.append(subtitle)
            if matched:
                lines.append(f"匹配: {', '.join(matched[:4])}")
            if gaps:
                lines.append(f"缺口: {', '.join(gaps[:3])}")

            elements.append({"tag": "hr"})
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": "<br>".join(lines)}})

            cid = m.get("candidate_id", name)
            elements.append({
                "tag": "action",
                "actions": [
                    {"tag": "button", "text": {"tag": "plain_text", "content": "推荐"}, "type": "primary",
                     "value": {"action": "like", "candidate_id": cid}},
                    {"tag": "button", "text": {"tag": "plain_text", "content": "详情"}, "type": "default",
                     "value": {"action": "detail", "candidate_id": cid}},
                ]
            })

        if len(matches) > 5:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"_还有 {len(matches) - 5} 位候选人_"}})

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"匹配结果 — {job_title or '岗位'}"},
                "template": "indigo",
            },
            "elements": elements,
        }

    @staticmethod
    def build_progress_card(task_id: str, status: str, progress: float,
                                completed: int, total: int, message: str = "") -> dict:
        """Build progress card for batch processing"""
        bar_len = 20
        filled = int(progress * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        status_emoji = {"pending": "⏳", "extracting": "📖", "analyzing": "🧠", "done": "✅", "failed": "❌"}.get(status, "🔄")

        return {
            "config": {"wide_screen_mode": True},
            "header": {"title": {"tag": "plain_text", "content": f"{status_emoji} 批量解析进度"}},
            "elements": [
                {"tag": "div", "text": {"tag": "lark_md", "content": f"`{bar}` {progress*100:.0f}%"}},
                {"tag": "div", "text": {"tag": "lark_md", "content": f"已完成: {completed}/{total} | {message}"}},
            ]
        }

    # ── Advanced Cards (v6) ──────────────────────────────────────

    @staticmethod
    def build_agent_result_card(result: dict) -> dict:
        """Build card for agent pipeline result"""
        data = result.get("data", {})
        job_info = data.get("job")
        title = job_info.get("title", "未知岗位") if job_info else "未知岗位"
        company = job_info.get("company", "") if job_info else ""

        screened = data.get("screened_count", 0)
        shortlisted = data.get("shortlisted_count", 0)
        top = data.get("top_matches", [])
        total_candidates = data.get("total_candidates", 0)

        elements = []

        # Summary line
        summary_parts = []
        if screened:
            summary_parts.append(f"筛简历: {screened}份")
        if shortlisted:
            summary_parts.append(f"达标: {shortlisted}人")
        if total_candidates:
            summary_parts.append(f"候选库: {total_candidates}人")
        if summary_parts:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": " | ".join(summary_parts)}
            })

        # Top matches
        if top:
            elements.append({"tag": "hr"})
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**🏆 Top 匹配候选人**"}
            })
            for i, m in enumerate(top[:5]):
                name = m.get("candidate_name", "未知")
                score = m.get("overall_score", 0)
                rec = m.get("recommendation", "")
                matched = m.get("matched_skills", [])
                if isinstance(matched, str):
                    try:
                        matched = json.loads(matched)
                    except Exception:
                        matched = []
                rec_emoji = {"强推": "🔥", "推荐": "✅", "可考虑": "🤔", "不推荐": "❌"}.get(rec, "❓")

                elements.append({
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": (
                            f"**{i+1}. {name}** {rec_emoji} {score:.0f}分\n"
                            f"   匹配: {' '.join(matched[:4])}"
                        )
                    }
                })
        else:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": "⚠️ 未找到匹配候选人"}
            })

        # Pipeline metadata
        elements.append({"tag": "hr"})
        meta = []
        cost = data.get("total_cost", 0)
        latency = data.get("latency_seconds", 0)
        if cost:
            meta.append(f"费用: ${cost:.4f}")
        if latency:
            meta.append(f"耗时: {latency:.1f}s")
        elements.append({
            "tag": "note",
            "elements": [{"tag": "plain_text", "content": " | ".join(meta)}]
        })

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"🤖 Agent 管道结果 — {title}"},
                "template": "blue"
            },
            "elements": elements
        }

    @staticmethod
    def build_interview_card(plan: dict) -> dict:
        """Build card for interview plan"""
        candidate = plan.get("candidate_name", "候选人")
        job_title = plan.get("job_title", "岗位")
        questions = plan.get("questions", [])
        duration = plan.get("total_duration_minutes", 45)

        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content": f"**{candidate}** → {job_title} | {duration}分钟"}}
        ]

        if plan.get("focus_areas"):
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**考察方向**: {' '.join(plan['focus_areas'][:5])}"}
            })

        elements.append({"tag": "hr"})
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": "**面试问题**"}})

        if questions:
            for i, q in enumerate(questions[:8]):
                cat = q.get("category", "通用")
                diff = q.get("difficulty", "medium")
                difficulty_map = {"junior": "🟢", "medium": "🟡", "senior": "🟠", "expert": "🔴"}
                diff_icon = difficulty_map.get(diff, "⚪")
                elements.append({
                    "tag": "div",
                    "text": {"tag": "lark_md", "content": f"**Q{i+1}** {diff_icon}[{cat}] {q.get('question', '')}"}
                })
        else:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": "暂无面试题"}})

        if plan.get("overall_recommendation"):
            elements.append({"tag": "hr"})
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"💡 {plan['overall_recommendation']}"}
            })

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "🎤 面试计划"},
                "template": "indigo"
            },
            "elements": elements
        }

    @staticmethod
    def build_outreach_card(draft: dict) -> dict:
        """Build card for outreach draft"""
        candidate = draft.get("candidate_name", "候选人")
        subject = draft.get("subject", "")
        body = draft.get("body", "")
        tone = draft.get("tone", "professional")
        channel = draft.get("channel", "")
        timing = draft.get("timing_suggestion", "")

        tone_emoji = {"professional": "🤝", "亲切": "😊", "直接": "⚡"}
        tone_icon = tone_emoji.get(tone, "📨")

        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content": f"{tone_icon} **{candidate}** 外联草稿"}},
            {"tag": "div", "text": {"tag": "lark_md", "content": f"**{subject}**"}},
            {"tag": "hr"},
            {"tag": "div", "text": {"tag": "lark_md", "content": body[:500]}},
        ]

        if channel or timing:
            elements.append({"tag": "hr"})
            parts = []
            if channel:
                parts.append(f"渠道建议: {channel}")
            if timing:
                parts.append(f"时间建议: {timing}")
            elements.append({
                "tag": "note",
                "elements": [{"tag": "plain_text", "content": " | ".join(parts)}]
            })

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"📨 外联草稿 — {candidate}"},
                "template": "green"
            },
            "elements": elements
    }

    @staticmethod
    def build_bias_audit_card(audit: dict) -> dict:
        """Build card for bias audit result"""
        is_biased = audit.get("is_biased", False)
        signals = audit.get("flagged_signals", [])
        reasoning = audit.get("reasoning", "")
        mitigation = audit.get("mitigation_suggestion", "")

        color = "red" if is_biased else "green"
        status_text = "⚠️ 发现潜在偏见" if is_biased else "✅ 未发现偏见"

        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content": f"### {status_text}"}}
        ]

        if signals:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**标记信号**: {' '.join(signals[:5])}"}
            })

        if reasoning:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**分析**: {reasoning}"}
            })

        if mitigation:
            elements.append({"tag": "hr"})
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"💡 {mitigation}"}
            })

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "⚖️ 偏见审计报告"},
                "template": color
            },
            "elements": elements
        }

    @staticmethod
    def build_job_card(job: dict) -> dict:
        """Build card for job/position detail"""
        title = job.get("title", "未知岗位")
        company = job.get("company", "")
        skills = job.get("required_skills", [])
        if isinstance(skills, str):
            try:
                skills = json.loads(skills)
            except Exception:
                skills = []
        prefs = job.get("preferred_skills", [])
        if isinstance(prefs, str):
            try:
                prefs = json.loads(prefs)
            except Exception:
                prefs = []
        salary = job.get("salary_range", "")
        edu = job.get("education", "")
        exp = f"{job.get('min_years_experience', 0)}+年" if job.get('min_years_experience') else "不限"
        hidden = job.get("hidden_requirements", [])
        if isinstance(hidden, str):
            try:
                hidden = json.loads(hidden)
            except Exception:
                hidden = []
        selling = job.get("key_selling_points", [])
        if isinstance(selling, str):
            try:
                selling = json.loads(selling)
            except Exception:
                selling = []
        urgency = job.get("urgency", "")
        location = job.get("location", "")

        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content": f"**{title}** @ {company}"}},
        ]

        info_parts = []
        if location:
            info_parts.append(f"📍 {location}")
        if salary:
            info_parts.append(f"💰 {salary}")
        if exp:
            info_parts.append(f"📅 {exp}")
        if edu:
            info_parts.append(f"🎓 {edu}")
        if urgency:
            urgency_emoji = {"紧急": "🔴", "一般": "🟡", "不急": "🟢"}
            info_parts.append(f"{urgency_emoji.get(urgency, '⚪')} {urgency}")

        if info_parts:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": " | ".join(info_parts)}})

        if skills:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**必要技能**: {' '.join(skills[:8])}"}})
        if prefs:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**加分项**: {' '.join(prefs[:5])}"}})

        if selling:
            elements.append({"tag": "hr"})
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**🎯 卖点**: {' '.join(selling[:3])}"}})

        if hidden:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**潜规则**: {' '.join(hidden[:3])}"}})

        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"📋 岗位详情 — {title}"},
                "template": "blue"
            },
            "elements": elements
        }

    @staticmethod
    def build_candidate_card(candidate: dict) -> dict:
        """卡片 V2 — 带交互按钮的候选人详情卡
        
        按钮说明:
          📄 查看原文 — 查看候选人原始简历文本
          ⭐ 关注 — 标记为重点候选人 (追踪隐式反馈)
          📤 已推荐 — 标记为已推荐给客户
          🎯 快速匹配 — 匹配当前岗位
          👍 准确 / 👎 有偏差 — 反馈信号
        """
        import json as _json
        
        name = candidate.get("name", candidate.get("candidate_name", "未知"))
        role = candidate.get("current_role", "")
        company = candidate.get("current_company", "")
        years = candidate.get("years_experience", 0) or 0
        cid = candidate.get("id", "")
        
        skills = candidate.get("skills", [])
        if isinstance(skills, str):
            try: skills = _json.loads(skills)
            except (json.JSONDecodeError, TypeError): skills = []
        
        highlights = candidate.get("highlights", [])
        if isinstance(highlights, str):
            try: highlights = _json.loads(highlights)
            except (json.JSONDecodeError, TypeError): highlights = []
        
        stability = candidate.get("career_stability", "")
        ats = candidate.get("ats_score", 0) or 0
        stability_emoji = {"稳定": "🟢", "一般": "🟡", "频繁跳槽": "🔴"}.get(stability, "⚪")
        
        edu = candidate.get("education", [])
        if isinstance(edu, str):
            try: edu = _json.loads(edu)
            except (json.JSONDecodeError, TypeError): edu = []
        
        summary = candidate.get("summary", "")
        
        # ── ATS 评分详情条 ──
        ats_bar = ""
        if ats > 0:
            blocks = 10
            filled = max(1, round(ats / 100 * blocks))
            empty = blocks - filled
            ats_bar = f"{'█' * filled}{'░' * empty}"
        
        # ── 薪资信息 ──
        salary_current = candidate.get("salary_current", "")
        salary_expected = candidate.get("salary_expected", "")
        salary_info = ""
        if salary_current or salary_expected:
            parts = []
            if salary_current:
                parts.append(f"当前: {salary_current}")
            if salary_expected:
                parts.append(f"期望: {salary_expected}")
            salary_info = f"💰 {' | '.join(parts)}"
        
        # ── 构建卡片头部 ──
        header_text = f"{name}"
        if role:
            header_text += f" · {role[:20]}"
        
        # ── 主体内容 ──
        elements = []
        
        # 基本信息行
        info_parts = [f"**{name}**"]
        if role and company:
            info_parts.append(f"{role} @ {company}")
        elif role:
            info_parts.append(role)
        info_parts.append(f"{years}年")
        
        elements.append({
            "tag": "div",
            "text": {"tag": "lark_md", "content": " | ".join(info_parts)}
        })
        
        # ATS 评分条
        if ats > 0:
            ats_label = "🟢 高匹配" if ats >= 75 else "🟡 中等" if ats >= 50 else "🔴 待定"
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"ATS **{ats:.0f}/100** {ats_bar} {ats_label}"}
            })
        
        # 稳定性 + 其他标签
        tags = []
        if stability:
            tags.append(f"{stability_emoji} {stability}")
        level = candidate.get("role_level", "")
        if level:
            tags.append(f"📊 {level}")
        if tags:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": " | ".join(tags)}
            })
        
        # 技能标签（带高亮）
        if skills:
            skill_text = " ".join(skills[:12])
            if len(skills) > 12:
                skill_text += f" +{len(skills)-12}"
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"🔧 **技能**: {skill_text}"}
            })
        
        # 教育
        if edu:
            school_parts = []
            for e in edu[:2]:
                deg = e.get('degree', '')
                inst = e.get('institution', '')
                badge = ""
                if e.get('is_qs50'):
                    badge = "🌍QS50"
                elif e.get('is_985'):
                    badge = "🏫985"
                elif e.get('is_211'):
                    badge = "🏫211"
                school_parts.append(f"{deg}@{inst}{badge}" if badge else f"{deg}@{inst}")
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"🎓 **教育**: {' '.join(school_parts)}"}
            })
        
        # 亮点
        if highlights:
            hl_text = " · ".join(highlights[:3])
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"⭐ **亮点**: {hl_text}"}
            })
        
        # 薪资
        if salary_info:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": salary_info}
            })
        
        # 摘要
        if summary:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"_{summary}_"}
            })
        
        # ── 交互按钮行 1: 操作类 ──
        buttons_row1 = {
            "tag": "action",
            "actions": []
        }
        
        if cid:
            buttons_row1["actions"].append({
                "tag": "button",
                "text": {"tag": "plain_text", "content": "📄 原文"},
                "type": "default",
                "value": {"action": "view_raw", "candidate_id": cid}
            })
            buttons_row1["actions"].append({
                "tag": "button",
                "text": {"tag": "plain_text", "content": "⭐ 关注"},
                "type": "default",
                "value": {"action": "star", "candidate_id": cid}
            })
            buttons_row1["actions"].append({
                "tag": "button",
                "text": {"tag": "plain_text", "content": "📤 推荐"},
                "type": "default",
                "value": {"action": "mark_sent", "candidate_id": cid}
            })
            buttons_row1["actions"].append({
                "tag": "button",
                "text": {"tag": "plain_text", "content": "🎯 匹配"},
                "type": "primary",
                "value": {"action": "quick_match", "candidate_id": cid}
            })
        
        if buttons_row1["actions"]:
            elements.append(buttons_row1)
        
        # ── 交互按钮行 2: 反馈类 ──
        if cid:
            elements.append({
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "👍 准确"},
                        "type": "primary",
                        "value": {"action": "like", "candidate_id": cid}
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "👎 偏差"},
                        "type": "default",
                        "value": {"action": "dislike", "candidate_id": cid, "need_feedback": True}
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "💬 反馈"},
                        "type": "default",
                        "value": {"action": "feedback", "candidate_id": cid}
                    }
                ]
            })
        
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"👤 {header_text[:40]}"},
                "template": "indigo"
            },
            "elements": elements
        }
    def build_dashboard_card(stats: dict) -> dict:
        """仪表盘卡片 V4 — 带进度条和更清晰的分段"""
        def bar(value, max_v=50, total_blocks=8, filled="🟩", empty="⬜"):
            if max_v <= 0: return ""
            blocks = min(int(value / max_v * total_blocks), total_blocks)
            return filled * blocks + empty * (total_blocks - blocks)
        
        candidates = stats.get('candidates', 0)
        jobs = stats.get('active_jobs', 0)
        matches = stats.get('matches', 0)
        feedback = stats.get('feedback', 0)
        views = stats.get('views', 0)
        likes = stats.get('likes', 0)
        dislikes = stats.get('dislikes', 0)
        stars = stats.get('stars', 0)
        sends = stats.get('sends', 0)
        clicks = stats.get('clicks', 0)
        avg_dwell = stats.get('avg_dwell', 0)
        
        lines = ["**📊 系统概览**", ""]
        
        # 数据量
        lines.append(f"👤 **候选人**: {candidates} 人 {bar(candidates, 50)}")
        lines.append(f"💼 **活跃岗位**: {jobs} 个 {bar(jobs, 10)}")
        lines.append(f"🎯 **匹配**: {matches} 条")
        lines.append(f"💬 **反馈**: {feedback} 条")
        
        # 参与度
        total_fb = likes + dislikes
        accuracy = f"{likes/total_fb*100:.0f}%" if total_fb > 0 else "暂无"
        dwell_str = ""
        if avg_dwell:
            dm = int(avg_dwell // 60)
            ds = int(avg_dwell % 60)
            dwell_str = f"{dm}分{ds}秒" if dm else f"{ds}秒"
        
        lines.extend([
            "",
            "**📈 用户参与**",
            f"👀 浏览: {views} 次 | 🖱️ 点击: {clicks} 次",
            f"👍 准确率: {accuracy} ({likes}/{dislikes})",
            f"⭐ 关注: {stars} | 📤 推荐: {sends}",
        ])
        if dwell_str:
            lines.append(f"⏱ 平均阅读: {dwell_str}")
        lines.append("")
        
        # 操作提示
        if candidates == 0:
            lines.append("💡 **开始使用**: 发一份 PDF 简历试试！")
        elif jobs == 0:
            lines.append("💡 **创建匹配**: 发 /match 输入岗位需求")
        elif matches == 0:
            lines.append("💡 **触发匹配**: 上传简历后自动匹配岗位")
        
        elements = [{"tag": "div", "text": {"tag": "lark_md", "content": "\n".join(lines)}}]
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "📊 猎头系统仪表盘"},
                "template": "turquoise"
            },
            "elements": elements
        }
    @staticmethod
    def build_error_card(message: str, details: str = "") -> dict:
        """Build error card for failed operations"""
        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content": f"❌ {message}"}}
        ]
        if details:
            elements.append({
                "tag": "note",
                "elements": [{"tag": "plain_text", "content": details[:200]}]
            })
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "⚠️ 操作失败"},
                "template": "red"
            },
            "elements": elements
        }
