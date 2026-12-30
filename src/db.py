"""SQLite persistence layer for GapFinder AI (college academic mentor)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from src.config import CONCEPT_ORDER, DB_PATH, DEFAULT_FACULTY_PASSWORD, DEFAULT_FACULTY_USERNAME
from src.security import hash_secret, verify_secret


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    target = Path(db_path or DB_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def get_conn(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                nickname TEXT UNIQUE NOT NULL,
                pin_hash TEXT NOT NULL,
                pin_demo_hint TEXT NOT NULL DEFAULT '',
                lang TEXT NOT NULL DEFAULT 'en',
                department TEXT NOT NULL DEFAULT 'CSE - Year 1',
                xp_points INTEGER NOT NULL DEFAULT 0,
                peer_mentor INTEGER NOT NULL DEFAULT 0,
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS faculty (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('present', 'absent')),
                UNIQUE(student_id, date),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS concept_mastery (
                student_id TEXT NOT NULL,
                concept_id TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('locked', 'weak', 'learning', 'mastered')),
                attempts INTEGER NOT NULL DEFAULT 0,
                total_failures INTEGER NOT NULL DEFAULT 0,
                retries_used INTEGER NOT NULL DEFAULT 0,
                baseline_score INTEGER,
                best_score INTEGER,
                last_score INTEGER,
                flagged_for_faculty INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(student_id, concept_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                concept_id TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                passed INTEGER NOT NULL,
                misconceptions_json TEXT NOT NULL DEFAULT '[]',
                mode TEXT NOT NULL DEFAULT 'offline',
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS agent_traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                student_id TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                target_concept TEXT,
                reason TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'offline',
                latency_ms INTEGER NOT NULL DEFAULT 0,
                rejected_original TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS check_in_flags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                reason_code TEXT NOT NULL,
                detail TEXT NOT NULL,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                UNIQUE(student_id, reason_code, resolved),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS module_progress (
                student_id TEXT NOT NULL,
                module_id TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('not_started', 'in_progress', 'completed')),
                badge_earned INTEGER NOT NULL DEFAULT 0,
                score INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT,
                PRIMARY KEY(student_id, module_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS lab_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('waiting', 'active', 'done', 'timeout')),
                turn_started_at TEXT,
                last_activity_at TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS cached_resources (
                cache_key TEXT PRIMARY KEY,
                resource_type TEXT NOT NULL,
                lang TEXT NOT NULL,
                file_path TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS advisor_drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                lang TEXT NOT NULL DEFAULT 'en',
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                approved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """
        )
        existing = conn.execute(
            "SELECT id FROM faculty WHERE username = ?",
            (DEFAULT_FACULTY_USERNAME,),
        ).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO faculty (username, password_hash, created_at) VALUES (?, ?, ?)",
                (DEFAULT_FACULTY_USERNAME, hash_secret(DEFAULT_FACULTY_PASSWORD), utc_now_iso()),
            )


def _next_student_id(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT COUNT(*) AS cnt FROM students").fetchone()
    idx = int(row["cnt"]) + 1
    while conn.execute("SELECT 1 FROM students WHERE id = ?", (f"CS-{idx:02d}",)).fetchone():
        idx += 1
    return f"CS-{idx:02d}"


def create_student(
    nickname: str,
    pin: str,
    lang: str = "en",
    department: str = "CSE - Year 1",
    peer_mentor: bool = False,
    is_demo: bool = False,
    student_id: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    clean_nick = nickname.strip()
    clean_pin = pin.strip()
    if not clean_nick:
        raise ValueError("Student handle/nickname cannot be empty.")
    if len(clean_pin) < 4:
        raise ValueError("PIN/passcode must be at least 4 characters.")

    now = utc_now_iso()
    with get_conn(db_path) as conn:
        sid = student_id or _next_student_id(conn)
        conn.execute(
            """
            INSERT INTO students (id, nickname, pin_hash, pin_demo_hint, lang, department, xp_points, peer_mentor, is_demo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
            """,
            (
                sid,
                clean_nick,
                hash_secret(clean_pin),
                clean_pin if is_demo else "",
                lang if lang in ("en", "tanglish") else "en",
                department.strip() or "CSE - Year 1",
                1 if peer_mentor else 0,
                1 if is_demo else 0,
                now,
            ),
        )
        for idx, concept in enumerate(CONCEPT_ORDER):
            initial_status = "learning" if idx == 0 else "locked"
            conn.execute(
                "INSERT INTO concept_mastery (student_id, concept_id, status, updated_at) VALUES (?, ?, ?, ?)",
                (sid, concept, initial_status, now),
            )
    return get_student_by_id(sid, db_path=db_path)  # type: ignore[return-value]


def authenticate_student(nickname: str, pin: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM students WHERE LOWER(nickname) = LOWER(?) OR LOWER(id) = LOWER(?)",
            (nickname.strip(), nickname.strip()),
        ).fetchone()
    if not row:
        return None
    if verify_secret(pin.strip(), row["pin_hash"]):
        return dict(row)
    return None


def authenticate_faculty(username: str, password: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM faculty WHERE LOWER(username) = LOWER(?)",
            (username.strip(),),
        ).fetchone()
    if not row:
        return None
    if verify_secret(password, row["password_hash"]):
        return {"id": row["id"], "username": row["username"]}
    return None


def list_students(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, nickname, pin_demo_hint, lang, department, xp_points, peer_mentor, is_demo, created_at FROM students ORDER BY id"
        ).fetchall()
    return [dict(r) for r in rows]


def get_student_by_id(student_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT id, nickname, lang, department, xp_points, peer_mentor, is_demo, created_at FROM students WHERE id = ?",
            (student_id,),
        ).fetchone()
    return dict(row) if row else None


def update_student_lang(student_id: str, lang: str, db_path: Path | None = None) -> None:
    if lang not in ("en", "tanglish"):
        return
    with get_conn(db_path) as conn:
        conn.execute("UPDATE students SET lang = ? WHERE id = ?", (lang, student_id))


def award_xp(student_id: str, amount: int = 25, db_path: Path | None = None) -> int:
    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE students SET xp_points = xp_points + ? WHERE id = ?",
            (max(0, int(amount)), student_id),
        )
        row = conn.execute("SELECT xp_points FROM students WHERE id = ?", (student_id,)).fetchone()
    return int(row["xp_points"]) if row else 0


# ---------------- Attendance ----------------

def mark_attendance(student_id: str, status: str, day: date | str | None = None, db_path: Path | None = None) -> None:
    if status not in ("present", "absent"):
        raise ValueError("Attendance status must be 'present' or 'absent'.")
    day_str = day.isoformat() if isinstance(day, date) else (day or date.today().isoformat())
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO attendance (student_id, date, status)
            VALUES (?, ?, ?)
            ON CONFLICT(student_id, date) DO UPDATE SET status = excluded.status
            """,
            (student_id, day_str, status),
        )


def mark_bulk_attendance(entries: list[tuple[str, str]], day: date | str | None = None, db_path: Path | None = None) -> int:
    day_str = day.isoformat() if isinstance(day, date) else (day or date.today().isoformat())
    saved = 0
    with get_conn(db_path) as conn:
        for student_id, status in entries:
            if status not in ("present", "absent"):
                continue
            conn.execute(
                """
                INSERT INTO attendance (student_id, date, status)
                VALUES (?, ?, ?)
                ON CONFLICT(student_id, date) DO UPDATE SET status = excluded.status
                """,
                (student_id, day_str, status),
            )
            saved += 1
    return saved


def get_attendance_records(student_id: str, days: int = 14, today: date | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    end = today or date.today()
    start = end - timedelta(days=max(0, days - 1))
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT date, status FROM attendance WHERE student_id = ? AND date >= ? AND date <= ? ORDER BY date ASC",
            (student_id, start.isoformat(), end.isoformat()),
        ).fetchall()
    return [dict(r) for r in rows]


def get_student_attendance_strip(student_id: str, days: int = 14, today: date | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    end = today or date.today()
    raw = {r["date"]: r["status"] for r in get_attendance_records(student_id, days=days, today=end, db_path=db_path)}
    return [
        {"date": (end - timedelta(days=offset)).isoformat(), "status": raw.get((end - timedelta(days=offset)).isoformat(), "unmarked")}
        for offset in range(days - 1, -1, -1)
    ]


def get_attendance_for_date(day: date | str, db_path: Path | None = None) -> dict[str, str]:
    day_str = day.isoformat() if isinstance(day, date) else day
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT student_id, status FROM attendance WHERE date = ?", (day_str,)).fetchall()
    return {r["student_id"]: r["status"] for r in rows}


def get_all_attendance(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT student_id, date, status FROM attendance ORDER BY date DESC, student_id").fetchall()
    return [dict(r) for r in rows]


# ---------------- Mastery & Quizzes ----------------

def get_student_mastery(student_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM concept_mastery WHERE student_id = ?", (student_id,)).fetchall()
    by_concept = {r["concept_id"]: dict(r) for r in rows}
    return [by_concept[c] for c in CONCEPT_ORDER if c in by_concept]


def get_all_mastery(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM concept_mastery ORDER BY student_id, concept_id").fetchall()
    return [dict(r) for r in rows]


def update_concept_mastery(
    student_id: str,
    concept_id: str,
    *,
    status: str | None = None,
    attempts_inc: int = 0,
    failures_inc: int = 0,
    retries_used: int | None = None,
    score: int | None = None,
    flagged_for_faculty: bool | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM concept_mastery WHERE student_id = ? AND concept_id = ?",
            (student_id, concept_id),
        ).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO concept_mastery (student_id, concept_id, status, updated_at) VALUES (?, ?, 'learning', ?)",
                (student_id, concept_id, now),
            )
            row = conn.execute(
                "SELECT * FROM concept_mastery WHERE student_id = ? AND concept_id = ?",
                (student_id, concept_id),
            ).fetchone()

        new_status = status if status is not None else row["status"]
        new_attempts = int(row["attempts"]) + attempts_inc
        new_failures = int(row["total_failures"]) + failures_inc
        new_retries = int(row["retries_used"]) if retries_used is None else int(retries_used)
        new_baseline = row["baseline_score"]
        new_best = row["best_score"]
        new_last = row["last_score"]
        if score is not None:
            if new_baseline is None:
                new_baseline = score
            new_best = score if new_best is None else max(int(new_best), score)
            new_last = score
        new_flag = int(row["flagged_for_faculty"]) if flagged_for_faculty is None else (1 if flagged_for_faculty else 0)

        conn.execute(
            """
            UPDATE concept_mastery
            SET status = ?, attempts = ?, total_failures = ?, retries_used = ?,
                baseline_score = ?, best_score = ?, last_score = ?,
                flagged_for_faculty = ?, updated_at = ?
            WHERE student_id = ? AND concept_id = ?
            """,
            (new_status, new_attempts, new_failures, new_retries, new_baseline, new_best, new_last, new_flag, now, student_id, concept_id),
        )
        updated = conn.execute(
            "SELECT * FROM concept_mastery WHERE student_id = ? AND concept_id = ?",
            (student_id, concept_id),
        ).fetchone()
    return dict(updated)


def reset_concept_retries_after_office_hours(student_id: str, concept_id: str, db_path: Path | None = None) -> None:
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE concept_mastery
            SET retries_used = 0, flagged_for_faculty = 0, status = 'learning', updated_at = ?
            WHERE student_id = ? AND concept_id = ?
            """,
            (now, student_id, concept_id),
        )


def record_quiz_attempt(
    student_id: str,
    concept_id: str,
    score: int,
    total: int,
    passed: bool,
    misconception_codes: list[str],
    mode: str = "offline",
    db_path: Path | None = None,
) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO quiz_attempts (student_id, concept_id, score, total, passed, misconceptions_json, mode, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, concept_id, int(score), int(total), 1 if passed else 0, json.dumps(misconception_codes), mode, utc_now_iso()),
        )
        return int(cur.lastrowid)


def get_quiz_attempts(student_id: str | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        if student_id:
            rows = conn.execute("SELECT * FROM quiz_attempts WHERE student_id = ? ORDER BY id ASC", (student_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM quiz_attempts ORDER BY id ASC").fetchall()
    result = []
    for r in rows:
        item = dict(r)
        item["misconceptions"] = json.loads(item["misconceptions_json"] or "[]")
        result.append(item)
    return result


# ---------------- Agent Traces ----------------

def record_agent_trace(
    session_id: str,
    student_id: str,
    agent_name: str,
    reason: str,
    target_concept: str | None = None,
    mode: str = "offline",
    latency_ms: int = 0,
    rejected_original: str | None = None,
    db_path: Path | None = None,
) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_traces (session_id, student_id, agent_name, target_concept, reason, mode, latency_ms, rejected_original, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (session_id, student_id, agent_name, target_concept, reason, mode, int(latency_ms), rejected_original, utc_now_iso()),
        )


def get_agent_traces(student_id: str | None = None, limit: int = 100, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        if student_id:
            rows = conn.execute("SELECT * FROM agent_traces WHERE student_id = ? ORDER BY id DESC LIMIT ?", (student_id, limit)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM agent_traces ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


# ---------------- Faculty Check-In Flags ----------------

def upsert_check_in_flag(student_id: str, reason_code: str, detail: str, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO check_in_flags (student_id, reason_code, detail, resolved, created_at)
            VALUES (?, ?, ?, 0, ?)
            ON CONFLICT(student_id, reason_code, resolved) DO UPDATE SET detail = excluded.detail
            """,
            (student_id, reason_code, detail, utc_now_iso()),
        )


def list_check_in_flags(include_resolved: bool = False, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        if include_resolved:
            rows = conn.execute("SELECT * FROM check_in_flags ORDER BY resolved ASC, created_at DESC").fetchall()
        else:
            rows = conn.execute("SELECT * FROM check_in_flags WHERE resolved = 0 ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def resolve_check_in_flag(flag_id: int, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute("UPDATE check_in_flags SET resolved = 1 WHERE id = ?", (flag_id,))


def resolve_flag_by_code(student_id: str, reason_code: str, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE check_in_flags SET resolved = 1 WHERE student_id = ? AND reason_code = ? AND resolved = 0",
            (student_id, reason_code),
        )


# ---------------- Study Readiness Modules ----------------

def record_module_progress(student_id: str, module_id: str, status: str, score: int, badge_earned: bool, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO module_progress (student_id, module_id, status, badge_earned, score, completed_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, module_id) DO UPDATE SET
                status = excluded.status,
                badge_earned = MAX(module_progress.badge_earned, excluded.badge_earned),
                score = MAX(module_progress.score, excluded.score),
                completed_at = excluded.completed_at
            """,
            (student_id, module_id, status, 1 if badge_earned else 0, int(score), utc_now_iso()),
        )


def get_module_progress(student_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM module_progress WHERE student_id = ? ORDER BY module_id", (student_id,)).fetchall()
    return [dict(r) for r in rows]


def get_all_module_progress(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM module_progress ORDER BY student_id, module_id").fetchall()
    return [dict(r) for r in rows]


# ---------------- Advisor Email Drafts ----------------

def save_advisor_draft(student_id: str, lang: str, subject: str, body: str, db_path: Path | None = None) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO advisor_drafts (student_id, lang, subject, body, approved, created_at) VALUES (?, ?, ?, ?, 0, ?)",
            (student_id, lang, subject, body, utc_now_iso()),
        )
        return int(cur.lastrowid)


def list_advisor_drafts(student_id: str | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        if student_id:
            rows = conn.execute("SELECT * FROM advisor_drafts WHERE student_id = ? ORDER BY id DESC", (student_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM advisor_drafts ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def update_advisor_draft(draft_id: int, subject: str, body: str, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute("UPDATE advisor_drafts SET subject = ?, body = ? WHERE id = ?", (subject.strip(), body.strip(), draft_id))


def approve_advisor_draft(draft_id: int, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute("UPDATE advisor_drafts SET approved = 1 WHERE id = ?", (draft_id,))


# ---------------- Cached Resources ----------------

def register_cached_resource(cache_key: str, resource_type: str, lang: str, file_path: str, db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO cached_resources (cache_key, resource_type, lang, file_path, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET file_path = excluded.file_path
            """,
            (cache_key, resource_type, lang, file_path, utc_now_iso()),
        )


def get_cached_resource(cache_key: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM cached_resources WHERE cache_key = ?", (cache_key,)).fetchone()
    return dict(row) if row else None
