"""Faculty analytics & CSV exports for GapFinder AI."""

from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import CONCEPT_ORDER
from src.db import (
    get_all_attendance,
    get_all_mastery,
    get_all_module_progress,
    get_quiz_attempts,
    list_check_in_flags,
    list_students,
    resolve_flag_by_code,
    upsert_check_in_flag,
)
from src.rules import compute_attendance_metrics, evaluate_check_in_flags


def _group_attendance_by_student(all_att: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in all_att:
        grouped.setdefault(row["student_id"], []).append({"date": row["date"], "status": row["status"]})
    return grouped


def sync_all_check_in_flags(db_path: Path | None = None, today: date | None = None) -> list[dict[str, Any]]:
    """Batch-recompute check-in flags and auto-resolve flags that no longer apply."""
    students = list_students(db_path)
    mastery_all = get_all_mastery(db_path)
    att_by_student = _group_attendance_by_student(get_all_attendance(db_path))

    by_student: dict[str, list[dict[str, Any]]] = {}
    for row in mastery_all:
        by_student.setdefault(row["student_id"], []).append(row)

    for s in students:
        sid = s["id"]
        att = att_by_student.get(sid, [])
        active_flags = evaluate_check_in_flags(sid, att, by_student.get(sid, []), today=today)
        active_codes = {f.reason_code for f in active_flags}
        for f in active_flags:
            upsert_check_in_flag(f.student_id, f.reason_code, f.detail, db_path=db_path)
        for code in ("LOW_ATTENDANCE_14D", "THREE_MISSED_LECTURES"):
            if code not in active_codes:
                resolve_flag_by_code(sid, code, db_path=db_path)

    return list_check_in_flags(include_resolved=False, db_path=db_path)


def build_faculty_summary(db_path: Path | None = None, today: date | None = None) -> dict[str, Any]:
    students = list_students(db_path)
    mastery = get_all_mastery(db_path)
    attempts = get_quiz_attempts(db_path=db_path)
    modules = get_all_module_progress(db_path=db_path)
    all_att = get_all_attendance(db_path=db_path)
    att_by_student = _group_attendance_by_student(all_att)
    mastery_by_student: dict[str, list[dict[str, Any]]] = {}
    for m in mastery:
        mastery_by_student.setdefault(m["student_id"], []).append(m)
    flags = list_check_in_flags(include_resolved=False, db_path=db_path)

    student_rows = []
    for s in students:
        sid = s["id"]
        s_mastery = mastery_by_student.get(sid, [])
        mastered_cnt = sum(1 for m in s_mastery if m["status"] == "mastered")
        weak_concepts = [m["concept_id"] for m in s_mastery if m["status"] == "weak"]
        att_stats = compute_attendance_metrics(att_by_student.get(sid, []), window_days=14, today=today)
        s_badges = sum(1 for d in modules if d["student_id"] == sid and d["badge_earned"])
        s_flags = [f["reason_code"] for f in flags if f["student_id"] == sid]
        student_rows.append(
            {
                "ID": sid,
                "Handle": s["nickname"],
                "Dept": s["department"],
                "Lang": s["lang"].upper(),
                "Mastered (/5)": mastered_cnt,
                "Weak Concepts": ", ".join(weak_concepts) or "None",
                "14d Attendance %": round(att_stats["attendance_rate"] * 100, 1),
                "XP": s["xp_points"],
                "Modules (/6)": s_badges,
                "Check-In Flags": ", ".join(s_flags) if s_flags else "—",
                "Demo": "Yes" if s["is_demo"] else "No",
            }
        )
    students_df = pd.DataFrame(student_rows)

    concept_rows = []
    for c in CONCEPT_ORDER:
        c_attempts = [a for a in attempts if a["concept_id"] == c]
        avg_score = round(sum(a["score"] for a in c_attempts) / len(c_attempts), 2) if c_attempts else 0.0
        pass_rate = round((sum(1 for a in c_attempts if a["passed"]) / len(c_attempts)) * 100, 1) if c_attempts else 0.0
        flagged_cnt = sum(1 for m in mastery if m["concept_id"] == c and m["flagged_for_faculty"])
        concept_rows.append(
            {
                "Concept": c,
                "Quizzes": len(c_attempts),
                "Avg Score (/5)": avg_score,
                "Pass Rate %": pass_rate,
                "Office-Hours Flags": flagged_cnt,
            }
        )
    concepts_df = pd.DataFrame(concept_rows)

    misc_counter: Counter[str] = Counter()
    for a in attempts:
        for code in a.get("misconceptions", []):
            misc_counter[code] += 1
    misconceptions_df = pd.DataFrame([{"Misconception Code": k, "Occurrences": v} for k, v in misc_counter.most_common(12)])

    progress_rows = [
        {
            "Student ID": m["student_id"],
            "Concept": m["concept_id"],
            "Before (/5)": m["baseline_score"],
            "Best (/5)": m["best_score"],
            "Gain": int(m["best_score"]) - int(m["baseline_score"]),
        }
        for m in mastery
        if m["baseline_score"] is not None
    ]
    progress_df = pd.DataFrame(progress_rows)

    return {
        "students_df": students_df,
        "concepts_df": concepts_df,
        "misconceptions_df": misconceptions_df,
        "progress_df": progress_df,
        "flags": flags,
        "attendance_count": len(all_att),
        "kpis": {
            "total_students": len(students_df),
            "active_flags": len(flags),
            "avg_attendance_pct": round(float(students_df["14d Attendance %"].mean()), 1) if not students_df.empty else 0.0,
            "avg_gain": round(float(progress_df["Gain"].mean()), 2) if not progress_df.empty else 0.0,
            "total_xp": int(students_df["XP"].sum()) if not students_df.empty else 0,
            "total_badges": int(students_df["Modules (/6)"].sum()) if not students_df.empty else 0,
        },
    }


def export_weekly_report_csv(db_path: Path | None = None, today: date | None = None) -> bytes:
    return build_faculty_summary(db_path=db_path, today=today)["students_df"].to_csv(index=False).encode("utf-8")


def export_misconceptions_csv(db_path: Path | None = None, today: date | None = None) -> bytes:
    return build_faculty_summary(db_path=db_path, today=today)["misconceptions_df"].to_csv(index=False).encode("utf-8")
