"""Tests for Supervisor validation, offline router parity, and replay mode."""

from src.agents.supervisor import decide_next_step, load_replay_demo
from src.agents.tools import build_supervisor_tools, run_planner_logic
from src.offline_router import route_offline
from src.rules import validate_supervisor_decision
from src.schemas import SafeLLMContext, SupervisorDecision


def test_supervisor_has_all_8_college_tools():
    names = [t.name for t in build_supervisor_tools()]
    assert names == [
        "diagnostic",
        "planner",
        "tutor",
        "evaluator",
        "continuity",
        "study_coach",
        "resource",
        "faculty_assistant",
    ]


def test_offline_router_absences_and_backtracking_and_escalation():
    ctx_abs = SafeLLMContext(learner_token="CS-01", current_concept="recursion", consecutive_absences=3)
    assert route_offline(ctx_abs).next_agent == "continuity"

    ctx_fail = SafeLLMContext(learner_token="CS-01", current_concept="recursion", last_score=2, retries_used=0)
    dec_fail = route_offline(ctx_fail)
    assert dec_fail.next_agent == "diagnostic"
    assert dec_fail.target_concept == "functions"

    ctx_esc = SafeLLMContext(learner_token="CS-01", current_concept="loops", last_score=1, retries_used=2, max_retries=2)
    assert route_offline(ctx_esc).next_agent == "faculty_assistant"


def test_validator_rejects_illegal_supervisor_moves():
    ctx = SafeLLMContext(learner_token="CS-03", current_concept="loops", last_score=2, retries_used=2, max_retries=2)
    fb = route_offline(ctx)
    illegal = SupervisorDecision(next_agent="evaluator", target_concept="loops", reason="Keep looping.", mode="live")
    final_dec, rejected = validate_supervisor_decision(illegal, ctx, fb)
    assert final_dec.next_agent == "faculty_assistant"
    assert rejected is not None

    ctx_abs = SafeLLMContext(learner_token="CS-01", current_concept="functions", consecutive_absences=3)
    fb_abs = route_offline(ctx_abs)
    bad_abs = SupervisorDecision(next_agent="evaluator", target_concept="functions", reason="Quiz now.", mode="live")
    dec_abs, rej_abs = validate_supervisor_decision(bad_abs, ctx_abs, fb_abs)
    assert dec_abs.next_agent == "continuity"
    assert rej_abs is not None


def test_decide_next_step_api_error_graceful_fallback():
    class BrokenAgent:
        def invoke(self, *args, **kwargs):
            raise RuntimeError("429 rate limit")

    dec, trace = decide_next_step(
        {"student_id": "CS-01", "nickname": "PrivateName", "current_concept": "recursion", "last_score": 2},
        force_offline=False,
        supervisor_agent=BrokenAgent(),
    )
    assert dec.next_agent == "diagnostic"
    assert trace.mode == "offline"
    assert "PrivateName" not in trace.reason


def test_planner_returns_at_most_4_steps_and_replay_valid():
    plan = run_planner_logic("recursion", weak_prerequisite="functions", lang="tanglish")
    assert 1 <= len(plan.steps) <= 4
    replay = load_replay_demo()
    agents = [s["agent_name"] for s in replay["steps"]]
    assert "continuity" in agents and "diagnostic" in agents and "planner" in agents and "tutor" in agents
