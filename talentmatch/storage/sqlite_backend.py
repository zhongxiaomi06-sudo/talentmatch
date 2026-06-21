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
        conn.execute("PRAGMA busy_timeout=30000")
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
                name, current_role, current_company, skills, summary, content='candidates', content_rowid='rowid'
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

        # Flatten contact_info into top-level phone/email/location
        if "contact_info" in data and isinstance(data["contact_info"], dict):
            ci = data.pop("contact_info")
            data.setdefault("email", ci.get("email", ""))
            data.setdefault("phone", ci.get("phone", ""))
            data.setdefault("location", data.get("location") or ci.get("location", ""))

        for field in ("skills", "education", "work_experience", "projects", "highlights", "industry_tags"):
            if isinstance(data.get(field), (list, dict)):
                data[field] = json.dumps(data[field], ensure_ascii=False)
        if isinstance(data.get("skills_classified"), dict):
            data["skills_classified"] = json.dumps(data["skills_classified"], ensure_ascii=False)

        salary = data.pop("salary_signal", {})
        if isinstance(salary, dict):
            data.setdefault("salary_current", salary.get("current", ""))
            data.setdefault("salary_expected", salary.get("expected", ""))

        # ── 字段规范化：LLM 返回的字段名 → DB 列名 ──
        if not data.get("name") and data.get("candidate_name"):
            data["name"] = data["candidate_name"]
        if data.get("contact_info") and isinstance(data["contact_info"], dict):
            ci = data["contact_info"]
            data.setdefault("email", ci.get("email", ""))
            data.setdefault("phone", ci.get("phone", ""))
        if data.get("salary_signal") and isinstance(data["salary_signal"], dict):
            ss = data["salary_signal"]
            data.setdefault("salary_current", ss.get("current", ""))
            data.setdefault("salary_expected", ss.get("expected", ""))
        
        valid_cols = {
            "id", "name", "email", "phone", "current_role", "current_company",
            "years_experience", "skills", "skills_classified", "education",
            "work_experience", "projects", "summary", "highlights",
            "career_stability", "tech_depth", "industry_tags", "role_level",
            "ats_score", "salary_current", "salary_expected", "source_file",
            "raw_text", "owner_id", "created_at", "updated_at",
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
                    """SELECT c.* FROM candidates_fts f
                       JOIN candidates c ON c.rowid = f.rowid
                       WHERE candidates_fts MATCH ?
                       ORDER BY rank LIMIT ?""",
                    (fts_query, limit)
                ).fetchall()
                if rows:
                    conn.close()
                    return [self._row_to_dict(r) for r in rows]
        except Exception:
            pass

        # fallback to LIKE — 全文搜索 name/company/role/skills/summary + raw_text (PDF全文)
        like = f"%{query}%"
        rows = conn.execute(
            """SELECT * FROM candidates
               WHERE name LIKE ? OR current_company LIKE ? OR skills LIKE ?
               OR summary LIKE ? OR current_role LIKE ? OR raw_text LIKE ?
               OR education LIKE ? OR work_experience LIKE ?
               ORDER BY created_at DESC LIMIT ?""",
            (like, like, like, like, like, like, like, like, limit)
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
            "owner_id", "source_url", "created_at", "updated_at",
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

    def list_jobs(self, status: str = "active", limit: int = 50) -> List[dict]:
        conn = self._get_conn()
        if status == "all":
            rows = conn.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status=? ORDER BY created_at DESC LIMIT ?",
                (status, limit)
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
        tags_json = _json.dumps(reason_tags or [], ensure_ascii=False)
        conn = self._get_conn()
        try:
            conn.execute(
                "INSERT INTO feedback (id, entity_type, entity_id, feedback_type, feedback_text, user_id, reason_tags) VALUES (?,?,?,?,?,?,?)",
                (fid, entity_type, entity_id, feedback_type, feedback_text, user_id, tags_json)
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        return fid

    # ══════════════════════════════════════════════════════
    # Messages
    # ══════════════════════════════════════════════════════

    def get_messages(self, user_id: str = "", limit: int = 50, offset: int = 0) -> list:
        conn = self._get_conn()
        try:
            if user_id:
                rows = conn.execute(
                    "SELECT * FROM messages WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    (user_id, limit, offset)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM messages ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    (limit, offset)
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_unread_count(self, user_id: str = "") -> int:
        conn = self._get_conn()
        try:
            try:
                # Try with read column
                sql = "SELECT COUNT(*) FROM messages WHERE read = 0"
                params = ()
                if user_id:
                    sql += " AND user_id = ?"
                    params = (user_id,)
                row = conn.execute(sql, params).fetchone()
                return row[0] if row else 0
            except Exception:
                # Fallback: count all messages as read
                sql = "SELECT COUNT(*) FROM messages"
                params = ()
                if user_id:
                    sql += " WHERE user_id = ?"
                    params = (user_id,)
                row = conn.execute(sql, params).fetchone()
                return row[0] if row else 0
        finally:
            conn.close()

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
