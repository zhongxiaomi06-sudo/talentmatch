"""BatchNotifier — sends batch processing completion summaries to Feishu"""
from __future__ import annotations
from typing import Optional
from loguru import logger


class BatchNotifier:
    """Sends batch processing results to Feishu as a summary card."""

    def __init__(self, storage=None, feishu=None):
        self.storage = storage
        self.feishu = feishu

    def notify_batch_complete(self, chat_id: str, results: list, duration_seconds: float = 0) -> bool:
        """Send a batch processing completion summary to a Feishu chat."""
        if not self.feishu:
            return False

        total = len(results)
        successes = sum(1 for r in results if r.get("status") == "ok")
        failures = total - successes

        # Build summary card
        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content":
                f"📦 **批量处理完成**\n"
                f"共 {total} 份简历 | ✅ {successes} 成功 | ❌ {failures} 失败 | ⏱ {duration_seconds:.0f}s"}},
            {"tag": "hr"},
        ]

        # Add per-file results
        for i, r in enumerate(results[:10]):
            fname = r.get("filename", r.get("name", f"文件{i+1}"))
            status = "✅" if r.get("status") == "ok" else "❌"
            detail = r.get("name", r.get("error", ""))
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content":
                f"{status} **{fname}**: {detail[:60]}"}})

        if total > 10:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content":
                f"_...还有 {total - 10} 份结果未显示_"}})

        # Add action buttons
        elements.append({"tag": "hr"})
        elements.append({
            "tag": "action",
            "actions": [
                {"tag": "button", "text": {"tag": "plain_text", "content": "📊 查看全部"},
                 "type": "default", "value": {"action": "dashboard"}},
                {"tag": "button", "text": {"tag": "plain_text", "content": "🗑 忽略"},
                 "type": "danger", "value": {"action": "dismiss"}},
            ]
        })

        card = {
            "config": {"wide_screen_mode": True},
            "header": {"title": {"tag": "plain_text", "content": "📦 批量处理完成"},
                       "template": "green" if failures == 0 else "yellow"},
            "elements": elements,
        }

        return self.feishu.send_card(chat_id, card)

    def notify_single_complete(self, chat_id: str, result: dict) -> bool:
        """Send a single file processing completion notification."""
        if not self.feishu:
            return False

        name = result.get("name", "未知")
        status = result.get("status", "error")

        if status == "ok":
            emoji = "✅"
            template = "green"
            msg = f"简历解析完成: **{name}**"
        else:
            emoji = "❌"
            template = "red"
            msg = f"解析失败: {result.get('error', '未知错误')[:100]}"

        elements = [
            {"tag": "div", "text": {"tag": "lark_md", "content": msg}},
        ]

        if status == "ok" and result.get("candidate_id"):
            elements.append({
                "tag": "action",
                "actions": [
                    {"tag": "button", "text": {"tag": "plain_text", "content": "👍 准确"},
                     "type": "primary", "value": {"action": "like", "candidate_id": result["candidate_id"]}},
                    {"tag": "button", "text": {"tag": "plain_text", "content": "👎 有偏差"},
                     "type": "danger", "value": {"action": "dislike", "candidate_id": result["candidate_id"]}},
                    {"tag": "button", "text": {"tag": "plain_text", "content": "📋 原文"},
                     "type": "default", "value": {"action": "raw", "candidate_id": result["candidate_id"]}},
                ]
            })

        card = {
            "config": {"wide_screen_mode": True},
            "header": {"title": {"tag": "plain_text", "content": f"{emoji} 简历解析"},
                       "template": template},
            "elements": elements,
        }

        return self.feishu.send_card(chat_id, card)
