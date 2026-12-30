"""Seed clearly labelled synthetic college demo dataset for GapFinder AI."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from src.db import (
    award_xp,
    create_student,
    init_db,
    list_students,
    mark_attendance,
    record_agent_trace,
    record_module_progress,
    record_quiz_attempt,
    save_advisor_draft,
    update_concept_mastery,
    upsert_check_in_flag,
)


def seed_demo_data(db_path: Path | None = None) -> bool:
    """Populate synthetic CS undergraduate demo learners if DB is empty."""
    init_db(db_path)
    if list_students(db_path):
        return False

    today = date.today()

    arun = create_student(
        "Arun", "1234", lang="en", department="CSE - Year 2",
        is_demo=True, student_id="CS-01", db_path=db_path,
    )
    priya = create_student(
        "Priya", "2468", lang="tanglish", department="IT - Year 3",
        peer_mentor=True, is_demo=True, student_id="CS-02", db_path=db_path,
    )
    divya = create_student(
        "Divya", "1111", lang="tanglish", department="ECE - Year 2",
        is_demo=True, student_id="CS-03", db_path=db_path,
    )
    karthik = create_student(
        "Karthik", "4321", lang="en", department="AI&DS - Year 1",
        is_demo=True, student_id="CS-04", db_path=db_path,
    )

    for offset in range(13, -1, -1):
        d = today - timedelta(days=offset)
        mark_attendance(priya["id"], "present" if offset != 6 else "absent", d, db_path)
        mark_attendance(arun["id"], "absent" if offset in (1, 2, 3) else "present", d, db_path)
        mark_attendance(divya["id"], "absent" if offset in (5, 9) else "present", d, db_path)
        mark_attendance(karthik["id"], "present" if offset % 2 == 0 else "absent", d, db_path)

    # Arun: missed 3 lectures, recovered recursion 2/5 -> 5/5 after fixing functions!
    update_concept_mastery(arun["id"], "variables", status="mastered", attempts_inc=1, score=5, db_path=db_path)
    update_concept_mastery(arun["id"], "conditions", status="mastered", attempts_inc=1, score=4, db_path=db_path)
    update_concept_mastery(arun["id"], "loops", status="mastered", attempts_inc=1, score=4, db_path=db_path)
    update_concept_mastery(arun["id"], "functions", status="mastered", attempts_inc=2, failures_inc=1, retries_used=1, score=2, db_path=db_path)
    update_concept_mastery(arun["id"], "functions", status="mastered", score=4, db_path=db_path)
    update_concept_mastery(arun["id"], "recursion", status="mastered", attempts_inc=2, failures_inc=1, retries_used=1, score=2, db_path=db_path)
    update_concept_mastery(arun["id"], "recursion", status="mastered", score=5, db_path=db_path)
    record_quiz_attempt(arun["id"], "variables", 5, 5, True, [], "offline", db_path)
    record_quiz_attempt(arun["id"], "conditions", 4, 5, True, ["ELIF_ORDER_BUG"], "offline", db_path)
    record_quiz_attempt(arun["id"], "loops", 4, 5, True, ["OFF_BY_ONE_RANGE"], "offline", db_path)
    record_quiz_attempt(arun["id"], "functions", 2, 5, False, ["RETURN_VS_PRINT", "MUTABLE_DEFAULT_ARG"], "replay", db_path)
    record_quiz_attempt(arun["id"], "functions", 4, 5, True, ["LOCAL_VS_GLOBAL_SCOPE"], "replay", db_path)
    record_quiz_attempt(arun["id"], "recursion", 2, 5, False, ["MISSING_BASE_CASE", "FORGOT_RETURN_RECURSE"], "replay", db_path)
    record_quiz_attempt(arun["id"], "recursion", 5, 5, True, [], "replay", db_path)
    award_xp(arun["id"], 280, db_path)

    # Priya: senior peer mentor, mastered all 5
    for c, sc in [("variables", 5), ("conditions", 5), ("loops", 4), ("functions", 5), ("recursion", 4)]:
        update_concept_mastery(priya["id"], c, status="mastered", attempts_inc=1, score=sc, db_path=db_path)
        record_quiz_attempt(priya["id"], c, sc, 5, True, [], "offline", db_path)
    award_xp(priya["id"], 420, db_path)

    # Divya: flagged after 2 failed retries on loops (office-hours support needed)
    update_concept_mastery(divya["id"], "variables", status="mastered", attempts_inc=1, score=4, db_path=db_path)
    update_concept_mastery(divya["id"], "conditions", status="mastered", attempts_inc=1, score=4, db_path=db_path)
    update_concept_mastery(
        divya["id"], "loops", status="weak", attempts_inc=3, failures_inc=3,
        retries_used=2, score=2, flagged_for_faculty=True, db_path=db_path,
    )
    record_quiz_attempt(divya["id"], "variables", 4, 5, True, [], "offline", db_path)
    record_quiz_attempt(divya["id"], "conditions", 4, 5, True, ["OR_VS_AND_RANGE"], "offline", db_path)
    record_quiz_attempt(divya["id"], "loops", 1, 5, False, ["OFF_BY_ONE_RANGE", "ACCUMULATOR_IN_LOOP"], "offline", db_path)
    record_quiz_attempt(divya["id"], "loops", 2, 5, False, ["OFF_BY_ONE_RANGE", "CONTINUE_AS_BREAK"], "offline", db_path)
    record_quiz_attempt(divya["id"], "loops", 2, 5, False, ["OFF_BY_ONE_RANGE"], "offline", db_path)
    award_xp(divya["id"], 120, db_path)

    # Karthik: low attendance (<65% in 14d) + weak conditions
    update_concept_mastery(karthik["id"], "variables", status="mastered", attempts_inc=1, score=4, db_path=db_path)
    update_concept_mastery(karthik["id"], "conditions", status="weak", attempts_inc=1, failures_inc=1, score=2, db_path=db_path)
    record_quiz_attempt(karthik["id"], "variables", 4, 5, True, [], "offline", db_path)
    record_quiz_attempt(karthik["id"], "conditions", 2, 5, False, ["ELIF_ORDER_BUG", "OR_PRECEDENCE_BUG"], "offline", db_path)
    award_xp(karthik["id"], 90, db_path)

    upsert_check_in_flag(
        arun["id"], "THREE_MISSED_LECTURES",
        "Missed 3 consecutive lectures before returning. Warm-up catch-up plan recommended.",
        db_path=db_path,
    )
    upsert_check_in_flag(
        divya["id"], "THREE_CONCEPT_FAILS",
        "Reached 3 failed attempts on 'loops' (range bounds & accumulators). Office-hours review suggested.",
        db_path=db_path,
    )
    upsert_check_in_flag(
        karthik["id"], "LOW_ATTENDANCE_14D",
        "14-day lecture attendance is 7/14 (50%). Supportive advisor check-in suggested.",
        db_path=db_path,
    )

    for mid in ("m1_debugging", "m2_git_hygiene", "m3_docs_search", "m4_ai_ethics", "m5_study_sprint", "m6_phishing"):
        record_module_progress(priya["id"], mid, "completed", 100, True, db_path)
    record_module_progress(arun["id"], "m1_debugging", "completed", 100, True, db_path)
    record_module_progress(arun["id"], "m2_git_hygiene", "completed", 100, True, db_path)
    record_module_progress(arun["id"], "m3_docs_search", "completed", 100, True, db_path)

    record_agent_trace(
        "demo-seed", arun["id"], "continuity",
        "Missed 3 lectures; bridged recursion review before diagnostic quiz.",
        target_concept="recursion", mode="replay", latency_ms=390, db_path=db_path,
    )
    record_agent_trace(
        "demo-seed", divya["id"], "faculty_assistant",
        "Retry limit (2) reached on loops; paused auto-quizzes and alerted faculty.",
        target_concept="loops", mode="offline", latency_ms=14, db_path=db_path,
    )

    save_advisor_draft(
        divya["id"],
        "en",
        "Quick office-hours invitation — Python Loops",
        "Hi there! Great job staying consistent with variables and conditions this week. "
        "I noticed loops (especially range bounds and accumulators) gave you a tough run — "
        "feel free to drop by Thursday office hours so we can trace a couple of examples together!",
        db_path=db_path,
    )
    return True


if __name__ == "__main__":
    created = seed_demo_data()
    print("Seeded college demo data." if created else "Database already populated; skipped seed.")
