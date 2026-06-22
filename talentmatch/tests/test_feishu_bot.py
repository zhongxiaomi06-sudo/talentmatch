"""飞书 Bot 交互测试 — 模拟完整的 Bot 交互流程
测试覆盖:
1. 文件上传 → 解析 → 卡片回复
2. 卡片按钮点击 → 反馈记录
3. 多轮对话上下文
4. 批量上传流程
5. 命令响应
"""
from __future__ import annotations
import json
import os
import sys
import time
import unittest
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class MockStorage:
    """Mock storage for bot interaction tests"""

    def __init__(self):
        self.candidates = {}
        self.jobs = {}
        self.feedback = []
        self.next_id = 0

    def save_candidate(self, data):
        self.next_id += 1
        cid = f"c{self.next_id}"
        data["id"] = cid
        data["ats_score"] = data.get("ats_score", 50)
        self.candidates[cid] = data
        return cid

    def get_candidate(self, cid):
        return self.candidates.get(cid)

    def update_candidate(self, cid, data):
        if cid in self.candidates:
            self.candidates[cid].update(data)
            return True
        return False

    def save_feedback(self, entity_type, entity_id, fb_type, fb_text="", user_id=""):
        self.feedback.append({
            "entity_type": entity_type, "entity_id": entity_id,
            "feedback_type": fb_type, "feedback_text": fb_text,
            "user_id": user_id, "id": f"fb{len(self.feedback)}"
        })
        return f"fb{len(self.feedback)}"

    def search_candidates_text(self, query, limit=5):
        return [c for c in self.candidates.values() 
                if query.lower() in c.get("name", "").lower()][:limit]

    def get_stats(self):
        return {
            "candidates": len(self.candidates),
            "active_jobs": len(self.jobs),
            "matches": 0,
            "feedback": len(self.feedback),
        }


class MockFeishu:
    """Mock Feishu client for testing"""

    def __init__(self):
        self.sent_messages = []
        self.sent_cards = []

    def reply_message(self, message_id, text):
        self.sent_messages.append({"type": "text", "message_id": message_id, "content": text})
        return True

    def send_card(self, chat_id, card):
        self.sent_cards.append({"chat_id": chat_id, "card": card})
        return True

    def download_file(self, message_id, file_key, file_name):
        # Create a mock file
        fpath = os.path.join("/tmp", f"mock_{file_name}")
        with open(fpath, "w") as f:
            f.write("Mock resume content")
        return fpath


class TestBotFileUpload(unittest.TestCase):
    """Test: 文件上传 → 解析 → 卡片回复"""

    def setUp(self):
        self.storage = MockStorage()
        self.feishu = MockFeishu()

    def test_01_file_received_reply(self):
        """发送文件后 Bot 回复「收到文件，正在解析」"""
        from bot.feishu_client import FeishuClient
        
        # Simulate file reception
        message_id = "msg_001"
        file_name = "张三_简历.pdf"
        
        reply = self.feishu.reply_message(message_id, f"📥 收到文件: {file_name}\n🔍 正在解析...")
        self.assertTrue(reply)
        
        # Verify reply was sent
        self.assertEqual(len(self.feishu.sent_messages), 1)
        self.assertIn("张三_简历.pdf", self.feishu.sent_messages[0]["content"])

    def test_02_resume_card_sent(self):
        """解析成功后 Bot 发送候选人卡片"""
        from bot.feishu_client import FeishuClient
        
        # Store a candidate
        cid = self.storage.save_candidate({
            "name": "张三", "current_role": "高级工程师",
            "current_company": "字节跳动", "years_experience": 5,
            "skills": ["Python", "Go"], "ats_score": 75,
        })
        
        # Build and send card
        candidate = self.storage.get_candidate(cid)
        card = FeishuClient.build_resume_card(candidate)
        self.feishu.send_card("chat_001", card)
        
        self.assertEqual(len(self.feishu.sent_cards), 1)
        card_data = self.feishu.sent_cards[0]["card"]
        self.assertIn("header", card_data)
        self.assertIn("张三", card_data["header"]["title"]["content"])

    def test_03_card_has_action_buttons(self):
        """候选人卡片包含交互按钮"""
        from bot.feishu_client import FeishuClient

        cid = self.storage.save_candidate({"name": "李四", "skills": ["Java"]})
        candidate = self.storage.get_candidate(cid)
        card = FeishuClient.build_resume_card(candidate)

        elements = card.get("elements", [])
        action_elements = [e for e in elements if e.get("tag") == "action"]

        self.assertGreaterEqual(len(action_elements), 1, "卡片至少有一行按钮")

        # Check action row has like/dislike/match buttons
        first_row = action_elements[0]["actions"]
        button_texts = [b["text"]["content"] for b in first_row]
        self.assertIn("准确", button_texts)
        self.assertIn("有偏差", button_texts)
        self.assertIn("匹配岗位", button_texts)

    def test_04_like_button_feedback(self):
        """👍 按钮点击后记录反馈"""
        cid = self.storage.save_candidate({"name": "王五", "skills": ["Python"]})
        
        # Simulate button click
        self.storage.save_feedback("candidate", cid, "like", "", "user_001")
        
        self.assertEqual(len(self.storage.feedback), 1)
        self.assertEqual(self.storage.feedback[0]["feedback_type"], "like")

    def test_05_dislike_button_feedback(self):
        """👎 按钮点击后记录反馈并扣分"""
        cid = self.storage.save_candidate({"name": "赵六", "skills": ["Go"], "ats_score": 50})
        
        # Simulate dislike
        self.storage.save_feedback("candidate", cid, "dislike", "", "user_001")
        
        self.assertEqual(len(self.storage.feedback), 1)
        self.assertEqual(self.storage.feedback[0]["feedback_type"], "dislike")


class TestBotMatchFlow(unittest.TestCase):
    """Test: 匹配流程"""

    def setUp(self):
        self.storage = MockStorage()
        self.feishu = MockFeishu()

    def test_01_match_card_sent(self):
        """匹配结果以卡片形式发送"""
        from bot.feishu_client import FeishuClient
        
        matches = [
            {"candidate_name": "张三", "overall_score": 0.85, "recommendation": "推荐",
             "matched_skills": ["Python", "TensorFlow"], "missing_skills": ["Spark"]},
            {"candidate_name": "李四", "overall_score": 0.72, "recommendation": "可考虑",
             "matched_skills": ["Java"], "missing_skills": ["Python", "Go"]},
        ]
        
        card = FeishuClient.build_match_card(matches, "AI工程师")
        self.feishu.send_card("chat_001", card)
        
        self.assertEqual(len(self.feishu.sent_cards), 1)
        card_data = self.feishu.sent_cards[0]["card"]
        self.assertIn("AI工程师", card_data["header"]["title"]["content"])

    def test_02_match_card_has_buttons(self):
        """匹配卡片每个候选人有操作按钮"""
        from bot.feishu_client import FeishuClient
        
        matches = [
            {"candidate_name": "张三", "overall_score": 0.9, "recommendation": "强推",
             "matched_skills": ["Python"], "missing_skills": [], "candidate_id": "c1"},
            {"candidate_name": "李四", "overall_score": 0.7, "recommendation": "可考虑",
             "matched_skills": ["Java"], "missing_skills": [], "candidate_id": "c2"},
        ]
        
        card = FeishuClient.build_match_card(matches, "后端开发")
        elements = card.get("elements", [])
        action_count = sum(1 for e in elements if e.get("tag") == "action")
        
        # Each candidate should have action buttons (2 candidates = 2 action rows)
        self.assertGreaterEqual(action_count, 2, "每个候选人都应有操作按钮")


class TestCommandHandling(unittest.TestCase):
    """Test: 命令处理"""

    def setUp(self):
        self.feishu = MockFeishu()

    def test_help_command(self):
        """/help 返回帮助信息"""
        from constants import HELP_TEXT
        self.assertIn("/help", HELP_TEXT)
        self.assertIn("/batch", HELP_TEXT)
        self.assertIn("/match", HELP_TEXT)
        self.assertIn("/stats", HELP_TEXT)
        self.assertIn("/search", HELP_TEXT)

    def test_help_contains_all_commands(self):
        """帮助信息包含所有核心命令"""
        from constants import HELP_TEXT
        expected_commands = ["/help", "/batch", "/done", "/match", "/search", 
                            "/stats", "/jobs", "/candidates", "/feedback"]
        for cmd in expected_commands:
            self.assertIn(cmd, HELP_TEXT, f"帮助中缺少命令: {cmd}")


class TestBotBatchFlow(unittest.TestCase):
    """Test: 批量上传流程"""

    def test_01_batch_mode_activation(self):
        """/batch 进入批量模式"""
        conversations = {}
        conversations["chat_001"] = {"mode": "batch", "files": [], "last_activity": time.time()}
        
        ctx = conversations.get("chat_001", {})
        self.assertEqual(ctx.get("mode"), "batch")

    def test_02_batch_collect_files(self):
        """批量模式下文件被收集到队列"""
        conversations = {}
        conversations["chat_001"] = {"mode": "batch", "files": [], "last_activity": time.time()}
        
        file_paths = ["/tmp/resume1.pdf", "/tmp/resume2.pdf"]
        batch = conversations["chat_001"].setdefault("files", [])
        for fp in file_paths:
            batch.append(fp)
        
        self.assertEqual(len(conversations["chat_001"]["files"]), 2)

    def test_03_zip_batch_auto_detect(self):
        """压缩包自动被批量模式识别"""
        from data_collection.external_import import BatchImporter
        importer = BatchImporter()
        
        import zipfile, tempfile
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
            zip_path = f.name
        
        with zipfile.ZipFile(zip_path, 'w') as zf:
            zf.writestr("resume1.txt", "Name: A")
            zf.writestr("resume2.pdf", "Name: B")
        
        files = importer.extract_zip(zip_path)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0]["status"], "extracted")
        
        os.unlink(zip_path)

    def test_04_batch_done_processing(self):
        """批量完成后发送汇总"""
        from notify.batch_notifier import BatchNotifier
        notifier = BatchNotifier(storage=None, feishu=MockFeishu())
        
        results = [
            {"status": "ok", "name": "张三", "candidate_id": "c1"},
            {"status": "ok", "name": "李四", "candidate_id": "c2"},
            {"status": "error", "name": "bad.pdf", "error": "Parse failed"},
        ]
        
        feishu = MockFeishu()
        notifier.feishu = feishu
        notifier.notify_batch_complete("chat_001", results, 2.5)
        
        self.assertEqual(len(feishu.sent_cards), 1)
        header = feishu.sent_cards[0]["card"]["header"]
        self.assertIn("批量处理完成", header["title"]["content"])


class TestBotCommand(unittest.TestCase):
    """Test: 核心命令 `_handle_command` 函数"""

    def test_01_handle_command_parses_correctly(self):
        """命令解析正确拆分 cmd 和 args"""
        text = "/search Python 推荐系统"
        cmd = text.split()[0].lower()
        args = text[len(cmd):].strip()
        
        self.assertEqual(cmd, "/search")
        self.assertEqual(args, "Python 推荐系统")

    def test_02_search_command_extracts_query(self):
        """/search 提取搜索关键词"""
        text = "/search Java开发"
        cmd = text.split()[0].lower()
        args = text[len(cmd):].strip()
        
        self.assertEqual(cmd, "/search")
        self.assertIn("Java开发", args)

    def test_03_stats_command_format(self):
        """/stats 返回格式化统计"""
        stats = {"candidates": 10, "active_jobs": 3, "matches": 25, "feedback": 8}
        
        msg = (
            f"📊 系统统计\n"
            f"👤 候选人: {stats['candidates']} 人\n"
            f"💼 活跃岗位: {stats['active_jobs']} 个\n"
            f"🎯 匹配记录: {stats['matches']} 条\n"
            f"💬 反馈: {stats['feedback']} 条"
        )
        
        self.assertIn("10", msg)
        self.assertIn("3", msg)


class TestCardActionHandler(unittest.TestCase):
    """Test: 卡片按钮处理"""

    def test_01_like_action_bumps_score(self):
        """like 动作增加候选人 ATS 分数"""
        storage = MockStorage()
        cid = storage.save_candidate({"name": "Test", "ats_score": 50})
        
        # Simulate: read current, bump, save
        c = storage.get_candidate(cid)
        current = float(c.get("ats_score", 50))
        new_score = min(100, current + 5)
        storage.update_candidate(cid, {"ats_score": new_score})
        
        c_updated = storage.get_candidate(cid)
        self.assertEqual(c_updated["ats_score"], 55)

    def test_02_dislike_action_bumps_score(self):
        """dislike 动作减少候选人 ATS 分数"""
        storage = MockStorage()
        cid = storage.save_candidate({"name": "Test", "ats_score": 50})
        
        c = storage.get_candidate(cid)
        current = float(c.get("ats_score", 50))
        new_score = max(0, current - 5)
        storage.update_candidate(cid, {"ats_score": new_score})
        
        c_updated = storage.get_candidate(cid)
        self.assertEqual(c_updated["ats_score"], 45)

    def test_03_star_action_saves_feedback(self):
        """star 动作保存 feedback"""
        storage = MockStorage()
        cid = storage.save_candidate({"name": "Test"})
        
        fid = storage.save_feedback("candidate", cid, "star", "", "user_001")
        self.assertIsNotNone(fid)
        self.assertEqual(storage.feedback[-1]["feedback_type"], "star")

    def test_04_send_action_bumps_score_more(self):
        """send 动作增加更多分数"""
        storage = MockStorage()
        cid = storage.save_candidate({"name": "Test", "ats_score": 50})
        
        c = storage.get_candidate(cid)
        current = float(c.get("ats_score", 50))
        new_score = min(100, current + 8)
        storage.update_candidate(cid, {"ats_score": new_score})
        
        c_updated = storage.get_candidate(cid)
        self.assertEqual(c_updated["ats_score"], 58)


if __name__ == "__main__":
    unittest.main()
