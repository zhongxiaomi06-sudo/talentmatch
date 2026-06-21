#!/usr/bin/env python3
"""
Core system tests - run against the live API at 127.0.0.1:8878
Usage: python3 tests/test_core.py
"""
from __future__ import annotations
import json
import os
import sys
import urllib.request
import urllib.error
import io

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8878")
PASS = 0
FAIL = 0
SKIP = 0


def test(name: str, condition: bool, detail: str = ""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  ✅ {name}")
    else:
        FAIL += 1
        print(f"  ❌ {name}: {detail}")


def http_get(path: str) -> dict:
    url = f"{API_BASE}{path}"
    try:
        resp = urllib.request.urlopen(url, timeout=15)
        return json.loads(resp.read().decode())
    except Exception as e:
        return {"_error": str(e)}


def http_post_json(path: str, data: dict) -> dict:
    url = f"{API_BASE}{path}"
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return json.loads(resp.read().decode())
    except Exception as e:
        return {"_error": str(e)}


def http_post_file(path: str, filepath: str) -> dict:
    import io
    boundary = "----TestBoundary"
    with open(filepath, "rb") as f:
        file_data = f.read()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{os.path.basename(filepath)}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + file_data + f"\r\n--{boundary}--\r\n".encode()
    url = f"{API_BASE}{path}"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        resp = urllib.request.urlopen(req, timeout=30)
        return json.loads(resp.read().decode())
    except Exception as e:
        return {"_error": str(e)}


def suite_health():
    print("\n=== Health Check ===")
    result = http_get("/health")
    test("API reachable", "_error" not in result)
    test("Status ok", result.get("status") == "ok", str(result))
    test("Version exists", bool(result.get("version")))
    stats = result.get("stats", {})
    test("Stats object present", isinstance(stats, dict))


def suite_resume_parse():
    print("\n=== Resume Parsing ===")
    # Use a test txt resume
    txt_path = "/tmp/test_resume.txt"
    if not os.path.exists(txt_path):
        print("  ⏭️  Skip: test resume not found")
        return

    result = http_post_file("/api/parse", txt_path)
    if "_error" in result:
        test("Parse API reachable", False, result["_error"])
        return

    test("Parse succeeded", "id" in result, str(result.get("_error", "")))
    test("Name extracted", bool(result.get("name") or result.get("candidate_name") or result.get("current_role")),
         f"current_role={result.get('current_role','')}")
    test("Skills extracted", len(result.get("skills", [])) > 0,
         f"got {len(result.get('skills',[]))} skills")
    test("Education extracted", len(result.get("education", [])) > 0,
         str(result.get("education", [])))
    test("Work experience extracted", len(result.get("work_experience", [])) > 0)

    stability = result.get("career_stability", "")
    test("Career stability detected", stability in ("稳定", "一般", "频繁跳槽"), f"got '{stability}'")
    test("ATS score computed", result.get("ats_score", 0) > 0, f"ats={result.get('ats_score',0)}")


def suite_candidates():
    print("\n=== Candidates API ===")
    result = http_get("/api/candidates?limit=5")
    if "_error" in result:
        test("Candidates API reachable", False, result["_error"])
        return

    candidates = result if isinstance(result, list) else []
    test("Returns list", isinstance(candidates, list))
    test("Has data", len(candidates) > 0, f"got {len(candidates)} candidates")

    if candidates:
        c = candidates[0]
        test("Has ID", bool(c.get("id")))
        test("Has role or name", bool(c.get("current_role") or c.get("name")),
             f"role={c.get('current_role','')}")

        # Test single candidate fetch
        cid = c["id"]
        single = http_get(f"/api/candidates/{cid}")
        test("Single fetch works", single.get("id") == cid, str(single.get("_error", "")))


def suite_search():
    print("\n=== Vector Search ===")
    result = http_get("/api/candidates/search/AI")
    if "_error" in result:
        test("Search API reachable", False, result["_error"])
        return

    results = result if isinstance(result, list) else []
    test("Search returns list", isinstance(results, list))
    if results:
        test("Search has results", len(results) > 0, f"found {len(results)}")
        test("Has relevance score", results[0].get("_relevance") is not None,
             f"relevance={results[0].get('_relevance')}")


def suite_jobs():
    print("\n=== Jobs API ===")
    # Create a job
    job_data = {
        "title": "测试岗位-AI产品经理",
        "company": "某知名猎头公司",
        "required_skills": ["Python", "LLM", "产品设计"],
        "preferred_skills": ["FastAPI", "ChromaDB"],
        "min_years_experience": 2,
        "industry": "HR Tech"
    }
    result = http_post_json("/api/jobs", job_data)
    test("Job created", result.get("status") == "ok", str(result.get("_error", "")))

    # List jobs
    jobs = http_get("/api/jobs")
    test("Jobs list returns", isinstance(jobs, list) if isinstance(jobs, list) else False)
    if isinstance(jobs, list):
        test("Jobs list non-empty", len(jobs) > 0, f"found {len(jobs)}")


def suite_match():
    print("\n=== Matching ===")
    jd = "招聘AI产品经理，要求Python、LLM、产品设计经验，2年以上工作经验"
    try:
        url = f"{API_BASE}/api/match"
        body = urllib.parse.urlencode({"jd_text": jd}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read().decode())
        test("Match API reachable", True)
        matches = result.get("matches", [])
        test("Match returns list", isinstance(matches, list))
        if matches:
            m = matches[0]
            test("Match has score", m.get("overall_score", 0) > 0, f"score={m.get('overall_score',0)}")
            test("Match has recommendation", bool(m.get("recommendation")),
                 f"rec={m.get('recommendation','')}")
            test("Match has strengths", len(m.get("strengths", [])) > 0)
    except Exception as e:
        test("Match API reachable", False, str(e))


def suite_stats():
    print("\n=== Stats ===")
    result = http_get("/api/stats")
    if "_error" in result:
        test("Stats API reachable", False, result["_error"])
        return
    test("Stats has candidates", "candidates" in result)
    test("Stats has jobs", "active_jobs" in result)
    test("Stats has matches", "matches" in result)


if __name__ == "__main__":
    print(f"🔬 Test Suite — API: {API_BASE}")
    print("=" * 50)

    suite_health()
    suite_resume_parse()
    suite_candidates()
    suite_search()
    suite_jobs()
    suite_match()
    suite_stats()

    print(f"\n{'='*50}")
    print(f"✅ Pass: {PASS}  ❌ Fail: {FAIL}")
    sys.exit(1 if FAIL > 0 else 0)
