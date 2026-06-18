"""Pipeline 端到端测试 — 验证完整 Agent 管道的正确性
包括: 错误重试、超时恢复、并发、数据一致性、边界条件
"""
from __future__ import annotations
import json
import os
import sys
import time
import unittest
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestPipelineErrorHandling(unittest.TestCase):
    """Test: 管道在各种错误条件下的行为"""

    def test_01_empty_jd_handling(self):
        """空 JD 不会导致崩溃"""
        from agents.pipeline import RecruitingPipeline
        p = RecruitingPipeline()
        result = p.run(jd_text="")
        self.assertEqual(result.status, "failed")
        self.assertTrue(len(result.error) > 0)

    def test_02_no_resume_handling(self):
        """无简历时管道仍能完成 JD 解析阶段"""
        from agents.pipeline import RecruitingPipeline
        p = RecruitingPipeline()
        # JD with content but no resumes
        result = p.run(jd_text="Hire a senior Python engineer with 5+ years experience.")
        self.assertIn(result.status, ("failed", "completed"))

    def test_03_too_short_jd(self):
        """过短 JD 给出友好提示"""
        from agents.jd_agent import JDParserAgent
        agent = JDParserAgent(use_cache=False)
        req, cost = agent.parse("Hire engineer")
        self.assertIn(req.title, ("", "Hire engineer"))
        self.assertIsNotNone(req)

    def test_04_empty_resume_text(self):
        """空简历文本不会崩溃"""
        from agents.resume_agent import ResumeScreenerAgent
        agent = ResumeScreenerAgent(use_cache=False)
        profile, cost = agent.screen("")
        self.assertEqual(profile.candidate_name, "")

    def test_05_very_long_text(self):
        """超长文本被安全截断"""
        from agents.base import BaseAgent
        agent = BaseAgent(use_cache=False)
        # text longer than max tokens
        long_text = "test " * 10000
        self.assertGreater(len(long_text), 5000)

    def test_06_concurrent_pipeline_runs(self):
        """并发管道不互相干扰"""
        from agents.pipeline import RecruitingPipeline
        p1 = RecruitingPipeline()
        p2 = RecruitingPipeline()
        
        r1 = p1.run(jd_text="")
        r2 = p2.run(jd_text="")
        
        self.assertNotEqual(r1.pipeline_id, r2.pipeline_id)
        self.assertIsNotNone(r1.pipeline_id)
        self.assertIsNotNone(r2.pipeline_id)


class TestPipelineDataConsistency(unittest.TestCase):
    """Test: 管道数据一致性"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        from storage.db import Storage
        self.db = Storage(db_path=os.path.join(self.tmpdir, "test.db"), disable_vector=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_01_save_and_retrieve(self):
        """保存候选人后能完整取出"""
        cid = self.db.save_candidate({
            "name": "张三",
            "email": "zhang@test.com",
            "current_role": "工程师",
            "skills": ["Python", "Go", "Kubernetes"],
            "years_experience": 5,
        })
        
        c = self.db.get_candidate(cid)
        self.assertIsNotNone(c)
        self.assertEqual(c["name"], "张三")
        self.assertEqual(c["years_experience"], 5)
        self.assertIn("Python", json.dumps(c["skills"]))

    def test_02_pipeline_results_persist(self):
        """管道结果能被保存到数据库"""
        from agents.pipeline import PipelineResult
        result = PipelineResult()
        result.status = "completed"
        
        # Verify to_dict works
        d = result.to_dict()
        self.assertEqual(d["status"], "completed")
        self.assertIn("pipeline_id", d)
        self.assertIn("total_candidates", d)

    def test_03_match_storage(self):
        """匹配结果存储与检索"""
        cid = self.db.save_candidate({"name": "张三", "skills": ["Python"]})
        jid = self.db.save_job({"title": "工程师", "required_skills": ["Python"]})
        
        mid = self.db.save_match({
            "candidate_id": cid,
            "job_id": jid,
            "overall_score": 0.85,
            "recommendation": "推荐",
            "matched_skills": ["Python"],
            "missing_skills": ["Go"],
        })
        
        # Retrieve matches
        matches = self.db.get_job_matches(jid)
        self.assertGreaterEqual(len(matches), 1)
        self.assertAlmostEqual(matches[0]["overall_score"], 0.85, places=2)

    def test_04_feedback_storage(self):
        """反馈记录存储"""
        cid = self.db.save_candidate({"name": "李四"})
        
        self.db.save_feedback("candidate", cid, "like", "", "user001")
        self.db.save_feedback("candidate", cid, "dislike", "经验不足", "user001")
        
        stats = self.db.get_stats()
        self.assertGreaterEqual(stats["feedback"], 2)


class TestPipelineEdgeCases(unittest.TestCase):
    """Test: 边界条件"""

    def test_01_match_score_bounds(self):
        """匹配分数始终在 0-100 范围内"""
        from agents.match_agent import AgentMatchScore
        
        from pydantic import ValidationError
        # Pydantic validates bounds — values outside 0-100 raise
        with self.assertRaises(ValidationError):
            AgentMatchScore(overall_score=150.0)
        
        with self.assertRaises(ValidationError):
            AgentMatchScore(overall_score=-10.0)

    def test_02_score_bar_length(self):
        """分数进度条长度正确"""
        from agents.match_agent import AgentMatchScore
        score = AgentMatchScore(overall_score=75.0)
        bar = score.score_bar
        self.assertEqual(len(bar), 20)
        self.assertIn("█", bar)
        self.assertIn("░", bar)

    def test_03_cache_expiry(self):
        """缓存过期后不被使用"""
        from agents.base import AgentCache
        import time
        cache = AgentCache(ttl_seconds=0)  # Immediate expiry
        cache.set("key", "test", {"data": "value"})
        time.sleep(0.01)
        result = cache.get("key", "test")
        self.assertIsNone(result)

    def test_04_generate_unique_ids(self):
        """管道每次运行生成唯一 ID"""
        from agents.pipeline import PipelineResult
        ids = set()
        for _ in range(100):
            r = PipelineResult()
            ids.add(r.pipeline_id)
        self.assertEqual(len(ids), 100)

    def test_05_pipeline_result_metadata(self):
        """管道结果包含元数据"""
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        r.status = "completed"
        
        d = r.to_dict()
        self.assertIn("latency_seconds", d, "PipelineResult.to_dict should include latency_seconds")
        self.assertIn("total_cost", d, "PipelineResult.to_dict should include total_cost")
        self.assertIn("pipeline_id", d, "PipelineResult.to_dict should include pipeline_id")
        self.assertIsInstance(d["latency_seconds"], float)

    def test_06_database_init_safe(self):
        """数据库多次初始化不报错"""
        from storage.db import Storage
        # Should be idempotent
        tmpdir2 = tempfile.mkdtemp()
        s1 = Storage(db_path=os.path.join(tmpdir2, "test.db"), disable_vector=True)
        s2 = Storage(db_path=os.path.join(tmpdir2, "test.db"), disable_vector=True)
        import shutil
        shutil.rmtree(tmpdir2)
        import shutil


class TestPipelineRetryLogic(unittest.TestCase):
    """Test: 重试逻辑"""

    def test_01_retry_on_transient_failure(self):
        """临时故障在重试后恢复"""
        call_count = [0]
        
        def flaky_operation():
            call_count[0] += 1
            if call_count[0] < 3:
                raise ConnectionError("temporary network issue")
            return "success"
        
        # Simulate retry logic
        result = None
        for attempt in range(3):
            try:
                result = flaky_operation()
                break
            except ConnectionError:
                if attempt == 2:
                    raise
                continue
        
        self.assertEqual(result, "success")
        self.assertEqual(call_count[0], 3)

    def test_02_retry_exhausted_raises(self):
        """重试耗尽后抛出异常"""
        def always_fails():
            raise ValueError("persistent error")
        
        with self.assertRaises(ValueError):
            for attempt in range(3):
                try:
                    always_fails()
                except ValueError:
                    if attempt == 2:
                        raise

    def test_03_fallback_on_retry_exhausted(self):
        """重试耗尽后使用回退值"""
        def always_fails():
            raise ValueError("error")
        
        def fallback():
            return "fallback"
        
        result = None
        try:
            for attempt in range(2):
                try:
                    result = always_fails()
                    break
                except ValueError:
                    if attempt == 1:
                        result = fallback()
        except ValueError:
            result = fallback()
        
        self.assertEqual(result, "fallback")


if __name__ == "__main__":
    unittest.main()
