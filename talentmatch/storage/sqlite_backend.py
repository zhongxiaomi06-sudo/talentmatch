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
from .sqlite_common import SQLiteBackendBase, UNIFIED_SCHEMA, execute_script


class SqliteBackend(StorageBackend, SQLiteBackendBase):
    """SQLite implementation — production-ready for single-server, WAL mode"""

    def __init__(self, db_path: Optional[str] = None):
        SQLiteBackendBase.__init__(self, db_path=db_path)
        self._init_db()

    def _init_db(self):
        conn = self._get_conn()
        execute_script(conn, UNIFIED_SCHEMA)
        conn.close()
        logger.info(f"SQLite backend ready: {self.db_path}")

    # ── Row helper ──

    def _row_to_dict(self, row: sqlite3.Row) -> dict:
        return SQLiteBackendBase._row_to_dict(self, row)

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
            "role_type", "ats_score", "salary_current", "salary_expected",
            "salary_expectation_low", "salary_expectation_high",
            "source_file", "raw_text", "owner_id",
            "source", "implicit_score", "location", "company_tier",
            "tags", "contact_notes", "last_contacted_at",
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
            "id", "title", "company", "company_tier", "department", "location", "employment_type",
            "description", "required_skills", "preferred_skills",
            "min_years_experience", "max_years_experience", "education",
            "salary_range", "industry", "urgency", "priority_level", "status",
            "owner_id", "source_url", "source", "key_selling_points", "hidden_requirements", "raw_text",
            "created_at", "updated_at",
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
            "reasoning", "recommendation", "weight_version", "created_at",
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
