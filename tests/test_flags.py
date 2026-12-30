"""Tests for supportive faculty-only academic check-in flags."""

from datetime import date, timedelta

from src.rules import compute_attendance_metrics, evaluate_check_in_flags


def test_low_attendance_flagged():
    today = date(2026, 12, 30)
    records = [
        {"date": (today - timedelta(days=i)).isoformat(), "status": "present" if i % 3 == 0 else "absent"}
        for i in range(14)
    ]
    assert compute_attendance_metrics(records, window_days=14, today=today)["attendance_rate"] < 0.65
    flags = evaluate_check_in_flags("CS-10", records, [], today=today)
    assert "LOW_ATTENDANCE_14D" in {f.reason_code for f in flags}
    assert all("dropout" not in f.detail.lower() for f in flags)


def test_three_missed_lectures_and_three_fails_flagged():
    today = date(2026, 12, 30)
    records = [
        {"date": (today - timedelta(days=i)).isoformat(), "status": "absent" if i in (1, 2, 3) else "present"}
        for i in range(10)
    ]
    flags = evaluate_check_in_flags("CS-11", records, [{"concept_id": "loops", "total_failures": 3}], today=today)
    codes = {f.reason_code for f in flags}
    assert "THREE_MISSED_LECTURES" in codes
    assert "THREE_CONCEPT_FAILS" in codes
