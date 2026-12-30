"""Deterministic Python rule engine for GapFinder AI (never trust LLM for grading or limits)."""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from src.config import (
    CONCEPT_CHAIN_PATH,
    CONCEPT_FAILURE_FLAG_THRESHOLD,
    CONCEPT_ORDER,
    CONSECUTIVE_ABSENCE_THRESHOLD,
    LOW_ATTENDANCE_THRESHOLD,
    MAX_RETRIES_PER_CONCEPT,
    PASS_MARK,
    QUESTIONS_PATH,
    QUIZ_LENGTH,
)
from src.schemas import (
    AcademicCheckInFlag,
    Question,
    QuizGradeResult,
    SafeLLMContext,
    SupervisorDecision,
)
from src.security import scrub_harmful_labels


from functools import lru_cache


@lru_cache(maxsize=4)
def _read_json_cached(path_str: str) -> dict[str, Any]:
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


def load_concept_chain(path: Path | None = None) -> list[dict[str, Any]]:
    target = str(Path(path or CONCEPT_CHAIN_PATH).resolve())
    return list(_read_json_cached(target)["chain"])


def load_question_bank(path: Path | None = None) -> list[Question]:
    target = str(Path(path or QUESTIONS_PATH).resolve())
    return [Question(**q) for q in _read_json_cached(target)["questions"]]


def get_previous_concept(concept_id: str) -> str | None:
    if concept_id not in CONCEPT_ORDER:
        return None
    idx = CONCEPT_ORDER.index(concept_id)
    return CONCEPT_ORDER[idx - 1] if idx > 0 else None


def get_next_concept(concept_id: str) -> str | None:
    if concept_id not in CONCEPT_ORDER:
        return None
    idx = CONCEPT_ORDER.index(concept_id)
    return CONCEPT_ORDER[idx + 1] if idx < len(CONCEPT_ORDER) - 1 else None


def select_quiz_questions(
    concept_id: str,
    count: int = QUIZ_LENGTH,
    seed: int | None = None,
    questions: list[Question] | None = None,
) -> list[Question]:
    bank = questions if questions is not None else load_question_bank()
    pool = [q for q in bank if q.concept == concept_id]
    if len(pool) < count:
        raise ValueError(f"Not enough questions for concept '{concept_id}': need {count}, found {len(pool)}")
    return random.Random(seed).sample(pool, count)


def grade_quiz(concept_id: str, questions: list[Question], answers: dict[str, str]) -> QuizGradeResult:
    """Strictly grade quiz in Python (never executes student code)."""
    total = len(questions)
    score = 0
    missed: list[str] = []
    misconceptions: list[str] = []
    expl_en: list[str] = []
    expl_ta: list[str] = []

    for q in questions:
        chosen = (answers.get(q.id) or "").strip().upper()
        if chosen == q.correct_option:
            score += 1
        else:
            missed.append(q.id)
            opt = next((o for o in q.options if o.id == chosen), None)
            if opt and opt.misconception_code:
                misconceptions.append(opt.misconception_code)
                expl_en.append(f"{q.id} (`{opt.misconception_code}`): {opt.feedback_en}")
                expl_ta.append(f"{q.id} (`{opt.misconception_code}`): {opt.feedback_tanglish}")
            else:
                misconceptions.append("UNANSWERED")
                expl_en.append(f"{q.id}: Unanswered — Hint: {q.hint_en}")
                expl_ta.append(f"{q.id}: Answer select pannala — Hint: {q.hint_tanglish}")

    required = PASS_MARK if total == QUIZ_LENGTH else max(1, int(total * 0.7 + 0.5))
    passed = score >= required
    percent = round((score / total) * 100.0, 1) if total else 0.0

    return QuizGradeResult(
        concept=concept_id,
        score=score,
        total=total,
        passed=passed,
        percent=percent,
        missed_questions=missed,
        misconception_codes=misconceptions,
        explanations_en=expl_en,
        explanations_tanglish=expl_ta,
    )


def evaluate_retry_outcome(concept_id: str, current_retries_used: int, passed: bool) -> dict[str, Any]:
    if passed:
        return {
            "new_status": "mastered",
            "new_retries_used": 0,
            "flag_for_faculty": False,
            "unlock_next": get_next_concept(concept_id),
            "trace_back_to": None,
        }

    next_retries = current_retries_used + 1
    if next_retries > MAX_RETRIES_PER_CONCEPT:
        return {
            "new_status": "weak",
            "new_retries_used": MAX_RETRIES_PER_CONCEPT,
            "flag_for_faculty": True,
            "unlock_next": None,
            "trace_back_to": None,
        }

    return {
        "new_status": "weak",
        "new_retries_used": next_retries,
        "flag_for_faculty": False,
        "unlock_next": None,
        "trace_back_to": get_previous_concept(concept_id),
    }


def compute_attendance_metrics(records: list[dict[str, Any]], window_days: int = 14, today: date | None = None) -> dict[str, Any]:
    end = today or date.today()
    start = end - timedelta(days=window_days - 1)
    status_by_day = {
        r["date"]: r["status"]
        for r in records
        if start.isoformat() <= r["date"] <= end.isoformat()
    }
    total_marked = len(status_by_day)
    present_days = sum(1 for s in status_by_day.values() if s == "present")
    rate = (present_days / total_marked) if total_marked else 1.0

    consecutive_absences = 0
    for day_str in sorted(status_by_day.keys(), reverse=True):
        if status_by_day[day_str] == "absent":
            consecutive_absences += 1
        else:
            break

    prior_absences = 0
    for day_str in sorted((d for d in status_by_day if d < end.isoformat()), reverse=True):
        if status_by_day[day_str] == "absent":
            prior_absences += 1
        else:
            break

    return {
        "window_days": window_days,
        "total_marked": total_marked,
        "present_days": present_days,
        "attendance_rate": round(rate, 3),
        "consecutive_absences": max(consecutive_absences, prior_absences),
    }


def evaluate_check_in_flags(
    student_id: str,
    attendance_records: list[dict[str, Any]],
    mastery_rows: list[dict[str, Any]],
    today: date | None = None,
) -> list[AcademicCheckInFlag]:
    flags: list[AcademicCheckInFlag] = []
    metrics = compute_attendance_metrics(attendance_records, window_days=14, today=today)

    if metrics["total_marked"] >= 5 and metrics["attendance_rate"] < LOW_ATTENDANCE_THRESHOLD:
        pct = round(metrics["attendance_rate"] * 100)
        flags.append(
            AcademicCheckInFlag(
                student_id=student_id,
                reason_code="LOW_ATTENDANCE_14D",
                detail=scrub_harmful_labels(
                    f"14-day lecture attendance is {metrics['present_days']}/{metrics['total_marked']} ({pct}%). "
                    "Supportive advisor check-in suggested."
                ),
            )
        )

    if metrics["consecutive_absences"] >= CONSECUTIVE_ABSENCE_THRESHOLD:
        flags.append(
            AcademicCheckInFlag(
                student_id=student_id,
                reason_code="THREE_MISSED_LECTURES",
                detail=scrub_harmful_labels(
                    f"Missed {metrics['consecutive_absences']} consecutive lectures. Catch-up study bridge recommended."
                ),
            )
        )

    for row in mastery_rows:
        if int(row.get("total_failures", 0)) >= CONCEPT_FAILURE_FLAG_THRESHOLD:
            flags.append(
                AcademicCheckInFlag(
                    student_id=student_id,
                    reason_code="THREE_CONCEPT_FAILS",
                    detail=scrub_harmful_labels(
                        f"Reached {row['total_failures']} failed attempts on '{row['concept_id']}'. "
                        "1-on-1 office-hours walkthrough recommended."
                    ),
                )
            )
            break
    return flags


def validate_supervisor_decision(
    decision: SupervisorDecision,
    context: SafeLLMContext,
    fallback_decision: SupervisorDecision,
) -> tuple[SupervisorDecision, str | None]:
    if (
        context.retries_used >= context.max_retries
        and context.last_score is not None
        and context.last_score < PASS_MARK
        and decision.next_agent not in ("faculty_assistant", "resource")
    ):
        return (
            fallback_decision,
            f"Blocked '{decision.next_agent}': retry limit ({context.max_retries}) reached; escalating to faculty_assistant.",
        )

    if decision.target_concept and decision.target_concept not in CONCEPT_ORDER:
        return fallback_decision, f"Blocked invalid concept '{decision.target_concept}'."

    if (
        context.consecutive_absences >= CONSECUTIVE_ABSENCE_THRESHOLD
        and context.last_score is None
        and decision.next_agent == "evaluator"
    ):
        return (
            fallback_decision,
            "Blocked jumping directly to quiz after 3+ missed lectures; continuity bridge must run first.",
        )

    if (
        decision.next_agent == "faculty_assistant"
        and not context.faculty_requested_summary
        and context.retries_used < context.max_retries
        and context.consecutive_absences < CONSECUTIVE_ABSENCE_THRESHOLD
    ):
        return fallback_decision, "Blocked premature escalation to faculty_assistant."

    return decision.model_copy(update={"reason": scrub_harmful_labels(decision.reason)}), None


def compute_current_concept(mastery_rows: list[dict[str, Any]]) -> str:
    by_id = {r["concept_id"]: r for r in mastery_rows}
    for c in CONCEPT_ORDER:
        if by_id.get(c, {}).get("status") == "weak":
            return c
    for c in CONCEPT_ORDER:
        if by_id.get(c, {}).get("status") == "learning":
            return c
    for c in CONCEPT_ORDER:
        if by_id.get(c, {}).get("status") != "mastered":
            return c
    return CONCEPT_ORDER[-1]
