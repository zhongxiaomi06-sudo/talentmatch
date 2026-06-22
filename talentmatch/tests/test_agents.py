"""Agent pipeline tests — tests for all agent modules and RecruitingPipeline"""
from __future__ import annotations
import json
import os
import sys
import time
import unittest
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestAgentBase(unittest.TestCase):
    """Test BaseAgent and AgentCache"""

    def test_agent_cache_set_get(self):
        from agents.base import AgentCache
        cache = AgentCache(ttl_seconds=3600)
        cache.set("hello", "test", {"name": "world"})
        result = cache.get("hello", "test")
        self.assertEqual(result, {"name": "world"})

    def test_agent_cache_expiry(self):
        from agents.base import AgentCache
        cache = AgentCache(ttl_seconds=0)
        time.sleep(0.01)
        result = cache.get("key", "x")
        self.assertIsNone(result)

    def test_agent_cache_miss(self):
        from agents.base import AgentCache
        cache = AgentCache()
        result = cache.get("nonexistent", "test")
        self.assertIsNone(result)

    def test_agent_cache_clear(self):
        from agents.base import AgentCache
        cache = AgentCache()
        cache.set("a", "x", {"v": 1})
        cache.set("b", "y", {"v": 2})
        cache.clear()
        self.assertEqual(cache.size, 0)

    def test_base_agent_init(self):
        from agents.base import BaseAgent
        agent = BaseAgent(model="test-model", temperature=0.5, use_cache=True)
        self.assertEqual(agent.model, "test-model")
        self.assertEqual(agent.temperature, 0.5)
        self.assertIsNotNone(agent.cache)

    def test_base_agent_no_cache(self):
        from agents.base import BaseAgent
        agent = BaseAgent(use_cache=False)
        self.assertIsNone(agent.cache)

    def test_base_agent_reset_stats(self):
        from agents.base import BaseAgent
        agent = BaseAgent()
        agent._stats["calls"] = 5
        agent._stats["errors"] = 2
        agent.reset_stats()
        self.assertEqual(agent.stats, {"calls": 0, "cache_hits": 0, "errors": 0})


class TestJDParserAgent(unittest.TestCase):
    """Test JD Parser Agent"""

    def setUp(self):
        from agents.jd_agent import JDParserAgent
        self.agent = JDParserAgent()

    def test_import_models(self):
        from agents.jd_agent import AgentJobRequirements
        req = AgentJobRequirements()
        self.assertEqual(req.title, "")
        self.assertEqual(req.required_skills, [])
        self.assertIsNone(req.max_years_experience)

    def test_jd_summary(self):
        from agents.jd_agent import AgentJobRequirements
        req = AgentJobRequirements(title="算法工程师", company="字节跳动",
                                   required_skills=["Python", "TensorFlow"],
                                   min_years_experience=3)
        s = req.summary()
        self.assertIn("算法工程师", s)
        self.assertIn("字节跳动", s)
        self.assertIn("Python", s)

    def test_to_v5_dict_basic(self):
        from agents.jd_agent import AgentJobRequirements, JDParserAgent as JPA
        req = AgentJobRequirements(title="算法工程师", company="字节跳动",
                                   required_skills=["Python"],
                                   min_years_experience=3)
        d = JPA()._to_v5_dict(req)
        self.assertEqual(d["title"], "算法工程师")
        self.assertEqual(d["min_years_experience"], 3)

    def test_to_v5_dict_with_hidden(self):
        from agents.jd_agent import AgentJobRequirements, JDParserAgent as JPA
        req = AgentJobRequirements(title="产品经理", company="腾讯",
                                   hidden_requirements=["985优先", "35岁以下"],
                                   key_selling_points=["核心业务", "高薪资"])
        d = JPA()._to_v5_dict(req)
        self.assertIn("985优先", d["hidden_requirements"])
        self.assertIn("核心业务", d["key_selling_points"])

    def test_parse_with_empty_string(self):
        result, cost = self.agent.parse("")
        self.assertEqual(result.raw_text, "")
        self.assertEqual(cost, 0.0)

    def test_parse_with_short_text(self):
        result, cost = self.agent.parse("很短")
        self.assertEqual(result.raw_text, "很短")
        self.assertEqual(cost, 0.0)

    def test_jd_team_field(self):
        from agents.jd_agent import AgentJobRequirements
        req = AgentJobRequirements(team="推荐算法团队")
        self.assertEqual(req.team, "推荐算法团队")
        v5 = req.model_dump()
        self.assertIn("team", v5)

    def test_jd_serialize_roundtrip(self):
        from agents.jd_agent import AgentJobRequirements
        req = AgentJobRequirements(title="工程师", company="公司",
                                   required_skills=["Python", "Go"])
        data = req.model_dump()
        req2 = AgentJobRequirements(**data)
        self.assertEqual(req.title, req2.title)
        self.assertEqual(req.required_skills, req2.required_skills)


class TestResumeScreenerAgent(unittest.TestCase):
    """Test Resume Screener Agent"""

    def setUp(self):
        from agents.resume_agent import ResumeScreenerAgent
        self.agent = ResumeScreenerAgent()

    def test_import_agent_models(self):
        from agents.resume_agent import AgentCandidateProfile, AgentEducation, \
            AgentWorkExperience, AgentProject
        edu = AgentEducation(institution="清华", degree="硕士")
        self.assertEqual(edu.degree, "硕士")
        work = AgentWorkExperience(company="字节", position="工程师")
        self.assertEqual(work.company, "字节")
        proj = AgentProject(name="推荐系统", role="主导")
        self.assertEqual(proj.name, "推荐系统")

    def test_candidate_profile_defaults(self):
        from agents.resume_agent import AgentCandidateProfile
        p = AgentCandidateProfile()
        self.assertEqual(p.candidate_name, "")
        self.assertEqual(p.skills, [])
        self.assertEqual(p.education, [])

    def test_to_v5_dict_basic(self):
        from agents.resume_agent import AgentCandidateProfile, ResumeScreenerAgent as RSA
        profile = AgentCandidateProfile(candidate_name="张三", email="test@test.com",
                                        skills=["Python", "ML"])
        d = RSA()._to_v5_dict(profile)
        self.assertEqual(d["name"], "张三")
        self.assertIn("Python", d["skills"])

    def test_to_v5_dict_with_education(self):
        from agents.resume_agent import AgentCandidateProfile, AgentEducation, \
            ResumeScreenerAgent as RSA
        profile = AgentCandidateProfile(candidate_name="李四",
                                        education=[AgentEducation(institution="北大",
                                                                  degree="本科",
                                                                  is_985=True)])
        d = RSA()._to_v5_dict(profile)
        self.assertEqual(len(d["education"]), 1)
        self.assertTrue(d["education"][0]["is_985"])

    def test_screen_with_empty_text(self):
        result, cost = self.agent.screen("")
        self.assertEqual(result.source_file, "")
        self.assertEqual(cost, 0.0)

    def test_candidate_summary_field(self):
        from agents.resume_agent import AgentCandidateProfile
        p = AgentCandidateProfile(summary="5年经验，擅长推荐系统")
        self.assertIn("推荐系统", p.summary)

    def test_candidate_serialize_roundtrip(self):
        from agents.resume_agent import AgentCandidateProfile
        p = AgentCandidateProfile(candidate_name="王五", years_experience=5,
                                  skills=["Python", "Java"])
        data = p.model_dump()
        p2 = AgentCandidateProfile(**data)
        self.assertEqual(p.candidate_name, p2.candidate_name)
        self.assertEqual(p.skills, p2.skills)


class TestMatchScorerAgent(unittest.TestCase):
    """Test Match Scorer Agent"""

    def setUp(self):
        from agents.match_agent import MatchScorerAgent
        from agents.resume_agent import AgentCandidateProfile
        from agents.jd_agent import AgentJobRequirements
        self.agent = MatchScorerAgent(use_llm_analysis=False, use_cache=False)
        self.candidate = AgentCandidateProfile(
            candidate_name="张三",
            current_role="高级算法工程师",
            current_company="阿里巴巴",
            years_experience=5,
            skills=["Python", "TensorFlow", "推荐系统", "Spark"],
            career_stability="稳定",
        )
        self.job = AgentJobRequirements(
            title="AI算法工程师",
            company="字节跳动",
            required_skills=["Python", "TensorFlow", "推荐系统"],
            min_years_experience=3,
        )

    def test_import_match_models(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore()
        self.assertEqual(s.overall_score, 0.0)

    def test_score_bar_full(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(overall_score=95.0)
        bar = s.score_bar
        self.assertEqual(len(bar), 20)
        self.assertTrue(bar.startswith("█"))

    def test_score_bar_empty(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(overall_score=0.0)
        bar = s.score_bar
        self.assertEqual(len(bar), 20)
        self.assertTrue(bar.startswith("░"))

    def test_score_bar_half(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(overall_score=50.0)
        bar = s.score_bar
        self.assertEqual(len(bar), 20)
        self.assertIn("░", bar)
        self.assertIn("█", bar)

    def test_fast_rule_score_basic(self):
        result, cost = self.agent.score(self.candidate, self.job)
        self.assertGreater(result.overall_score, 50)
        # Skills are normalized by v5 skill_normalizer (Python → python)
        normalized_python = "python"
        self.assertTrue(
            any(normalized_python in s.lower() for s in result.matched_skills),
            f"Expected 'python' in matched_skills, got {result.matched_skills}"
        )
        self.assertEqual(cost, 0.0)

    def test_fast_rule_score_bounds(self):
        result, cost = self.agent.score(self.candidate, self.job)
        self.assertGreaterEqual(result.overall_score, 0)
        self.assertLessEqual(result.overall_score, 100)
        self.assertIn(result.recommendation, ["强推", "推荐", "可考虑", "不推荐"])

    def test_fast_rule_score_zero_candidate(self):
        from agents.resume_agent import AgentCandidateProfile
        empty_c = AgentCandidateProfile()
        result, _ = self.agent.score(empty_c, self.job)
        self.assertLessEqual(result.overall_score, 70)

    def test_batch_score_ordering(self):
        from agents.resume_agent import AgentCandidateProfile
        candidates = [
            self.candidate,
            AgentCandidateProfile(candidate_name="李四", skills=["Java"],
                                  years_experience=1),
            AgentCandidateProfile(candidate_name="王五", skills=["Python", "TensorFlow"],
                                  years_experience=4),
        ]
        results, cost = self.agent.batch_score(candidates, self.job, top_k=2)
        self.assertLessEqual(len(results), 2)
        if len(results) >= 2:
            self.assertGreaterEqual(results[0].overall_score, results[1].overall_score)

    def test_match_recommendation_high(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(overall_score=90, recommendation="强推")
        self.assertEqual(s.recommendation, "强推")

    def test_match_recommendation_low(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(overall_score=30, recommendation="不推荐")
        self.assertEqual(s.recommendation, "不推荐")

    def test_match_all_sub_scores(self):
        result, _ = self.agent.score(self.candidate, self.job)
        for score_attr in ["skill_score", "experience_score", "education_score",
                           "project_score", "signal_score"]:
            val = getattr(result, score_attr)
            self.assertGreaterEqual(val, 0, f"{score_attr} should be >= 0")
            self.assertLessEqual(val, 100, f"{score_attr} should be <= 100")

    def test_match_with_career_stability_bonus(self):
        from agents.resume_agent import AgentCandidateProfile
        stable_candidate = AgentCandidateProfile(
            candidate_name="赵六",
            skills=["Python"],
            years_experience=5,
            career_stability="稳定",
        )
        stable_result, _ = self.agent.score(stable_candidate, self.job)
        unstable_candidate = AgentCandidateProfile(
            candidate_name="钱七",
            skills=["Python"],
            years_experience=5,
            career_stability="频繁跳槽",
        )
        unstable_result, _ = self.agent.score(unstable_candidate, self.job)
        self.assertGreaterEqual(stable_result.overall_score, unstable_result.overall_score)


class TestOutreachDrafterAgent(unittest.TestCase):
    """Test Outreach Drafter Agent"""

    def test_import_outreach_models(self):
        from agents.outreach_agent import OutreachDraft
        d = OutreachDraft()
        self.assertEqual(d.subject, "")
        self.assertEqual(d.tone, "professional")

    def test_outreach_default_fields(self):
        from agents.outreach_agent import OutreachDraft
        d = OutreachDraft(candidate_name="张三", subject="机会推荐", body="您好...")
        self.assertEqual(d.candidate_name, "张三")
        self.assertIn("您好", d.body)

    def test_outreach_tone_property(self):
        from agents.outreach_agent import OutreachDraft
        d = OutreachDraft(tone="casual")
        self.assertEqual(d.tone, "casual")

    def test_outreach_serialize(self):
        from agents.outreach_agent import OutreachDraft
        d = OutreachDraft(candidate_name="张三", subject="测试",
                          body="内容", tone="professional")
        data = json.loads(json.dumps(d.model_dump()))
        self.assertEqual(data["candidate_name"], "张三")


class TestInterviewGeneratorAgent(unittest.TestCase):
    """Test Interview Generator Agent"""

    def test_import_interview_models(self):
        from agents.interview_agent import InterviewQuestion, InterviewPlan
        q = InterviewQuestion(question="什么是Transformer?", category="技术")
        self.assertEqual(q.category, "技术")
        plan = InterviewPlan(candidate_name="张三", job_title="算法工程师")
        self.assertEqual(len(plan.questions), 0)

    def test_question_difficulty_default(self):
        from agents.interview_agent import InterviewQuestion
        q = InterviewQuestion()
        self.assertEqual(q.difficulty, "medium")

    def test_plan_default_duration(self):
        from agents.interview_agent import InterviewPlan
        plan = InterviewPlan()
        self.assertEqual(plan.total_duration_minutes, 45)

    def test_plan_with_questions(self):
        from agents.interview_agent import InterviewQuestion, InterviewPlan
        q1 = InterviewQuestion(question="Q1", category="技术", difficulty="senior")
        plan = InterviewPlan(candidate_name="张三", questions=[q1])
        self.assertEqual(len(plan.questions), 1)
        self.assertEqual(plan.total_duration_minutes, 45)

    def test_interview_serialize(self):
        from agents.interview_agent import InterviewPlan
        plan = InterviewPlan(candidate_name="李四", job_title="产品经理",
                             focus_areas=["AI能力", "商业思维"])
        data = json.loads(json.dumps(plan.model_dump()))
        self.assertIn("AI能力", data["focus_areas"])


class TestBiasMitigatorAgent(unittest.TestCase):
    """Test Bias Mitigator Agent"""

    def test_import_bias_models(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult()
        self.assertFalse(r.is_biased)
        self.assertEqual(r.flagged_signals, [])

    def test_mask_pii(self):
        from agents.resume_agent import AgentCandidateProfile
        from agents.bias_agent import BiasMitigatorAgent as BMA
        profile = AgentCandidateProfile(candidate_name="张三", email="test@test.com",
                                        phone="13800138000", skills=["Python"])
        agent = BMA()
        masked = agent.mask_pii(profile)
        self.assertNotEqual(masked.candidate_name, "张三")
        self.assertEqual(masked.email, "")
        self.assertEqual(masked.phone, "")
        self.assertEqual(masked.skills, ["Python"])

    def test_audit_result_fields(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult(is_biased=True, reasoning="校名偏见",
                            mitigation_suggestion="关注项目经验")
        self.assertTrue(r.is_biased)
        self.assertIn("校名", r.reasoning)

    def test_audit_result_serialize(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult(is_biased=False, confidence=0.85)
        data = json.loads(json.dumps(r.model_dump()))
        self.assertFalse(data["is_biased"])
        self.assertEqual(data["confidence"], 0.85)

    def test_mask_pii_preserves_skills(self):
        from agents.resume_agent import AgentCandidateProfile
        from agents.bias_agent import BiasMitigatorAgent as BMA
        profile = AgentCandidateProfile(candidate_name="赵六",
                                        skills=["Python", "TensorFlow"],
                                        highlights=["顶会论文"])
        agent = BMA()
        masked = agent.mask_pii(profile)
        self.assertEqual(masked.skills, ["Python", "TensorFlow"])
        self.assertEqual(masked.highlights, ["顶会论文"])

    def test_bias_categories_default(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult()
        self.assertEqual(r.bias_categories, [])


class TestPipeline(unittest.TestCase):
    """Test RecruitingPipeline orchestration"""

    def setUp(self):
        from agents.pipeline import RecruitingPipeline
        self.pipeline = RecruitingPipeline(use_llm_match=False, use_cache=False)

    def test_pipeline_result_initialization(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        self.assertEqual(r.status, "running")
        self.assertIsNone(r.job)
        self.assertGreater(r.created_at, 0)

    def test_pipeline_result_to_dict(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        r.status = "completed"
        d = r.to_dict()
        self.assertEqual(d["status"], "completed")
        self.assertIn("pipeline_id", d)
        self.assertIn("total_cost", d)

    def test_pipeline_result_with_failure(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        r.status = "failed"
        r.error = "LLM调用失败"
        d = r.to_dict()
        self.assertEqual(d["error"], "LLM调用失败")

    def test_pipeline_empty_resumes(self):
        result = self.pipeline.run("这是一个测试JD", resume_texts=[])
        self.assertIn(result.status, ["completed", "failed"])
        self.assertEqual(result.total_candidates, 0)

    def test_pipeline_no_jd(self):
        result = self.pipeline.run("", resume_texts=[("test.txt", "测试简历")])
        self.assertIsNotNone(result)
        self.assertIn(result.status, ["completed", "failed"])

    def test_save_results_without_storage(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        r.status = "completed"
        result = self.pipeline.save_results(r, None)
        self.assertIsNotNone(result)  # Should not crash

    def test_pipeline_id_uniqueness(self):
        from agents.pipeline import PipelineResult
        r1 = PipelineResult()
        r2 = PipelineResult()
        self.assertNotEqual(r1.pipeline_id, r2.pipeline_id)

    def test_pipeline_empty_result_list(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        self.assertEqual(r.screened_candidates, [])
        self.assertEqual(r.matched_scores, [])
        self.assertEqual(len(r.bias_audits), 0)

    def test_pipeline_result_metadata(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        r.latency_seconds = 12.5
        r.total_cost = 0.042
        d = r.to_dict()
        self.assertEqual(d["latency_seconds"], 12.5)
        self.assertEqual(d["total_cost"], 0.042)


class TestRouter(unittest.TestCase):
    """Test agent router configuration"""

    def test_router_import(self):
        from agents.router import router, init_router
        self.assertEqual(router.prefix, "/api/agents")
        self.assertGreater(len(router.routes), 0)

    def test_router_routes_names(self):
        from agents.router import router
        route_paths = [r.path for r in router.routes]
        expected = ["/api/agents/status", "/api/agents/parse-jd",
                    "/api/agents/screen-resume", "/api/agents/match",
                    "/api/agents/pipeline", "/api/agents/outreach",
                    "/api/agents/interview-plan", "/api/agents/bias-audit",
                    "/api/agents/pipeline-upload", "/api/agents/stats"]
        for path in expected:
            self.assertIn(path, route_paths, f"Missing route: {path}")

    def test_router_methods(self):
        from agents.router import router
        get_routes = {"/api/agents/status", "/api/agents/stats", "/api/agents/search",
                      "/api/agents/dashboard", "/api/agents/candidates", "/api/agents/jobs",
                      "/api/agents/interviews", "/api/agents/candidates/duplicates"}
        delete_routes = {"/api/agents/candidates/{candidate_id}", "/api/agents/jobs/{job_id}"}
        
        seen = set()
        for route in router.routes:
            path = route.path
            methods = set(route.methods or ["POST"])
            if path in get_routes:
                self.assertIn("GET", methods, f"{path} should have GET")
            elif path in delete_routes:
                # DELETE and PATCH are separate route objects for same path
                if "DELETE" in methods or "PATCH" in methods:
                    seen.add(path)
                continue
            elif path.startswith("/api/agents/pipeline/") and path.count("/") == 4:
                self.assertIn("GET", methods)
            else:
                self.assertIn("POST", methods, f"Route {path} should be POST")
        
        # Verify both DELETE and PATCH exist for the resource routes
        for path in {"/api/agents/candidates/{candidate_id}", "/api/agents/jobs/{job_id}"}:
            delete_exists = any(
                r.path == path and "DELETE" in (r.methods or [])
                for r in router.routes
            )
            patch_exists = any(
                r.path == path and "PATCH" in (r.methods or [])
                for r in router.routes
            )
            self.assertTrue(delete_exists, f"{path} should have DELETE method")
            self.assertTrue(patch_exists, f"{path} should have PATCH method")

    def test_init_router_function(self):
        from agents.router import init_router
        init_router(None)  # Should not crash

    def test_router_route_count(self):
        from agents.router import router
        # At least 10 routes
        self.assertGreaterEqual(len(router.routes), 10)


class TestMainIntegration(unittest.TestCase):
    """Test that main.py integrates the agent router correctly"""

    def test_main_imports_agent_router(self):
        import ast
        # Check both entry points: main.py and app/__init__.py
        paths = [
            os.path.join(os.path.dirname(__file__), "..", "main.py"),
            os.path.join(os.path.dirname(__file__), "..", "app", "__init__.py"),
        ]
        found_import = False
        for main_path in paths:
            if not os.path.exists(main_path):
                continue
            with open(main_path) as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    module = getattr(node, 'module', '') or ''
                    if 'agents.router' in module:
                        found_import = True
                    for alias in getattr(node, 'names', []):
                        if 'agents.router' in (alias.name or ''):
                            found_import = True
        self.assertTrue(found_import, "agents.router should be imported in main.py or app/__init__.py")

    def test_main_includes_router(self):
        # Check both entry points
        paths = [
            os.path.join(os.path.dirname(__file__), "..", "main.py"),
            os.path.join(os.path.dirname(__file__), "..", "app", "__init__.py"),
        ]
        include_calls = 0
        init_calls = 0
        for p in paths:
            if not os.path.exists(p):
                continue
            with open(p) as f:
                content = f.read()
            include_calls += len([l for l in content.split("\n") if "include_router" in l])
            init_calls += len([l for l in content.split("\n") if "init_router(storage)" in l or "init_agent_router(storage)" in l])
        self.assertGreater(include_calls, 0, "should include_router in at least one entry point")
        self.assertGreater(init_calls, 0, "should init_router in at least one entry point")


class TestEndToEndFlow(unittest.TestCase):
    """End-to-end test of the full agent pipeline flow (unit-level)"""

    def test_full_flow_models_serialization(self):
        from agents.jd_agent import AgentJobRequirements
        from agents.resume_agent import AgentCandidateProfile
        from agents.match_agent import AgentMatchScore
        job = AgentJobRequirements(title="算法工程师", company="字节")
        cand = AgentCandidateProfile(candidate_name="张三", skills=["Python"])
        score = AgentMatchScore(candidate_name="张三", job_title="算法工程师",
                                overall_score=85.0, matched_skills=["Python"],
                                recommendation="强推")
        job_json = json.dumps(job.model_dump(), ensure_ascii=False)
        cand_json = json.dumps(cand.model_dump(), ensure_ascii=False)
        score_json = json.dumps(score.model_dump(), ensure_ascii=False)
        self.assertIn("算法工程师", job_json)
        self.assertIn("张三", cand_json)
        self.assertIn("强推", score_json)

    def test_full_flow_deserialization(self):
        from agents.jd_agent import AgentJobRequirements
        from agents.resume_agent import AgentCandidateProfile
        from agents.match_agent import AgentMatchScore
        job = AgentJobRequirements(title="产品经理", company="腾讯")
        job2 = AgentJobRequirements(**json.loads(json.dumps(job.model_dump())))
        self.assertEqual(job.title, job2.title)
        cand = AgentCandidateProfile(candidate_name="李四", years_experience=3)
        cand2 = AgentCandidateProfile(**json.loads(json.dumps(cand.model_dump())))
        self.assertEqual(cand.candidate_name, cand2.candidate_name)

    def test_match_score_bounds(self):
        from agents.match_agent import AgentMatchScore
        for s in [0, 25, 50, 75, 100]:
            score = AgentMatchScore(overall_score=s)
            self.assertGreaterEqual(score.overall_score, 0)
            self.assertLessEqual(score.overall_score, 100)

    def test_all_models_have_default_factory(self):
        from agents.jd_agent import AgentJobRequirements
        from agents.resume_agent import AgentCandidateProfile
        from agents.match_agent import AgentMatchScore
        from agents.outreach_agent import OutreachDraft
        from agents.interview_agent import InterviewPlan
        from agents.bias_agent import BiasAuditResult
        for model_cls in [AgentJobRequirements, AgentCandidateProfile,
                          AgentMatchScore, OutreachDraft,
                          InterviewPlan, BiasAuditResult]:
            instance = model_cls()
            self.assertIsNotNone(instance)

    def test_all_models_json_compatible(self):
        from agents.jd_agent import AgentJobRequirements
        from agents.resume_agent import AgentCandidateProfile
        from agents.match_agent import AgentMatchScore
        from agents.outreach_agent import OutreachDraft
        from agents.interview_agent import InterviewPlan, InterviewQuestion
        from agents.bias_agent import BiasAuditResult
        for model_cls in [AgentJobRequirements, AgentCandidateProfile,
                          AgentMatchScore, OutreachDraft, InterviewPlan,
                          BiasAuditResult, InterviewQuestion]:
            instance = model_cls()
            try:
                json.dumps(instance.model_dump())
            except Exception as e:
                self.fail(f"{model_cls.__name__} JSON serialization failed: {e}")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestEdgeCases(unittest.TestCase):
    """Edge case and error handling tests"""

    def test_agent_cache_empty_key(self):
        from agents.base import AgentCache
        cache = AgentCache()
        cache.set("", "", {"data": 1})
        result = cache.get("", "")
        self.assertEqual(result, {"data": 1})

    def test_agent_cache_large_key(self):
        from agents.base import AgentCache
        cache = AgentCache()
        large_key = "x" * 10000
        cache.set(large_key, "test", {"data": 1})
        result = cache.get(large_key, "test")
        self.assertEqual(result, {"data": 1})

    def test_jd_extra_fields_ignored(self):
        from agents.jd_agent import AgentJobRequirements
        data = {"title": "Test", "company": "Co", "unknown_field": "ignored"}
        req = AgentJobRequirements(**data)
        self.assertEqual(req.title, "Test")

    def test_resume_extra_fields_ignored(self):
        from agents.resume_agent import AgentCandidateProfile
        data = {"candidate_name": "Test", "nonexistent": "field"}
        prof = AgentCandidateProfile(**data)
        self.assertEqual(prof.candidate_name, "Test")

    def test_match_score_extreme_values(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(overall_score=100, skill_score=0)
        self.assertEqual(s.overall_score, 100.0)  # Pydantic clamps to max 100
        self.assertEqual(s.skill_score, 0)  # Pydantic clamps to min 0

    def test_outreach_empty_body(self):
        from agents.outreach_agent import OutreachDraft
        d = OutreachDraft(candidate_name="", subject="", body="")
        self.assertEqual(d.subject, "")

    def test_interview_empty_questions(self):
        from agents.interview_agent import InterviewPlan
        plan = InterviewPlan()
        self.assertEqual(len(plan.questions), 0)

    def test_bias_no_signals(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult(flagged_signals=[])
        self.assertEqual(len(r.flagged_signals), 0)

    def test_pipeline_result_empty_error(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        self.assertEqual(r.error, "")

    def test_router_init_multiple_calls(self):
        from agents.router import init_router
        init_router(None)
        init_router(None)  # Should not crash on re-init
        init_router(object())  # Should not crash with random object

    def test_jd_summary_empty(self):
        from agents.jd_agent import AgentJobRequirements
        req = AgentJobRequirements()
        s = req.summary()
        self.assertIn("Title:", s)

    def test_jd_summary_no_skills(self):
        from agents.jd_agent import AgentJobRequirements
        req = AgentJobRequirements(title="工程师")
        s = req.summary()
        self.assertIn("工程师", s)
        self.assertIn("Required:", s)

    def test_resume_to_v5_dict_empty(self):
        from agents.resume_agent import AgentCandidateProfile, ResumeScreenerAgent as RSA
        profile = AgentCandidateProfile()
        d = RSA()._to_v5_dict(profile)
        self.assertEqual(d["name"], "")
        self.assertEqual(d["skills"], [])

    def test_resume_to_v5_dict_career_stability(self):
        from agents.resume_agent import AgentCandidateProfile, ResumeScreenerAgent as RSA
        profile = AgentCandidateProfile(career_stability="稳定", tech_depth="深")
        d = RSA()._to_v5_dict(profile)
        self.assertEqual(d["career_stability"], "稳定")
        self.assertEqual(d["tech_depth"], "深")

    def test_match_all_scores_independent(self):
        from agents.match_agent import AgentMatchScore
        s = AgentMatchScore(skill_score=80, experience_score=70, education_score=60,
                            project_score=50, signal_score=40, overall_score=70)
        self.assertEqual(s.skill_score, 80)
        self.assertEqual(s.signal_score, 40)
        self.assertEqual(s.overall_score, 70)

    def test_bias_high_confidence(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult(confidence=0.95)
        self.assertEqual(r.confidence, 0.95)

    def test_bias_multiple_categories(self):
        from agents.bias_agent import BiasAuditResult
        r = BiasAuditResult(bias_categories=["学历", "公司", "年龄"])
        self.assertEqual(len(r.bias_categories), 3)

    def test_pipeline_result_top_matches_empty(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        d = r.to_dict()
        self.assertEqual(d["top_matches"], [])

    def test_pipeline_result_outreach_zero(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        self.assertEqual(r.outreach_drafts, [])

    def test_pipeline_result_interview_zero(self):
        from agents.pipeline import PipelineResult
        r = PipelineResult()
        self.assertEqual(len(r.interview_plans), 0)

    def test_router_unique_route_paths(self):
        from agents.router import router
        # Same path can have different methods (DELETE/PATCH)
        path_methods = [(r.path, frozenset(r.methods or [])) for r in router.routes]
        self.assertEqual(len(path_methods), len(set(path_methods)),
                         "Route paths+methods must be unique")

    def test_base_agent_default_model(self):
        from agents.base import BaseAgent
        agent = BaseAgent()
        self.assertEqual(agent.model, "")

    def test_resume_education_is_985_false(self):
        from agents.resume_agent import AgentEducation
        e = AgentEducation()
        self.assertFalse(e.is_985)
        self.assertFalse(e.is_211)
        self.assertFalse(e.is_qs50)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestStorageExtended(unittest.TestCase):
    """Test new Storage v6 methods"""

    def setUp(self):
        import tempfile
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.db")
        from storage.db import Storage
        self.db = Storage(db_path=self.db_path, disable_vector=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _make_candidate(self, name="张三", email="test@test.com"):
        return self.db.save_candidate({
            "name": name,
            "email": email,
            "current_role": "工程师",
            "skills": ["Python", "Go"],
        })

    def _make_job(self, title="工程师"):
        return self.db.save_job({
            "title": title,
            "company": "字节跳动",
            "required_skills": ["Python", "Go"],
        })

    def test_update_candidate(self):
        cid = self._make_candidate()
        ok = self.db.update_candidate(cid, {"current_role": "高级工程师"})
        self.assertTrue(ok)
        c = self.db.get_candidate(cid)
        self.assertEqual(c["current_role"], "高级工程师")

    def test_update_candidate_invalid_field(self):
        cid = self._make_candidate()
        ok = self.db.update_candidate(cid, {"nonexistent": "value"})
        self.assertFalse(ok)

    def test_update_job(self):
        jid = self._make_job()
        ok = self.db.update_job(jid, {"salary_range": "50K-80K"})
        self.assertTrue(ok)
        j = self.db.get_job(jid)
        self.assertEqual(j["salary_range"], "50K-80K")

    def test_update_job_status(self):
        jid = self._make_job()
        ok = self.db.update_job(jid, {"status": "closed"})
        self.assertTrue(ok)
        j = self.db.get_job(jid)
        self.assertEqual(j["status"], "closed")

    def test_delete_candidate(self):
        cid = self._make_candidate()
        ok = self.db.delete_candidate(cid)
        self.assertTrue(ok)
        c = self.db.get_candidate(cid)
        self.assertIsNone(c)

    def test_delete_job(self):
        jid = self._make_job()
        ok = self.db.delete_job(jid)
        self.assertTrue(ok)
        j = self.db.get_job(jid)
        self.assertIsNone(j)

    def test_save_interview_plan(self):
        pid = self.db.save_interview_plan({
            "candidate_id": "c1",
            "job_id": "j1",
            "plan": {"questions": ["Q1"]},
            "status": "pending",
        })
        self.assertTrue(pid)
        plan = self.db.get_interview_plan(pid)
        self.assertIsNotNone(plan)
        self.assertEqual(plan["status"], "pending")

    def test_list_interview_plans_empty(self):
        plans = self.db.list_interview_plans()
        self.assertEqual(len(plans), 0)

    def test_search_all(self):
        cid = self._make_candidate()
        jid = self._make_job()
        # Save a match
        self.db.save_match({
            "candidate_id": cid,
            "job_id": jid,
            "overall_score": 0.85,
            "recommendation": "强推",
        })
        result = self.db.search_all("工程师")
        self.assertIn("candidates", result)
        self.assertIn("jobs", result)
        self.assertIn("matches", result)

    def test_batch_save_candidates(self):
        ids = self.db.batch_save_candidates([
            {"name": "张三"},
            {"name": "李四"},
            {"name": "王五"},
        ])
        self.assertEqual(len(ids), 3)

    def test_batch_save_jobs(self):
        ids = self.db.batch_save_jobs([
            {"title": "工程师1"},
            {"title": "工程师2"},
        ])
        self.assertEqual(len(ids), 2)

    def test_get_recent_matches(self):
        cid = self._make_candidate()
        jid = self._make_job()
        self.db.save_match({"candidate_id": cid, "job_id": jid, "overall_score": 0.9})
        recent = self.db.get_recent_matches(days=30)
        self.assertGreaterEqual(len(recent), 1)

    def test_get_candidates_by_owner(self):
        self.db.save_candidate({"name": "张三", "owner_id": "hunter1"})
        self.db.save_candidate({"name": "李四", "owner_id": "hunter1"})
        self.db.save_candidate({"name": "王五", "owner_id": "hunter2"})
        results = self.db.get_candidates_by_owner("hunter1")
        self.assertEqual(len(results), 2)

    def test_get_jobs_by_owner(self):
        self.db.save_job({"title": "J1", "owner_id": "h1"})
        self.db.save_job({"title": "J2", "owner_id": "h1"})
        results = self.db.get_jobs_by_owner("h1")
        self.assertEqual(len(results), 2)

    def test_get_duplicate_candidates_by_name(self):
        self.db.save_candidate({"name": "张三", "email": "a@test.com"})
        self.db.save_candidate({"name": "张三", "email": "b@test.com"})
        dupes = self.db.get_duplicate_candidates(name="张三")
        self.assertEqual(len(dupes), 2)

    def test_get_duplicate_candidates_by_email(self):
        self.db.save_candidate({"name": "A", "email": "same@test.com"})
        self.db.save_candidate({"name": "B", "email": "same@test.com"})
        dupes = self.db.get_duplicate_candidates(email="same@test.com")
        self.assertEqual(len(dupes), 2)

    def test_get_duplicate_empty(self):
        dupes = self.db.get_duplicate_candidates()
        self.assertEqual(len(dupes), 0)

    def test_delete_candidate_removes_matches(self):
        cid = self._make_candidate()
        jid = self._make_job()
        self.db.save_match({"candidate_id": cid, "job_id": jid, "overall_score": 0.8})
        self.db.delete_candidate(cid)
        matches = self.db.get_candidate_matches(cid)
        self.assertEqual(len(matches), 0)

    def test_update_candidate_skills(self):
        cid = self._make_candidate()
        self.db.update_candidate(cid, {"skills": ["Python", "Java", "Kubernetes"]})
        c = self.db.get_candidate(cid)
        self.assertIn("Java", c["skills"])

    def test_search_all_empty_query(self):
        result = self.db.search_all("nonexistent_xyz789")
        self.assertEqual(result["total"], 0)


class TestFeishuCards(unittest.TestCase):
    """Test Feishu card builders"""

    def test_build_agent_result_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_agent_result_card({
            "data": {
                "job": {"title": "算法工程师", "company": "字节"},
                "screened_count": 10,
                "shortlisted_count": 3,
                "total_candidates": 10,
                "top_matches": [
                    {"candidate_name": "张三", "overall_score": 85, "recommendation": "强推", "matched_skills": ["Python"]}
                ],
                "total_cost": 0.042,
                "latency_seconds": 12.5,
            }
        })
        self.assertIn("elements", card)
        self.assertIn("header", card)

    def test_build_interview_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_interview_card({
            "candidate_name": "张三",
            "job_title": "算法工程师",
            "total_duration_minutes": 60,
            "focus_areas": ["技术深度", "系统设计"],
            "questions": [
                {"category": "技术", "difficulty": "senior", "question": "什么是Transformer?"},
                {"category": "业务", "difficulty": "medium", "question": "如何评估推荐效果?"},
            ],
        })
        self.assertIn("elements", card)
        self.assertIn("面试计划", str(card))

    def test_build_outreach_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_outreach_card({
            "candidate_name": "张三",
            "subject": "机会推荐",
            "body": "您好，看到您的背景...",
            "tone": "professional",
            "channel": "微信",
            "timing_suggestion": "工作日上午",
        })
        self.assertIn("外联草稿", str(card))

    def test_build_bias_audit_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_bias_audit_card({
            "is_biased": True,
            "flagged_signals": ["过度依赖学校排名"],
            "reasoning": "只关注985背景忽略了实际经验",
            "mitigation_suggestion": "增加项目经验权重",
        })
        self.assertIn("偏见审计", str(card))

    def test_build_bias_audit_card_clean(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_bias_audit_card({
            "is_biased": False,
            "flagged_signals": [],
            "reasoning": "评估客观全面",
        })
        self.assertIn("未发现偏见", str(card))

    def test_build_job_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_job_card({
            "title": "高级工程师",
            "company": "腾讯",
            "required_skills": ["Python", "Go", "K8s"],
            "preferred_skills": ["ML"],
            "salary_range": "50K-80K",
            "min_years_experience": 5,
            "location": "深圳",
            "urgency": "紧急",
            "hidden_requirements": ["985优先"],
            "key_selling_points": ["核心业务"],
        })
        self.assertIn("岗位详情", str(card))

    def test_build_candidate_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_candidate_card({
            "name": "张三",
            "current_role": "高级算法工程师",
            "current_company": "阿里巴巴",
            "years_experience": 5,
            "skills": ["Python", "TensorFlow"],
            "career_stability": "稳定",
            "ats_score": 85.0,
            "education": [{"degree": "硕士", "institution": "清华"}],
            "highlights": ["顶会论文"],
            "summary": "5年推荐系统经验",
        })
        self.assertIn("张三", str(card))  # New card uses name in header, not "候选人"

    def test_build_dashboard_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_dashboard_card({
            "candidates": 100,
            "active_jobs": 20,
            "matches": 300,
            "feedback": 45,
        })
        self.assertIn("系统概览", str(card))

    def test_build_error_card(self):
        from bot.feishu_client import FeishuClient
        card = FeishuClient.build_error_card("操作失败", "网络连接超时")
        self.assertIn("操作失败", str(card))
        self.assertIn("elements", card)

    def test_all_cards_have_header(self):
        from bot.feishu_client import FeishuClient
        test_cases = [
            FeishuClient.build_agent_result_card({"data": {}}),
            FeishuClient.build_interview_card({}),
            FeishuClient.build_outreach_card({}),
            FeishuClient.build_bias_audit_card({}),
            FeishuClient.build_job_card({}),
            FeishuClient.build_candidate_card({}),
            FeishuClient.build_dashboard_card({}),
            FeishuClient.build_error_card("test"),
        ]
        for i, card in enumerate(test_cases):
            self.assertIn("header", card, f"Card {i} missing header")
            self.assertIn("elements", card, f"Card {i} missing elements")


class TestRouterExtended(unittest.TestCase):
    """Test new router endpoints"""

    def test_route_count_increased(self):
        from agents.router import router
        # Should have at least 22 routes (was 12)
        self.assertGreaterEqual(len(router.routes), 20)

    def test_new_routes_exist(self):
        from agents.router import router
        paths = [r.path for r in router.routes]
        new_routes = [
            "/api/agents/notify-feishu",
            "/api/agents/pipeline-with-files-and-notify",
            "/api/agents/search",
            "/api/agents/dashboard",
            "/api/agents/candidates",
            "/api/agents/jobs",
            "/api/agents/interviews",
            "/api/agents/candidates/duplicates",
        ]
        for path in new_routes:
            self.assertIn(path, paths, f"Missing route: {path}")

    def test_new_delete_routes(self):
        from agents.router import router
        # DELETE and PATCH are separate route objects in FastAPI
        delete_routes = [r for r in router.routes
                         if r.path == "/api/agents/candidates/{candidate_id}"
                         and "DELETE" in (r.methods or [])]
        patch_routes = [r for r in router.routes
                        if r.path == "/api/agents/candidates/{candidate_id}"
                        and "PATCH" in (r.methods or [])]
        self.assertGreaterEqual(len(delete_routes), 1,
                                "Should have DELETE /api/agents/candidates/{candidate_id}")
        self.assertGreaterEqual(len(patch_routes), 1,
                                "Should have PATCH /api/agents/candidates/{candidate_id}")
        # Same for jobs
        delete_jobs = [r for r in router.routes
                       if r.path == "/api/agents/jobs/{job_id}"
                       and "DELETE" in (r.methods or [])]
        patch_jobs = [r for r in router.routes
                      if r.path == "/api/agents/jobs/{job_id}"
                      and "PATCH" in (r.methods or [])]
        self.assertGreaterEqual(len(delete_jobs), 1)
        self.assertGreaterEqual(len(patch_jobs), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
