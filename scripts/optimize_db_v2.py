#!/usr/bin/env python3
"""Database optimization v2 — FTS + views + compound indexes"""
import sqlite3, sys

DB = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("DB_PATH", os.environ.get("DEPLOY_PATH", "/opt/talentmatch") + "/data/sqlite/recruit.db")

sql = """
-- 猎头系统数据库优化脚本

-- 1. 创建全文搜索虚拟表 (FTS5)
-- 候选人全文搜索
CREATE VIRTUAL TABLE IF NOT EXISTS candidates_fts USING fts5(
    name, current_role, current_company, summary, skills,
    content='candidates', content_rowid='rowid'
);

-- 职位全文搜索
CREATE VIRTUAL TABLE IF NOT EXISTS jobs_fts USING fts5(
    title, company, description, required_skills,
    content='jobs', content_rowid='rowid'
);

-- 2. 填充 FTS 索引
INSERT OR IGNORE INTO candidates_fts(name, current_role, current_company, summary, skills)
SELECT name, current_role, current_company, summary, skills
FROM candidates;

INSERT OR IGNORE INTO jobs_fts
SELECT title, company, description, required_skills
FROM jobs;

-- 3. 创建触发器保持 FTS 同步
CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_insert
AFTER INSERT ON candidates
BEGIN
    INSERT INTO candidates_fts(name, current_role, current_company, summary, skills)
    VALUES (new.name, new.current_role, new.current_company, new.summary, new.skills);
END;

CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_delete
AFTER DELETE ON candidates
BEGIN
    INSERT INTO candidates_fts(candidates_fts, rowid, name, current_role, current_company, summary, skills)
    VALUES ('delete', old.name, old.current_role, old.current_company, old.summary, old.skills);
END;

CREATE TRIGGER IF NOT EXISTS trg_candidates_fts_update
AFTER UPDATE ON candidates
BEGIN
    INSERT INTO candidates_fts(candidates_fts, rowid, name, current_role, current_company, summary, skills)
    VALUES ('delete', old.name, old.current_role, old.current_company, old.summary, old.skills);
    INSERT INTO candidates_fts(name, current_role, current_company, summary, skills)
    VALUES (new.name, new.current_role, new.current_company, new.summary, new.skills);
END;

CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_insert
AFTER INSERT ON jobs
BEGIN
    INSERT INTO jobs_fts(title, company, description, required_skills)
    VALUES (new.rowid, new.title, new.company, new.description, new.required_skills);
END;

CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_delete
AFTER DELETE ON jobs
BEGIN
    INSERT INTO jobs_fts(jobs_fts, title, company, description, required_skills)
    VALUES ('delete', old.rowid, old.title, old.company, old.description, old.required_skills);
END;

CREATE TRIGGER IF NOT EXISTS trg_jobs_fts_update
AFTER UPDATE ON jobs
BEGIN
    INSERT INTO jobs_fts(jobs_fts, title, company, description, required_skills)
    VALUES ('delete', old.rowid, old.title, old.company, old.description, old.required_skills);
    INSERT INTO jobs_fts(title, company, description, required_skills)
    VALUES (new.rowid, new.title, new.company, new.description, new.required_skills);
END;

-- 4. 添加复合索引加速常见查询
CREATE INDEX IF NOT EXISTS idx_candidates_role_company ON candidates(current_role, current_company);
CREATE INDEX IF NOT EXISTS idx_candidates_ats_score ON candidates(ats_score);
CREATE INDEX IF NOT EXISTS idx_jobs_status_urgency ON jobs(status, urgency);
CREATE INDEX IF NOT EXISTS idx_matches_score_desc ON matches(overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_matches_candidate_job ON matches(candidate_id, job_id);
CREATE INDEX IF NOT EXISTS idx_feedback_entity ON feedback(entity_type, entity_id);

-- 5. 创建视图
DROP VIEW IF EXISTS v_candidate_summary;
CREATE VIEW v_candidate_summary AS
SELECT 
    id, name, current_role, current_company, 
    years_experience, ats_score,
    salary_expected, role_level,
    created_at
FROM candidates
ORDER BY created_at DESC;

DROP VIEW IF EXISTS v_job_summary;
CREATE VIEW v_job_summary AS
SELECT 
    id, title, company, location, salary_range,
    status, urgency, industry,
    created_at
FROM jobs
ORDER BY created_at DESC;

DROP VIEW IF EXISTS v_match_leaderboard;
CREATE VIEW v_match_leaderboard AS
SELECT 
    m.id as match_id,
    m.candidate_name, m.job_title, m.company,
    m.overall_score, m.skill_score, m.experience_score,
    m.recommendation,
    m.created_at
FROM matches m
WHERE m.overall_score > 0
ORDER BY m.overall_score DESC;

-- 6. ANALYZE 更新统计信息
ANALYZE;

-- 验证
SELECT 'FTS tables created' as result;
SELECT COUNT(*) as fts_candidates FROM candidates_fts;
SELECT COUNT(*) as fts_jobs FROM jobs_fts;
"""

conn = sqlite3.connect(DB)
conn.executescript(sql)
conn.close()
print("\n✅ 数据库优化完成 (FTS + 复合索引 + 视图)")
