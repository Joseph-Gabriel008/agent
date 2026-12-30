"""Deterministic rule-based router replacing the LLM Supervisor in Offline Mode."""

from __future__ import annotations

from src.config import CONSECUTIVE_ABSENCE_THRESHOLD, PASS_MARK
from src.rules import get_previous_concept
from src.schemas import SafeLLMContext, SupervisorDecision


def route_offline(context: SafeLLMContext) -> SupervisorDecision:
    if context.faculty_requested_summary:
        return SupervisorDecision(
            next_agent="faculty_assistant",
            target_concept=context.current_concept,
            reason="Faculty requested an academic summary and advisor email draft.",
            strategy="faculty_review",
            mode="offline",
        )

    if context.needs_study_module:
        return SupervisorDecision(
            next_agent="study_coach",
            target_concept=None,
            reason="Student opened an engineering readiness module; guiding step by step.",
            strategy="study_module",
            mode="offline",
        )

    if (
        context.retries_used >= context.max_retries
        and context.last_score is not None
        and context.last_score < PASS_MARK
    ):
        return SupervisorDecision(
            next_agent="faculty_assistant",
            target_concept=context.current_concept,
            reason=f"Reached {context.max_retries} failed retries on '{context.current_concept}'; pausing quizzes and flagging office hours.",
            strategy="escalate",
            mode="offline",
        )

    if context.consecutive_absences >= CONSECUTIVE_ABSENCE_THRESHOLD and context.last_score is None:
        return SupervisorDecision(
            next_agent="continuity",
            target_concept=context.current_concept,
            reason=f"Missed {context.consecutive_absences} consecutive lectures; building catch-up bridge before testing.",
            strategy="catch_up",
            mode="offline",
        )

    if context.last_score is not None and context.last_score < PASS_MARK:
        prev = get_previous_concept(context.current_concept)
        if prev and not context.weak_concept:
            return SupervisorDecision(
                next_agent="diagnostic",
                target_concept=prev,
                reason=f"Score {context.last_score}/{context.quiz_total} (<70%) on '{context.current_concept}'; checking prerequisite '{prev}'.",
                strategy="backtrack",
                mode="offline",
            )
        target = context.weak_concept or context.current_concept
        strategy = "trace_walkthrough" if context.retries_used >= 1 else "concise_example"
        return SupervisorDecision(
            next_agent="tutor",
            target_concept=target,
            reason=f"Re-teaching '{target}' via '{strategy}' to resolve misconceptions.",
            strategy=strategy,
            mode="offline",
        )

    if context.weak_concept:
        strategy = "trace_walkthrough" if context.retries_used >= 1 else "concise_example"
        return SupervisorDecision(
            next_agent="planner",
            target_concept=context.weak_concept,
            reason=f"Weak prerequisite '{context.weak_concept}' identified; building focused recovery plan.",
            strategy=strategy,
            mode="offline",
        )

    if len(context.mastered_concepts) >= 5:
        return SupervisorDecision(
            next_agent="resource",
            target_concept=context.current_concept,
            reason="All 5 core concepts mastered! Ready to generate exam revision packet.",
            strategy="revision",
            mode="offline",
        )

    if context.last_score is not None and context.last_score >= PASS_MARK:
        return SupervisorDecision(
            next_agent="evaluator",
            target_concept=context.current_concept,
            reason=f"Ready to assess '{context.current_concept}' with a 5-question diagnostic check.",
            strategy="standard",
            mode="offline",
        )

    return SupervisorDecision(
        next_agent="tutor",
        target_concept=context.current_concept,
        reason=f"Starting '{context.current_concept}' with a concise explanation and code example.",
        strategy="concise_example",
        mode="offline",
    )
