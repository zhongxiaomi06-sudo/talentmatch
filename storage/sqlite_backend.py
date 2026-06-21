"""SQLite storage backend — implements StorageBackend protocol"""
from __future__ import annotations
import json
import os
import sqlite3
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from loguru import logger
from .base import StorageBackend


class SqliteBackend(StorageBackend):
    """SQLite implementation — production-ready for single-server, WAL mode"""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.environ.get("DB_PATH", "/opt/recruit-bot/data/sqlite/recruit.db")
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    # ── Connection ──────────────────────────────────────

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_db(self):
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS candidates (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL DEFAULT '',
                email TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                current_role TEXT DEFAULT '',
                current_company TEXT DEFAULT '',
                years_experience INTEGER DEFAULT 0,
                skills TEXT DEFAULT '[]',
                skills_classified TEXT DEFAULT '{}',
                education TEXT DEFAULT '[]',
                work_experience TEXT DEFAULT '[]',
                projects TEXT DEFAULT '[]',
                summary TEXT DEFAULT '',
                highlights TEXT DEFAULT '[]',
                career_stability TEXT DEFAULT '',
                tech_depth TEXT DEFAULT '',
                industry_tags TEXT DEFAULT '[]',
                role_level TEXT DEFAULT '',
                ats_score REAL DEFAULT 0.0,
                salary_current TEXT DEFAULT '',
                salary_expected TEXT DEFAULT '',
                source_file TEXT DEFAULT '',
                raw_text TEXT DEFAULT '',
                owner_id TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                company TEXT DEFAULT '',
                department TEXT DEFAULT '',
                location TEXT DEFAULT '',
                employment_type TEXT DEFAULT '',
                description TEXT DEFAULT '',
                required_skills TEXT DEFAULT '[]',
                preferred_skills TEXT DEFAULT '[]',
                min_years_experience INTEGER DEFAULT 0,
                max_years_experience INTEGER,
                education TEXT DEFAULT '',
                salary_range TEXT DEFAULT '',
                industry TEXT DEFAULT '',
                urgency TEXT DEFAULT '中',
                status TEXT DEFAULT 'active',
                owner_id TEXT DEFAULT '',
                source_url TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS matches (
                id TEXT PRIMARY KEY,
                job_id TEXT DEFAULT '',
                candidate_id TEXT DEFAULT '',
                overall_score REAL DEFAULT 0.0,
                skill_score REAL DEFAULT 0.0,
                experience_score REAL DEFAULT 0.0,
                education_score REAL DEFAULT 0.0,
                project_score REAL DEFAULT 0.0,
                signal_score REAL DEFAULT 0.0,
                matched_skills TEXT DEFAULT '[]',
                missing_skills TEXT DEFAULT '[]',
                strengths TEXT DEFAULT '[]',
                gaps TEXT DEFAULT '[]',
                reasoning TEXT DEFAULT '',
                recommendation TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS feedback (
                id TEXT PRIMARY KEY,
                entity_type TEXT DEFAULT '',
                entity_id TEXT DEFAULT '',
                feedback_type TEXT DEFAULT '',
                feedback_text TEXT DEFAULT '',
                reason_tags TEXT DEFAULT '[]',
                user_id TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS interview_plans (
                id TEXT PRIMARY KEY,
                candidate_id TEXT DEFAULT '',
                candidate_name TEXT DEFAULT '',
                job_id TEXT DEFAULT '',
                job_title TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                interviewer TEXT DEFAULT '',
                interview_date TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                feedback TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS tracking (
                id TEXT PRIMARY KEY,
                entity_type TEXT DEFAULT '',
                entity_id TEXT DEFAULT '',
                event_type TEXT DEFAULT '',
                user_id TEXT DEFAULT '',
                detail TEXT DEFAULT '{}',
                duration_seconds REAL DEFAULT 0.0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            -- FTS5
            CREATE VIRTUAL TABLE IF NOT EXISTS candidates_fts USING fts5(
                name, current_role, current_company, skills, summary, raw_text, content='candidates', content_rowid='rowid'
            );
            -- Indexes
            CREATE INDEX IF NOT EXISTS idx_candidates_name ON candidates(name);
            CREATE INDEX IF NOT EXISTS idx_candidates_company ON candidates(current_company);
            CREATE INDEX IF NOT EXISTS idx_candidates_created ON candidates(created_at);
            CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
            CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at);
            CREATE INDEX IF NOT EXISTS idx_matches_job ON matches(job_id);
            CREATE INDEX IF NOT EXISTS idx_matches_candidate ON matches(candidate_id);
            CREATE INDEX IF NOT EXISTS idx_tracking_event ON tracking(entity_type, entity_id);
        """)
        conn.commit()
        conn.close()
        logger.info(f"SQLite backend ready: {self.db_path}")

    # ── Row helper ──

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        d = dict(row)
        for key, val in d.items():
            if isinstance(val, str) and val.startswith(("[", "{")):
                try:
                    d[key] = json.loads(val)
                except (json.JSONDecodeError, ValueError):
                    pass
        return d

    # ══════════════════════════════════════════════════════
    # Candidates
    # ══════════════════════════════════════════════════════

    def save_candidate(self, data: dict) -> str:
        cid = data.get("id") or str(uuid.uuid4())
        data["id"] = cid
        data["updated_at"] = datetime.now().isoformat()

        for field in ("skills", "education", "work_experience", "projects", "highlights", 
                        "industry_tags", "tags", "contact_notes", "career_stability", "tech_depth"):
            if isinstance(data.get(field), (list, dict)):
                data[field] = json.dumps(data[field], ensure_ascii=False)
        for field in ("skills_classified",):
            if isinstance(data.get(field), (list, dict)):
                data[field] = json.dumps(data[field], ensure_ascii=False)

        salary = data.pop("salary_signal", {})
        if isinstance(salary, dict):
            data.setdefault("salary_current", salary.get("current", ""))
            data.setdefault("salary_expected", salary.get("expected", ""))

        valid_cols = {
            "id", "name", "email", "phone", "current_role", "current_company",
            "years_experience", "skills", "skills_classified", "education",
            "work_experience", "projects", "summary", "highlights",
            "career_stability", "tech_depth", "industry_tags", "role_level",
            "role_type", "ats_score", "salary_current", "salary_expected", "source_file",
            "raw_text", "owner_id", "source", "implicit_score",
            "location", "company_tier", "tags", "contact_notes",
            "last_contacted_at", "salary_expectation_low", "salary_expectation_high",
            "created_at", "updated_at",
        }
        data = {k: v for k, v in data.items() if k in valid_cols}

        conn = self._get_conn()
        existing = conn.execute("SELECT id FROM candidates WHERE id=?", (cid,)).fetchone()
        if existing:
            sets = ", ".join(f"{k}=?" for k in data if k != "id")
            vals = [data[k] for k in data if k != "id"]
            conn.execute(f"UPDATE candidates SET {sets} WHERE id=?", vals + [cid])
        else:
            data.setdefault("created_at", datetime.now().isoformat())
            data.setdefault("owner_id", "")  # will be set by API if user authed
        
        # ── 自动行业分类 ──
        if not data.get("industry_tags") or data["industry_tags"] in ("[]", "", "未分类"):
            try:
                from matching.industry_classifier import enrich_with_llm
                skills_raw = data.get("skills", "[]")
                if isinstance(skills_raw, str):
                    import json as _json
                    skills = _json.loads(skills_raw) if skills_raw.startswith("[") else []
                else:
                    skills = skills_raw or []
                tags = enrich_with_llm(
                    current_company=data.get("current_company", ""),
                    current_role=data.get("current_role", ""),
                    skills=skills,
                    summary=data.get("summary", ""),
                )
                if tags:
                    data["industry_tags"] = json.dumps(tags, ensure_ascii=False)
            except ImportError:
                pass  # classifier not available
        
        # ── Baseline ATS score ──
        if not data.get("ats_score") or data["ats_score"] == 0:
            try:
                from matching.baseline_scorer import compute_baseline_score
                baseline = compute_baseline_score(data)
                if baseline > 0:
                    data["ats_score"] = baseline
            except ImportError:
                pass  # scorer not available
        
        # ── Auto role classification ──
        if not data.get("role_type") or data["role_type"] in ("", "未分类"):
            try:
                from matching.role_classifier import classify_role
                skills_raw = data.get("skills", "[]")
                if isinstance(skills_raw, str):
                    import json as _json
                    skills = _json.loads(skills_raw) if skills_raw.startswith("[") else []
                else:
                    skills = skills_raw or []
                role_type = classify_role(
                    current_role=data.get("current_role", ""),
                    skills=skills,
                )
                if role_type and role_type != "其他":
                    data["role_type"] = role_type
            except ImportError:
                pass  # classifier not available
            cols = ", ".join(data.keys())
            placeholders = ", ".join("?" for _ in data)
            conn.execute(f"INSERT INTO candidates ({cols}) VALUES ({placeholders})", list(data.values()))
        conn.commit()
        conn.close()
        return cid

    def get_candidate(self, candidate_id: str) -> Optional[dict]:
        conn = self._get_conn()
        row = conn.execute("SELECT * FROM candidates WHERE id=?", (candidate_id,)).fetchone()
        conn.close()
        return self._row_to_dict(row) if row else None

    def list_candidates(self, limit: int = 50, offset: int = 0) -> List[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM candidates ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def search_candidates(self, query: str, limit: int = 10) -> List[dict]:
        """Unified search: FTS5 first, fallback to LIKE"""
        try:
            conn = self._get_conn()
            fts_query = " OR ".join(f'"{w}"' for w in query.split() if w.strip())
            if fts_query:
                rows = conn.execute(
                    """SELECT c.*, bm25(candidates_fts, 0, 5.0, 3.0, 3.0, 2.0, 1.0, 1.0) as relevance
                       FROM candidates_fts f
                       JOIN candidates c ON c.rowid = f.rowid
                       WHERE candidates_fts MATCH ?
                       ORDER BY relevance LIMIT ?""",
                    (fts_query, limit)
                ).fetchall()
                if rows:
                    conn.close()
                    return [self._row_to_dict(r) for r in rows]
        except Exception:
            pass

        # fallback to LIKE
        like = f"%{query}%"
        rows = conn.execute(
            """SELECT * FROM candidates
               WHERE name LIKE ? OR current_company LIKE ? OR skills LIKE ?
               OR summary LIKE ? OR current_role LIKE ? OR raw_text LIKE ?
               OR location LIKE ?
               ORDER BY 
                 CASE WHEN name LIKE ? THEN 4
                      WHEN current_role LIKE ? THEN 3
                      WHEN current_company LIKE ? THEN 3
                      WHEN skills LIKE ? THEN 2
                      WHEN summary LIKE ? THEN 1
                      ELSE 0 END DESC,
                 created_at DESC LIMIT ?""",
            (like, like, like, like, like, like, like,
             like, like, like, like, like, limit)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def update_candidate(self, candidate_id: str, data: dict) -> bool:
        old = self.get_candidate(candidate_id)
        if not old:
            return False
        merged = {**old, **data}
        self.save_candidate(merged)
        return True

    def delete_candidate(self, candidate_id: str) -> bool:
        conn = self._get_conn()
        conn.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))
        deleted = conn.total_changes > 0
        conn.commit()
        conn.close()
        return deleted

    def batch_save_candidates(self, candidates: List[dict]) -> List[str]:
        ids = []
        for c in candidates:
            ids.append(self.save_candidate(c))
        return ids

    def get_candidates_by_owner(self, owner_id: str, limit: int = 50) -> List[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM candidates WHERE owner_id=? ORDER BY created_at DESC LIMIT ?",
            (owner_id, limit)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    # ══════════════════════════════════════════════════════
    # Jobs
    # ══════════════════════════════════════════════════════

    def save_job(self, data: dict) -> str:
        jid = data.get("id") or str(uuid.uuid4())
        data["id"] = jid
        data["updated_at"] = datetime.now().isoformat()
        for field in ("required_skills", "preferred_skills"):
            if isinstance(data.get(field), (list, dict)):
                data[field] = json.dumps(data[field], ensure_ascii=False)

        valid_cols = {
            "id", "title", "company", "department", "location", "employment_type",
            "description", "required_skills", "preferred_skills",
            "min_years_experience", "max_years_experience", "education",
            "salary_range", "industry", "urgency", "status",
            "owner_id", "source", "source_url",
            "industry_tags", "role_type", "created_at", "updated_at",
        }
        data = {k: v for k, v in data.items() if k in valid_cols}

        conn = self._get_conn()
        existing = conn.execute("SELECT id FROM jobs WHERE id=?", (jid,)).fetchone()
        if existing:
            sets = ", ".join(f"{k}=?" for k in data if k != "id")
            vals = [data[k] for k in data if k != "id"]
            conn.execute(f"UPDATE jobs SET {sets} WHERE id=?", vals + [jid])
        else:
            data.setdefault("created_at", datetime.now().isoformat())
            data.setdefault("owner_id", "")  # will be set by API if user authed
        
        # ── 自动行业分类 ──
        if not data.get("industry_tags") or data["industry_tags"] in ("[]", "", "未分类"):
            try:
                from matching.industry_classifier import enrich_with_llm
                skills_raw = data.get("skills", "[]")
                if isinstance(skills_raw, str):
                    import json as _json
                    skills = _json.loads(skills_raw) if skills_raw.startswith("[") else []
                else:
                    skills = skills_raw or []
                tags = enrich_with_llm(
                    current_company=data.get("current_company", ""),
                    current_role=data.get("current_role", ""),
                    skills=skills,
                    summary=data.get("summary", ""),
                )
                if tags:
                    data["industry_tags"] = json.dumps(tags, ensure_ascii=False)
            except ImportError:
                pass  # classifier not available
        
        # ── Baseline ATS score ──
        if not data.get("ats_score") or data["ats_score"] == 0:
            try:
                from matching.baseline_scorer import compute_baseline_score
                baseline = compute_baseline_score(data)
                if baseline > 0:
                    data["ats_score"] = baseline
            except ImportError:
                pass  # scorer not available
        
        # ── Auto role classification ──
        if not data.get("role_type") or data["role_type"] in ("", "未分类"):
            try:
                from matching.role_classifier import classify_role
                skills_raw = data.get("skills", "[]")
                if isinstance(skills_raw, str):
                    import json as _json
                    skills = _json.loads(skills_raw) if skills_raw.startswith("[") else []
                else:
                    skills = skills_raw or []
                role_type = classify_role(
                    current_role=data.get("current_role", ""),
                    skills=skills,
                )
                if role_type and role_type != "其他":
                    data["role_type"] = role_type
            except ImportError:
                pass  # classifier not available

        # ── Insert new job ──
        if not existing:
            cols = ", ".join(data.keys())
            placeholders = ", ".join("?" for _ in data)
            conn.execute(f"INSERT INTO jobs ({cols}) VALUES ({placeholders})", list(data.values()))
        conn.commit()
        conn.close()
        return jid

    def get_job(self, job_id: str) -> Optional[dict]:
        conn = self._get_conn()
        row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        conn.close()
        return self._row_to_dict(row) if row else None

    def list_jobs(self, status: str = "active", limit: int = 50, offset: int = 0) -> List[dict]:
        conn = self._get_conn()
        if status == "all":
            rows = conn.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status=? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (status, limit, offset)
            ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def search_jobs(self, query: str, limit: int = 10) -> List[dict]:
        like = f"%{query}%"
        conn = self._get_conn()
        rows = conn.execute(
            """SELECT * FROM jobs
               WHERE title LIKE ? OR company LIKE ? OR description LIKE ?
               ORDER BY created_at DESC LIMIT ?""",
            (like, like, like, limit)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def update_job(self, job_id: str, data: dict) -> bool:
        old = self.get_job(job_id)
        if not old:
            return False
        merged = {**old, **data}
        self.save_job(merged)
        return True

    def delete_job(self, job_id: str) -> bool:
        conn = self._get_conn()
        conn.execute("DELETE FROM jobs WHERE id=?", (job_id,))
        deleted = conn.total_changes > 0
        conn.commit()
        conn.close()
        return deleted

    def get_jobs_by_owner(self, owner_id: str, limit: int = 50) -> List[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM jobs WHERE owner_id=? ORDER BY created_at DESC LIMIT ?",
            (owner_id, limit)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    # ══════════════════════════════════════════════════════
    # Matches
    # ══════════════════════════════════════════════════════

    def save_match(self, data: dict) -> str:
        mid = data.get("id") or str(uuid.uuid4())
        data["id"] = mid
        for field in ("matched_skills", "missing_skills", "strengths", "gaps"):
            if isinstance(data.get(field), (list, dict)):
                data[field] = json.dumps(data[field], ensure_ascii=False)
        valid_cols = {
            "id", "job_id", "candidate_id", "overall_score", "skill_score",
            "experience_score", "education_score", "project_score", "signal_score",
            "matched_skills", "missing_skills", "strengths", "gaps",
            "reasoning", "recommendation", "created_at",
        }
        data = {k: v for k, v in data.items() if k in valid_cols}
        conn = self._get_conn()
        conn.execute(
            "INSERT INTO matches ({}) VALUES ({})".format(
                ", ".join(data.keys()), ", ".join("?" for _ in data)
            ), list(data.values())
        )
        conn.commit()
        conn.close()
        return mid

    def get_job_matches(self, job_id: str, limit: int = 20) -> List[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM matches WHERE job_id=? ORDER BY overall_score DESC LIMIT ?",
            (job_id, limit)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def get_candidate_matches(self, candidate_id: str) -> List[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM matches WHERE candidate_id=? ORDER BY overall_score DESC",
            (candidate_id,)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    def get_recent_matches(self, days: int = 7, limit: int = 50) -> List[dict]:
        conn = self._get_conn()
        rows = conn.execute(
            """SELECT * FROM matches
               WHERE created_at >= datetime('now', ?)
               ORDER BY created_at DESC LIMIT ?""",
            (f"-{days} days", limit)
        ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    # ══════════════════════════════════════════════════════
    # Feedback
    # ══════════════════════════════════════════════════════

    def save_feedback(self, entity_type: str, entity_id: str, feedback_type: str,
                      feedback_text: str = "", user_id: str = "", reason_tags: list = None) -> str:
        import json as _json
        fid = str(uuid.uuid4())
        conn = self._get_conn()
        tags_json = _json.dumps(reason_tags or [], ensure_ascii=False)
        conn.execute(
            "INSERT INTO feedback (id, entity_type, entity_id, feedback_type, feedback_text, user_id, reason_tags) VALUES (?,?,?,?,?,?,?)",
            (fid, entity_type, entity_id, feedback_type, feedback_text, user_id, tags_json)
        )
        conn.commit()
        conn.close()
        return fid

    # ══════════════════════════════════════════════════════
    # Interview Plans
    # ══════════════════════════════════════════════════════

    def save_interview_plan(self, data: dict) -> str:
        iid = data.get("id") or str(uuid.uuid4())
        data["id"] = iid
        conn = self._get_conn()
        existing = conn.execute("SELECT id FROM interview_plans WHERE id=?", (iid,)).fetchone()
        if existing:
            sets = ", ".join(f"{k}=?" for k in data if k != "id")
            vals = [data[k] for k in data if k != "id"]
            conn.execute(f"UPDATE interview_plans SET {sets} WHERE id=?", vals + [iid])
        else:
            data.setdefault("created_at", datetime.now().isoformat())
            data.setdefault("owner_id", "")  # will be set by API if user authed
        
        # ── 自动行业分类 ──
        if not data.get("industry_tags") or data["industry_tags"] in ("[]", "", "未分类"):
            try:
                from matching.industry_classifier import enrich_with_llm
                skills_raw = data.get("skills", "[]")
                if isinstance(skills_raw, str):
                    import json as _json
                    skills = _json.loads(skills_raw) if skills_raw.startswith("[") else []
                else:
                    skills = skills_raw or []
                tags = enrich_with_llm(
                    current_company=data.get("current_company", ""),
                    current_role=data.get("current_role", ""),
                    skills=skills,
                    summary=data.get("summary", ""),
                )
                if tags:
                    data["industry_tags"] = json.dumps(tags, ensure_ascii=False)
            except ImportError:
                pass  # classifier not available
        
        # ── Baseline ATS score ──
        if not data.get("ats_score") or data["ats_score"] == 0:
            try:
                from matching.baseline_scorer import compute_baseline_score
                baseline = compute_baseline_score(data)
                if baseline > 0:
                    data["ats_score"] = baseline
            except ImportError:
                pass  # scorer not available
        
        # ── Auto role classification ──
        if not data.get("role_type") or data["role_type"] in ("", "未分类"):
            try:
                from matching.role_classifier import classify_role
                skills_raw = data.get("skills", "[]")
                if isinstance(skills_raw, str):
                    import json as _json
                    skills = _json.loads(skills_raw) if skills_raw.startswith("[") else []
                else:
                    skills = skills_raw or []
                role_type = classify_role(
                    current_role=data.get("current_role", ""),
                    skills=skills,
                )
                if role_type and role_type != "其他":
                    data["role_type"] = role_type
            except ImportError:
                pass  # classifier not available
            cols = ", ".join(data.keys())
            placeholders = ", ".join("?" for _ in data)
            conn.execute(f"INSERT INTO interview_plans ({cols}) VALUES ({placeholders})", list(data.values()))
        conn.commit()
        conn.close()
        return iid

    def get_interview_plan(self, interview_id: str) -> Optional[dict]:
        conn = self._get_conn()
        row = conn.execute("SELECT * FROM interview_plans WHERE id=?", (interview_id,)).fetchone()
        conn.close()
        return self._row_to_dict(row) if row else None

    def list_interview_plans(self, candidate_id: str = "", limit: int = 20) -> List[dict]:
        conn = self._get_conn()
        if candidate_id:
            rows = conn.execute(
                "SELECT * FROM interview_plans WHERE candidate_id=? ORDER BY created_at DESC LIMIT ?",
                (candidate_id, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM interview_plans ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        conn.close()
        return [self._row_to_dict(r) for r in rows]

    # ══════════════════════════════════════════════════════
    # Tracking & Stats
    # ══════════════════════════════════════════════════════

    def save_tracking_event(self, entity_type: str, entity_id: str, event_type: str,
                            user_id: str = "", detail: dict = None, duration: float = 0.0) -> str:
        tid = str(uuid.uuid4())
        detail_json = json.dumps(detail or {}, ensure_ascii=False)
        conn = self._get_conn()
        conn.execute(
            """INSERT INTO tracking (id, entity_type, entity_id, event_type, user_id, detail, duration_seconds)
               VALUES (?,?,?,?,?,?,?)""",
            (tid, entity_type, entity_id, event_type, user_id, detail_json, duration)
        )
        conn.commit()
        conn.close()
        return tid


    def aggregate_implicit_signals(self) -> dict:
        """Aggregate tracking events into implicit signals on candidate records.
        
        Runs every 5 minutes to:
        1. Count track_views per candidate → update candidates._tracking
        2. Update implicit_score on candidates table
        3. Return stats about what was updated
        """
        conn = self._get_conn()
        updated = 0
        try:
            # Get all tracking events aggregated by candidate
            rows = conn.execute("""
                SELECT entity_id,
                       COUNT(*) as event_count,
                       SUM(CASE WHEN event_type = 'view' THEN 1 ELSE 0 END) as view_count,
                       SUM(CASE WHEN event_type = 'click' THEN 1 ELSE 0 END) as click_count,
                       SUM(CASE WHEN event_type = 'dwell' THEN duration_seconds ELSE 0 END) as total_dwell,
                       SUM(CASE WHEN event_type = 'feedback_like' THEN 1 ELSE 0 END) as like_count,
                       SUM(CASE WHEN event_type = 'feedback_dislike' THEN 1 ELSE 0 END) as dislike_count,
                       SUM(CASE WHEN event_type = 'star' THEN 1 ELSE 0 END) as star_count
                FROM tracking
                WHERE entity_type = 'candidate'
                  AND created_at > datetime('now', '-1 day')
                GROUP BY entity_id
            """).fetchall()
            
            for row in rows:
                entity_id = row[0]
                tracking_data = json.dumps({
                    "views": row[1] or 0,
                    "view_count": row[2] or 0,
                    "click_count": row[3] or 0,
                    "total_dwell": round(row[4] or 0, 1),
                    "like_count": row[5] or 0,
                    "dislike_count": row[6] or 0,
                    "star_count": row[7] or 0,
                }, ensure_ascii=False)
                
                # Calculate implicit_score from tracking events
                score = 0.0
                if row[2] and row[2] > 0:  # view_count
                    score += min(row[2] * 0.1, 1.0)
                if row[3] and row[3] > 0:  # click_count
                    score += min(row[3] * 0.2, 1.0)
                if row[4] and row[4] > 0:  # total_dwell (seconds)
                    score += min(row[4] / 60.0 * 0.1, 1.0)  # 10 min = 1.0
                if row[5] and row[5] > 0:  # like_count
                    score += min(row[5] * 0.5, 1.0)
                if row[7] and row[7] > 0:  # star_count
                    score += min(row[7] * 0.3, 1.0)
                score = min(score, 3.0)
                
                conn.execute(
                    "UPDATE candidates SET implicit_score = ? WHERE id = ?",
                    (score, entity_id)
                )
                updated += 1
            conn.commit()
        except Exception as e:
            logger.warning(f"aggregate_implicit_signals error: {e}")
            conn.rollback()
        finally:
            conn.close()
        
        return {"updated": updated, "candidates_with_signals": updated}

    def get_stats(self) -> dict:
        conn = self._get_conn()
        candidates = conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
        jobs = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='active'").fetchone()[0]
        matches = conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
        feedback_count = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
        conn.close()
        return {
            "candidates": candidates,
            "active_jobs": jobs,
            "matches": matches,
            "feedback": feedback_count,
        }

    # ── Messages stub ──
    def get_messages(self, user_id: str = "", limit: int = 50, offset: int = 0) -> list:
        return []

    def get_unread_count(self, user_id: str = "") -> int:
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT COUNT(*) FROM messages WHERE is_read=0").fetchone()
            return row[0] if row else 0
        except Exception:
            return 0
        finally:
            conn.close()

    def save_message(self, user_id: str = "", title: str = "", message_type: str = "system",
                     content: str = "", related_type: str = "", related_id: str = "") -> str:
        import uuid
        mid = str(uuid.uuid4())
        conn = self._get_conn()
        try:
            conn.execute(
                """INSERT OR IGNORE INTO messages (id, user_id, title, message_type, content, related_type, related_id, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
                (mid, user_id, title, message_type, content, related_type, related_id)
            )
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()
        return mid

    def mark_message_read(self, message_id: str) -> bool:
        conn = self._get_conn()
        try:
            conn.execute("UPDATE messages SET is_read=1 WHERE id=?", (message_id,))
            conn.commit()
            return True
        except Exception:
            return False
        finally:
            conn.close()
