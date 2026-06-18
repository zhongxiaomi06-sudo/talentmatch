"""Feishu API client - handles auth, messaging, file download, cards"""
from __future__ import annotations
import json
import os
import time
import hashlib
import requests
from typing import Optional, List
from loguru import logger


# Card builders — 从 feishu_client.py 拆出
from bot.card_builders import build_resume_card, build_match_card, build_progress_card
from bot.card_builders import build_agent_result_card, build_interview_card, build_outreach_card
from bot.card_builders import build_bias_audit_card, build_job_card, build_candidate_card
from bot.card_builders import build_dashboard_card, build_error_card

class FeishuClient:
    """Unified Feishu API client"""

    BASE_URL = "https://open.feishu.cn/open-apis"

    def __init__(self, app_id: Optional[str] = None, app_secret: Optional[str] = None):
        self.app_id = app_id or os.environ.get("FEISHU_APP_ID", "")
        self.app_secret = app_secret or os.environ.get("FEISHU_APP_SECRET", "")
        self._token_cache = {"token": None, "expires_at": 0}
        self.upload_dir = os.environ.get("UPLOAD_DIR", "/opt/recruit-bot/data/uploads")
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

