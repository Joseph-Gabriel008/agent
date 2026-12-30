"""Tests for lab workstation queue, 25-min session cap, and 5-min idle logout."""

from datetime import datetime, timedelta, timezone

from src.db import create_student, init_db
from src.services.session_manager import check_turn_status, end_turn, enqueue_student, get_turn_queue, start_turn


def test_session_and_idle_timeouts():
    t0 = datetime(2026, 12, 30, 10, 0, 0, tzinfo=timezone.utc)
    assert check_turn_status(t0, t0 + timedelta(seconds=30), now=t0 + timedelta(seconds=60))["active"] is True
    assert check_turn_status(t0, t0, now=t0 + timedelta(seconds=300))["reason"] == "idle_timeout"
    assert check_turn_status(t0, t0 + timedelta(seconds=1490), now=t0 + timedelta(seconds=1500))["reason"] == "turn_limit_reached"


def test_lab_queue_lifecycle(tmp_path):
    db = tmp_path / "lab.db"
    init_db(db)
    s1 = create_student("Nikhil", "1234", db_path=db)
    s2 = create_student("Sneha", "5678", db_path=db)
    enqueue_student(s1["id"], db_path=db)
    enqueue_student(s2["id"], db_path=db)
    start_turn(s1["id"], db_path=db)
    q = get_turn_queue(db_path=db)
    assert len(q) == 2 and q[0]["status"] == "active"
    end_turn(s1["id"], "done", db_path=db)
    q2 = get_turn_queue(db_path=db)
    assert len(q2) == 1 and q2[0]["student_id"] == s2["id"]
