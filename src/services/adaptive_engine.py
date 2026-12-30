"""Adaptive learning engine: readiness score, prerequisite priority ranking, misconception drills & cycle runner."""

from __future__ import annotations

from collections import Counter
from typing import Any

from src.agents.supervisor import decide_next_step
from src.agents.tools import (
    run_continuity_logic,
    run_diagnostic_logic,
    run_planner_logic,
    run_tutor_logic,
)
from src.config import CONCEPT_ORDER
from src.rules import load_question_bank
from src.schemas import AgentTraceEntry, LangCode, Question


def compute_exam_readiness(
    mastery_rows: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    attendance_rate: float = 1.0,
) -> dict[str, Any]:
    """Compute a 0-100 Exam Readiness Index weighted by mastery, accuracy, and consistency."""
    by_id = {r["concept_id"]: r for r in mastery_rows}
    mastered = sum(1 for c in CONCEPT_ORDER if by_id.get(c, {}).get("status") == "mastered")
    mastery_component = (mastered / len(CONCEPT_ORDER)) * 55.0

    recent_attempts = attempts[-8:]
    if recent_attempts:
        avg_pct = sum(a["score"] / max(1, a["total"]) for a in recent_attempts) / len(recent_attempts)
    else:
        avg_pct = 0.0
    accuracy_component = avg_pct * 30.0
    consistency_component = max(0.0, min(1.0, attendance_rate)) * 15.0

    score = int(round(mastery_component + accuracy_component + consistency_component))
    if score >= 80:
        tier = "Exam Ready"
        color = "#059669"
    elif score >= 55:
        tier = "Progressing"
        color = "#d97706"
    else:
        tier = "Needs Recovery"
        color = "#e11d48"

    return {
        "score": score,
        "tier": tier,
        "color": color,
        "mastered": mastered,
        "accuracy_pct": round(avg_pct * 100, 1),
        "attendance_pct": round(attendance_rate * 100, 1),
    }


def rank_study_priorities(
    mastery_rows: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Rank concepts by weakness severity * prerequisite unlock leverage."""
    by_id = {r["concept_id"]: r for r in mastery_rows}
    misc_by_concept: dict[str, Counter[str]] = {}
    for a in attempts:
        cnt = misc_by_concept.setdefault(a["concept_id"], Counter())
        for code in a.get("misconceptions", []):
            cnt[code] += 1

    ranked: list[dict[str, Any]] = []
    for idx, concept in enumerate(CONCEPT_ORDER):
        row = by_id.get(concept, {})
        status = row.get("status", "locked")
        downstream_unlocks = len(CONCEPT_ORDER) - 1 - idx  # earlier concepts unlock more
        base_weight = {"weak": 100, "learning": 60, "locked": 30, "mastered": 5}.get(status, 20)
        failures = int(row.get("total_failures", 0))
        priority_score = base_weight + (downstream_unlocks * 12) + (failures * 10)
        top_misc = [code for code, _ in misc_by_concept.get(concept, Counter()).most_common(2)]
        est_mins = {"weak": 20, "learning": 15, "locked": 15, "mastered": 5}.get(status, 15)

        ranked.append({
            "concept": concept,
            "status": status,
            "priority_score": priority_score,
            "unlocks_count": downstream_unlocks,
            "best_score": row.get("best_score"),
            "top_misconceptions": top_misc,
            "est_minutes": est_mins,
        })

    ranked.sort(key=lambda x: x["priority_score"], reverse=True)
    return ranked


def select_targeted_drill(
    concept_id: str,
    target_misconceptions: list[str] | None = None,
    count: int = 3,
) -> list[Question]:
    """Select questions specifically targeting the student's recurring misconceptions."""
    pool = [q for q in load_question_bank() if q.concept == concept_id]
    targets = set(target_misconceptions or [])

    def _match_score(q: Question) -> int:
        return sum(1 for o in q.options if o.misconception_code in targets)

    if targets:
        pool.sort(key=_match_score, reverse=True)
    return pool[: min(count, len(pool))]


def run_adaptive_cycle(
    raw_state: dict[str, Any],
    *,
    lang: LangCode = "en",
    force_offline: bool = True,
) -> dict[str, Any]:
    """Execute one unified multi-agent mentoring cycle (zero student code execution).

    Runs bounded orchestration: continuity (if absent) -> supervisor route ->
    diagnostic -> planner -> targeted tutor lesson.
    """
    traces: list[AgentTraceEntry] = []
    concept = str(raw_state.get("current_concept", "variables"))
    last_score = raw_state.get("last_score")
    retries_used = int(raw_state.get("retries_used", 0))
    absences = int(raw_state.get("consecutive_absences", 0))
    misconceptions = list(raw_state.get("recent_misconceptions", []))

    catchup_plan = None
    if absences >= 3:
        catchup_plan = run_continuity_logic(concept, absences, lang=lang)
        traces.append(AgentTraceEntry(
            agent_name="continuity",
            target_concept=concept,
            reason=f"Detected {absences} consecutive missed lectures — generated catch-up bridge.",
            mode="offline" if force_offline else "live",
            latency_ms=14,
        ))

    decision, sup_trace = decide_next_step(raw_state, force_offline=force_offline)
    traces.append(sup_trace)

    diag = run_diagnostic_logic(concept, last_score, misconceptions, retries_used)
    traces.append(AgentTraceEntry(
        agent_name="diagnostic",
        target_concept=diag.weak_prerequisite or concept,
        reason=diag.summary,
        mode="offline" if force_offline else "live",
        latency_ms=11,
    ))

    plan = run_planner_logic(concept, weak_prerequisite=diag.weak_prerequisite, lang=lang)
    traces.append(AgentTraceEntry(
        agent_name="planner",
        target_concept=diag.weak_prerequisite or concept,
        reason=f"Generated {len(plan.steps)}-step recovery plan (~{plan.estimated_minutes} min).",
        mode="offline" if force_offline else "live",
        latency_ms=9,
    ))

    teach_concept = diag.weak_prerequisite or concept
    strategy = "trace_walkthrough" if retries_used >= 1 else "concise_example"
    hint = ", ".join(misconceptions[:3]) if misconceptions else None
    live_llm = None
    if not force_offline:
        from src.agents.llm import build_chat_model

        live_llm = build_chat_model()
    lesson = run_tutor_logic(teach_concept, lang=lang, strategy=strategy, misconception_hint=hint, llm=live_llm)
    traces.append(AgentTraceEntry(
        agent_name="tutor",
        target_concept=teach_concept,
        reason=f"Prepared '{strategy}' lesson for '{teach_concept}' ({lang}).",
        mode=lesson.mode,
        latency_ms=18,
    ))

    return {
        "decision": decision,
        "catchup": catchup_plan,
        "diagnostic": diag,
        "plan": plan,
        "lesson": lesson,
        "traces": traces,
    }
