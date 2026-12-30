"""Shared lab workstation session manager: queue, 25-min turn cap, 5-min idle logout."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import IDLE_LOGOUT_SECONDS, SESSION_DURATION_SECONDS
from src.db import get_conn


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _now_utc(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=timezone.utc)


def enqueue_student(student_id: str, db_path: Path | None = None, now: datetime | None = None) -> int:
    ts = _now_utc(now).replace(microsecond=0).isoformat()
    with get_conn(db_path) as conn:
        existing = conn.execute(
            "SELECT id FROM lab_queue WHERE student_id = ? AND status IN ('waiting', 'active') ORDER BY id ASC LIMIT 1",
            (student_id,),
        ).fetchone()
        if existing:
            return int(existing["id"])
        cur = conn.execute("INSERT INTO lab_queue (student_id, status, created_at) VALUES (?, 'waiting', ?)", (student_id, ts))
        return int(cur.lastrowid)


def start_turn(student_id: str, db_path: Path | None = None, now: datetime | None = None) -> dict[str, Any]:
    ts = _now_utc(now).replace(microsecond=0).isoformat()
    with get_conn(db_path) as conn:
        conn.execute("UPDATE lab_queue SET status = 'done' WHERE status = 'active' AND student_id != ?", (student_id,))
        row = conn.execute(
            "SELECT id FROM lab_queue WHERE student_id = ? AND status IN ('waiting', 'active') ORDER BY id ASC LIMIT 1",
            (student_id,),
        ).fetchone()
        if row:
            conn.execute("UPDATE lab_queue SET status = 'active', turn_started_at = ?, last_activity_at = ? WHERE id = ?", (ts, ts, row["id"]))
            qid = int(row["id"])
        else:
            cur = conn.execute(
                "INSERT INTO lab_queue (student_id, status, turn_started_at, last_activity_at, created_at) VALUES (?, 'active', ?, ?, ?)",
                (student_id, ts, ts, ts),
            )
            qid = int(cur.lastrowid)
        updated = conn.execute("SELECT * FROM lab_queue WHERE id = ?", (qid,)).fetchone()
    return dict(updated)


def touch_activity(student_id: str, db_path: Path | None = None, now: datetime | None = None) -> None:
    ts = _now_utc(now).replace(microsecond=0).isoformat()
    with get_conn(db_path) as conn:
        conn.execute("UPDATE lab_queue SET last_activity_at = ? WHERE student_id = ? AND status = 'active'", (ts, student_id))


def end_turn(student_id: str, status: str = "done", db_path: Path | None = None) -> None:
    safe_status = status if status in ("done", "timeout") else "done"
    with get_conn(db_path) as conn:
        conn.execute("UPDATE lab_queue SET status = ? WHERE student_id = ? AND status = 'active'", (safe_status, student_id))


def get_turn_queue(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT q.*, s.nickname
            FROM lab_queue q
            JOIN students s ON s.id = q.student_id
            WHERE q.status IN ('active', 'waiting')
            ORDER BY CASE q.status WHEN 'active' THEN 0 ELSE 1 END, q.id ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def check_turn_status(
    turn_started_at: str | datetime | None,
    last_activity_at: str | datetime | None,
    *,
    now: datetime | None = None,
    max_turn_seconds: int = SESSION_DURATION_SECONDS,
    idle_logout_seconds: int = IDLE_LOGOUT_SECONDS,
) -> dict[str, Any]:
    current = _now_utc(now)
    started = turn_started_at if isinstance(turn_started_at, datetime) else _parse_iso(turn_started_at)
    last_act = last_activity_at if isinstance(last_activity_at, datetime) else _parse_iso(last_activity_at)

    if started is None or last_act is None:
        return {"active": False, "should_logout": True, "reason": "no_active_turn", "turn_remaining_sec": 0, "idle_remaining_sec": 0}

    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    if last_act.tzinfo is None:
        last_act = last_act.replace(tzinfo=timezone.utc)

    elapsed_turn = max(0.0, (current - started).total_seconds())
    elapsed_idle = max(0.0, (current - last_act).total_seconds())

    turn_remaining = max(0, int(max_turn_seconds - elapsed_turn))
    idle_remaining = max(0, int(idle_logout_seconds - elapsed_idle))

    if elapsed_idle >= idle_logout_seconds:
        return {"active": False, "should_logout": True, "reason": "idle_timeout", "turn_remaining_sec": turn_remaining, "idle_remaining_sec": 0}
    if elapsed_turn >= max_turn_seconds:
        return {"active": False, "should_logout": True, "reason": "turn_limit_reached", "turn_remaining_sec": 0, "idle_remaining_sec": idle_remaining}
    return {"active": True, "should_logout": False, "reason": "ok", "turn_remaining_sec": turn_remaining, "idle_remaining_sec": idle_remaining}
