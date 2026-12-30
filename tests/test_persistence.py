"""Tests for SQLite persistence, faculty auth, study sheets, audio cache, and CSV exports."""

from datetime import date

from src.config import DEFAULT_FACULTY_PASSWORD, DEFAULT_FACULTY_USERNAME
from src.db import (
    authenticate_faculty,
    authenticate_student,
    create_student,
    get_quiz_attempts,
    get_student_attendance_strip,
    get_student_mastery,
    init_db,
    list_advisor_drafts,
    mark_bulk_attendance,
    record_quiz_attempt,
    reset_concept_retries_after_office_hours,
    save_advisor_draft,
    update_advisor_draft,
    update_concept_mastery,
)
from src.services.audio_service import get_cached_audio_path, get_or_create_audio
from src.services.report_service import build_faculty_summary, export_misconceptions_csv, export_weekly_report_csv
from src.services.visual_cs import render_concept_diagram
from src.services.worksheet_service import generate_revision_packet_html, generate_worksheet_html, save_worksheet_file


def test_sqlite_auth_mastery_and_office_hours_reset(tmp_path):
    db = tmp_path / "ai.db"
    init_db(db)
    assert authenticate_faculty(DEFAULT_FACULTY_USERNAME, DEFAULT_FACULTY_PASSWORD, db_path=db) is not None
    assert authenticate_faculty(DEFAULT_FACULTY_USERNAME, "wrong", db_path=db) is None

    s = create_student("Surya", "2468", lang="tanglish", department="CSE - Year 2", db_path=db)
    assert authenticate_student("Surya", "2468", db_path=db) is not None
    assert authenticate_student(s["id"], "2468", db_path=db) is not None
    assert authenticate_student("Surya", "0000", db_path=db) is None

    update_concept_mastery(s["id"], "loops", status="weak", retries_used=2, flagged_for_faculty=True, score=2, db_path=db)
    record_quiz_attempt(s["id"], "loops", 2, 5, False, ["OFF_BY_ONE_RANGE"], "offline", db_path=db)
    assert len(get_quiz_attempts(s["id"], db_path=db)) == 1

    reset_concept_retries_after_office_hours(s["id"], "loops", db_path=db)
    m = {r["concept_id"]: r for r in get_student_mastery(s["id"], db_path=db)}
    assert m["loops"]["retries_used"] == 0 and m["loops"]["flagged_for_faculty"] == 0

    did = save_advisor_draft(s["id"], "en", "Initial", "Body", db_path=db)
    update_advisor_draft(did, "Updated", "Updated body", db_path=db)
    assert list_advisor_drafts(s["id"], db_path=db)[0]["subject"] == "Updated"


def test_bulk_attendance_packets_diagrams_audio_and_csv(tmp_path):
    db = tmp_path / "svc.db"
    init_db(db)
    s = create_student("Meena", "1234", db_path=db)
    today = date(2026, 12, 30)
    assert mark_bulk_attendance([(s["id"], "present")], today, db_path=db) == 1
    assert get_student_attendance_strip(s["id"], days=14, today=today, db_path=db)[-1]["status"] == "present"

    for c in ("variables", "conditions", "loops", "functions", "recursion"):
        assert "Mental Model" in render_concept_diagram(c, lang="en")
        assert "Mental Model" in render_concept_diagram(c, lang="tanglish")

    sheet = generate_worksheet_html("recursion", lang="en", include_answer_key=True)
    assert "Faculty Answer Key" in sheet
    booklet = generate_revision_packet_html(lang="tanglish", include_answer_key=True)
    assert "Exam Revision Booklet" in booklet
    assert save_worksheet_file("functions", lang="en", cache_dir=tmp_path / "ws", db_path=db).exists()

    assert get_or_create_audio("test", lang="en", offline=True, cache_dir=tmp_path / "aud", db_path=db) is None
    fake_mp3 = get_cached_audio_path("cached", lang="en", cache_dir=tmp_path / "aud")
    fake_mp3.parent.mkdir(parents=True, exist_ok=True)
    fake_mp3.write_bytes(b"ID3")
    assert get_or_create_audio("cached", lang="en", offline=True, cache_dir=tmp_path / "aud", db_path=db) == fake_mp3

    summary = build_faculty_summary(db_path=db, today=today)
    assert summary["kpis"]["total_students"] == 1
    assert b"Meena" in export_weekly_report_csv(db_path=db, today=today)
    assert isinstance(export_misconceptions_csv(db_path=db, today=today), bytes)
