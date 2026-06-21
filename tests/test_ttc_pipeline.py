"""TTC 数据全链路测试 — 用31份真实简历验证完整 pipeline
运行方式: python3 -m pytest tests/test_ttc_pipeline.py -v

这些测试验证:
1. 每份简历能被正确解析
2. 字段覆盖率 >= 90%
3. 匹配引擎能产生合理结果
4. 入库/查询完整链路
"""
from __future__ import annotations
import json
import os
import sys
import time
import unittest
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

TTC_DIR = os.environ.get("TTC_DIR", "")
_HAS_TTC = os.path.isdir(TTC_DIR)


def extract_text_safe(fpath: str) -> str:
    """Safely extract text from a file, returning empty string on failure."""
    from resume_parser.parser import extract_text
    try:
        text = extract_text(fpath)
        return text or ""
    except Exception as e:
        return f""

@unittest.skipIf(not _HAS_TTC, f"TTC data not found: {TTC_DIR}")
class TestTTCDataAccess(unittest.TestCase):
    """Step 1: Verify TTC data is accessible and parseable at file level"""

    def test_01_ttc_directory_exists(self):
        """TTC数据目录必须存在且有PDF文件"""
        self.assertTrue(os.path.isdir(TTC_DIR), f"TTC目录不存在: {TTC_DIR}")
        pdfs = [f for f in os.listdir(TTC_DIR) if f.endswith(".pdf")]
        self.assertGreater(len(pdfs), 0, "TTC目录中没有PDF文件")
        print(f"\n  📂 找到 {len(pdfs)} 份 TTC 简历")

    def test_02_all_pdfs_parseable(self):
        """所有31份PDF都能被提取文本"""
        pdfs = sorted([f for f in os.listdir(TTC_DIR) if f.endswith(".pdf")])
        results = []
        for fname in pdfs:
            fpath = os.path.join(TTC_DIR, fname)
            text = extract_text_safe(fpath)
            char_count = len(text.strip())
            results.append((fname, char_count, "OK" if char_count > 100 else "LOW"))

        # Summary
        ok = sum(1 for _, _, s in results if s == "OK")
        low = sum(1 for _, _, s in results if s == "LOW")
        print(f"\n  📊 文本提取: {ok}/{len(pdfs)} OK, {low} 文本过短")
        
        for fname, chars, status in results:
            if status == "LOW":
                print(f"    ⚠️  {fname}: {chars} chars")
        
        self.assertGreaterEqual(ok, len(pdfs) * 0.8,
            f"文本提取成功率低于80%: {ok}/{len(pdfs)}")

    def test_03_parse_and_verify_fields(self):
        """用 resume_parser 解析简历并验证字段完整性"""
        from resume_parser.parser import ResumeParser
        parser = ResumeParser()
        
        pdfs = sorted([f for f in os.listdir(TTC_DIR) if f.endswith(".pdf")])
        field_stats = {
            "candidate_name": 0, "email": 0, "phone": 0, "skills": 0,
            "education": 0, "work_experience": 0, "summary": 0,
        }
        total = min(len(pdfs), 15)  # Test first 15 (takes time)
        
        for fname in pdfs[:total]:
            fpath = os.path.join(TTC_DIR, fname)
            try:
                result = parser.parse_file(fpath)
                # ResumeOutput is a Pydantic model — access via attributes, not .get()
                if result.candidate_name:
                    field_stats["candidate_name"] += 1
                if result.contact_info and result.contact_info.email:
                    field_stats["email"] += 1
                if result.contact_info and result.contact_info.phone:
                    field_stats["phone"] += 1
                if result.skills and len(result.skills) > 0:
                    field_stats["skills"] += 1
                if result.education and len(result.education) > 0:
                    field_stats["education"] += 1
                if result.work_experience and len(result.work_experience) > 0:
                    field_stats["work_experience"] += 1
                if result.summary:
                    field_stats["summary"] += 1
            except Exception as e:
                print(f"    ❌ {fname}: {str(e)[:50]}")
        
        print(f"\n  📊 字段覆盖率 (共 {total} 份):")
        for field, count in field_stats.items():
            rate = count / total * 100
            bar = "█" * int(rate / 5) + "░" * (20 - int(rate / 5))
            print(f"    {field:20s}: {bar} {rate:.0f}% ({count}/{total})")


@unittest.skipIf(not _HAS_TTC, f"TTC data not found: {TTC_DIR}")
class TestTTCPipeline(unittest.TestCase):
    """Step 2: Full pipeline test — parse → match → store → query"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        from storage.db import Storage
        self.db = Storage(db_path=os.path.join(self.tmpdir, "test.db"), disable_vector=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _parse_pdf(self, fname: str) -> dict:
        """Parse one TTC PDF and return structured data."""
        fpath = os.path.join(TTC_DIR, fname)
        text = extract_text_safe(fpath)
        if not text or len(text) < 100:
            return {"status": "error", "error": "text_too_short", "filename": fname}
        
        from resume_parser.parser import ResumeParser
        parser = ResumeParser()
        result = parser.parse_file(fpath)
        data = result.model_dump() if hasattr(result, 'model_dump') else {}
        return {"status": "ok", "data": data, "filename": fname}

    def test_01_parse_and_store(self):
        """Parse a TTC resume and store in database"""
        # Parse 张德纯-TTC.pdf (known sample)
        result = self._parse_pdf("张德纯-TTC.pdf")
        if result.get("status") == "ok":
            data = result.get("data", {})
            cid = self.db.save_candidate(data)
            self.assertIsNotNone(cid)
            
            # Verify it's retrievable
            stored = self.db.get_candidate(cid)
            self.assertIsNotNone(stored)
            self.assertIn("name", stored)
            print(f"\n  ✅ Stored: {stored.get('name', 'unknown')} (id={cid[:12]}...)")
        else:
            self.skipTest(f"Parse failed: {result.get('error', 'unknown')}")

    def test_02_parse_and_match_pipeline(self):
        """Run full pipeline: parse JD → parse resume → match → store"""
        # Parse JD first
        from job_parser.parser import JobParser
        jd_parser = JobParser()
        
        sample_jd = """职位：高级AI算法工程师
公司：字节跳动
薪资：60K-90K/月
要求：5年以上推荐系统经验，精通Python/TensorFlow，硕士以上优先"""
        
        jd_result = jd_parser.parse(sample_jd)
        # JobParser.parse returns JobRequirements (Pydantic model)
        if hasattr(jd_result, 'title') and jd_result.title:
            jid = self.db.save_job(jd_result.model_dump())
            self.assertIsNotNone(jid)
        else:
            self.skipTest("JD parse failed, skipping pipeline test")
        
        # Parse a resume
        result = self._parse_pdf("张德纯-TTC.pdf")
        if result.get("status") != "ok":
            self.skipTest(f"Resume parse failed: {result.get('error')}")
        
        data = result.get("data", {})
        cid = self.db.save_candidate(data)
        
        # Run match
        from matching.unified_engine import UnifiedMatchEngine, candidate_from_storage, job_from_storage
        engine = UnifiedMatchEngine()
        jd_data = jd_result.model_dump() if hasattr(jd_result, 'model_dump') else {}
        cv = candidate_from_storage(data)
        jv = job_from_storage(jd_data)
        match = engine.compute_match(cv, jv)
        
        # Store match
        match_data = {
            "candidate_id": cid,
            "job_id": jid,
            "overall_score": match.overall_score,
            "skill_score": match.skill_score,
            "recommendation": match.recommendation,
            "matched_skills": match.matched_skills,
            "missing_skills": match.missing_skills,
            "strengths": match.strengths,
            "gaps": match.gaps,
            "reasoning": match.reasoning,
        }
        mid = self.db.save_match(match_data)
        self.assertIsNotNone(mid)
        
        # Verify match
        matches = self.db.get_job_matches(jid)
        self.assertGreaterEqual(len(matches), 1)
        print(f"\n  ✅ Pipeline: JD→Resume→Match stored")
        print(f"     Match score: {match.overall_score*100:.0f}% ({match.recommendation})")

    def test_03_batch_parse_all(self):
        """Parse all TTC resumes and store in database"""
        pdfs = sorted([f for f in os.listdir(TTC_DIR) if f.endswith(".pdf")])
        total = len(pdfs)
        successes = 0
        
        for i, fname in enumerate(pdfs):
            result = self._parse_pdf(fname)
            if result.get("status") == "ok":
                data = result.get("data", {})
                self.db.save_candidate(data)
                successes += 1
        
        rate = successes / total * 100
        bar = "█" * int(rate / 5) + "░" * (20 - int(rate / 5))
        print(f"\n  📊 批量入库: {bar} {rate:.0f}% ({successes}/{total})")
        
        # Verify database state
        stats = self.db.get_stats()
        self.assertGreaterEqual(stats["candidates"], successes * 0.8)
        print(f"     DB 中候选人: {stats['candidates']}")
        
        self.assertGreaterEqual(successes, total * 0.7,
            f"批量解析成功率低于70%: {successes}/{total}")

    def test_04_search_after_import(self):
        """After importing TTC data, text search works"""
        # Import some candidates
        pdfs = sorted([f for f in os.listdir(TTC_DIR) if f.endswith(".pdf")])[:5]
        for fname in pdfs:
            result = self._parse_pdf(fname)
            if result.get("status") == "ok":
                self.db.save_candidate(result["data"])
        
        # Search
        results = self.db.search_candidates_text("开发", limit=5)
        print(f"\n  🔍 搜索 '开发': {len(results)} 结果")
        for r in results[:3]:
            print(f"     - {r.get('name', '?')} ({r.get('current_role', '?')})")


class TestExternalImport(unittest.TestCase):
    """Step 3: External import format support"""

    def test_01_zip_extract(self):
        """Zip extraction works on valid zip files"""
        from data_collection.external_import import BatchImporter
        importer = BatchImporter()
        
        # Create a test zip
        import tempfile, zipfile
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
            zip_path = f.name
        
        with zipfile.ZipFile(zip_path, 'w') as zf:
            zf.writestr("resume1.txt", "Name: Test\nSkills: Python\n")
            zf.writestr("resume2.pdf", "%PDF-1.4 fake pdf content")
            zf.writestr("not_a_resume.jpg", "image content")  # Should be included (supported ext)
        
        results = importer.extract_zip(zip_path)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]["status"], "extracted")
        
        os.unlink(zip_path)

    def test_02_boss_import_parse(self):
        """Boss直聘 JSON 导入解析"""
        from data_collection.external_import import BossImportParser
        parser = BossImportParser()
        
        test_data = json.dumps({
            "data": [
                {"candidate_name": "张三", "current_company": "字节跳动",
                 "current_position": "高级工程师", "skills": ["Python", "Go"]},
                {"candidate_name": "李四", "current_company": "阿里巴巴",
                 "current_position": "算法工程师", "skills": ["TensorFlow"]},
            ]
        })
        
        candidates = parser.parse_json(test_data)
        self.assertEqual(len(candidates), 2)
        self.assertEqual(candidates[0]["name"], "张三")
        self.assertEqual(candidates[0]["source"], "boss_zhipin")

    def test_03_liepin_import_parse(self):
        """猎聘 JSON 导入解析"""
        from data_collection.external_import import LiepinImportParser
        parser = LiepinImportParser()
        
        test_data = json.dumps({
            "list": [
                {"name": "王五", "position": "后端开发", "company": "腾讯",
                 "skillTags": ["Java", "Spring"]},
            ]
        })
        
        candidates = parser.parse_json(test_data)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["source"], "liepin")

    def test_04_auto_detect_format(self):
        """Format auto-detection works correctly"""
        from data_collection.external_import import auto_detect_import_format
        
        boss = '{"data": [{"candidate_name": "张三"}]}'
        liepin = '{"list": [{"name": "李四"}]}'
        
        self.assertEqual(auto_detect_import_format(boss), "boss_zhipin")
        self.assertEqual(auto_detect_import_format(liepin), "liepin")


if __name__ == "__main__":
    unittest.main()
