"""Tests for adaptive readiness engine, priority queue, targeted drills, code tracer, and SVG map."""

from src.services.adaptive_engine import (
    compute_exam_readiness,
    rank_study_priorities,
    run_adaptive_cycle,
    select_targeted_drill,
)
from src.services.code_tracer import get_trace
from src.ui.trace_panel import build_concept_svg


def test_exam_readiness_and_priority_ranking():
    mastery = [
        {"concept_id": "variables", "status": "mastered", "best_score": 5, "total_failures": 0},
        {"concept_id": "conditions", "status": "mastered", "best_score": 4, "total_failures": 0},
        {"concept_id": "loops", "status": "weak", "best_score": 2, "total_failures": 2},
        {"concept_id": "functions", "status": "locked", "best_score": None, "total_failures": 0},
        {"concept_id": "recursion", "status": "locked", "best_score": None, "total_failures": 0},
    ]
    attempts = [
        {"concept_id": "loops", "score": 2, "total": 5, "misconceptions": ["OFF_BY_ONE_RANGE"]},
        {"concept_id": "variables", "score": 5, "total": 5, "misconceptions": []},
    ]
    readiness = compute_exam_readiness(mastery, attempts, attendance_rate=0.9)
    assert 0 <= readiness["score"] <= 100
    assert readiness["mastered"] == 2

    ranked = rank_study_priorities(mastery, attempts)
    assert ranked[0]["concept"] == "loops"
    assert "OFF_BY_ONE_RANGE" in ranked[0]["top_misconceptions"]


def test_targeted_drill_prioritizes_matching_misconceptions():
    drill = select_targeted_drill("loops", ["OFF_BY_ONE_RANGE"], count=3)
    assert len(drill) == 3
    all_codes = [o.misconception_code for q in drill for o in q.options]
    assert "OFF_BY_ONE_RANGE" in all_codes


def test_adaptive_cycle_orchestrates_multiple_agents():
    cycle = run_adaptive_cycle(
        {
            "student_id": "CS-01",
            "lang": "tanglish",
            "current_concept": "recursion",
            "last_score": 2,
            "retries_used": 1,
            "recent_misconceptions": ["MISSING_BASE_CASE"],
            "consecutive_absences": 3,
        },
        lang="tanglish",
        force_offline=True,
    )
    agents = [t.agent_name for t in cycle["traces"]]
    assert "continuity" in agents
    assert "diagnostic" in agents
    assert "planner" in agents
    assert "tutor" in agents
    assert cycle["diagnostic"].weak_prerequisite == "functions"
    assert 1 <= len(cycle["plan"].steps) <= 4
    assert cycle["lesson"].lang == "tanglish"


def test_code_tracer_and_svg_graph():
    for c in ("variables", "conditions", "loops", "functions", "recursion"):
        tr = get_trace(c)
        assert len(tr["code"]) >= 3 and len(tr["steps"]) >= 4
        for step in tr["steps"]:
            assert 0 <= step["line"] < len(tr["code"])

    svg = build_concept_svg(
        [{"concept_id": "variables", "status": "mastered", "best_score": 5}],
        highlight_concept="variables",
    )
    assert svg.startswith("<svg") and "Variables" in svg and "5/5" in svg
