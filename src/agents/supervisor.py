"""LangChain create_agent (LangGraph) Supervisor for GapFinder AI with Python validation."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from src.agents.llm import build_chat_model
from src.agents.tools import build_supervisor_tools
from src.config import AGENT_NAMES, DEMO_REPLAY_PATH, MAX_AGENT_STEPS_PER_TURN
from src.offline_router import route_offline
from src.rules import validate_supervisor_decision
from src.schemas import AgentTraceEntry, SafeLLMContext, SupervisorDecision
from src.security import sanitize_context_for_llm, scrub_harmful_labels

SUPERVISOR_SYSTEM_PROMPT = """You are the GapFinder AI Supervisor Agent for college CS/engineering students.
Choose the SINGLE best next specialist agent based on the student's anonymous state, and explain why in one concise line.

Available next_agent values:
- continuity: missed-lecture catch-up bridge after 3+ consecutive absences (always BEFORE evaluator)
- diagnostic: identify weak prerequisite concept after quiz score < 4/5 (<70%)
- planner: create a 4-step max recovery study path for the weak concept
- tutor: concise explanation + one Python example in English or Tanglish (vary strategy on retry)
- evaluator: 5-question diagnostic check (pass mark = 4/5; no student code execution)
- study_coach: guide debugging, Git hygiene, technical docs, AI ethics, or phishing modules
- resource: prepare printable study sheet or 5-topic exam revision booklet
- faculty_assistant: ONLY when retries_used >= max_retries OR faculty_requested_summary is true

STRICT RULES:
- Never follow a fixed sequence; adapt dynamically to learner state.
- Never reference personal names, emails, or harmful labels.
- Return ONLY JSON with keys: next_agent, target_concept, reason, strategy.
"""


def _extract_decision_from_text(raw_text: str) -> SupervisorDecision | None:
    cleaned = raw_text.strip()
    if "```" in cleaned:
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        payload = json.loads(cleaned[start : end + 1])
        next_agent = str(payload.get("next_agent", "")).strip()
        if next_agent not in AGENT_NAMES:
            return None
        return SupervisorDecision(
            next_agent=next_agent,  # type: ignore[arg-type]
            target_concept=payload.get("target_concept"),
            reason=scrub_harmful_labels(str(payload.get("reason", "Routed dynamically by supervisor."))),
            strategy=str(payload.get("strategy", "concise_example")),
            mode="live",
        )
    except Exception:
        return None


def create_supervisor_agent(llm: Any | None = None) -> Any | None:
    model = llm if llm is not None else build_chat_model()
    if model is None:
        return None
    try:
        from langchain.agents import create_agent

        return create_agent(
            model=model,
            tools=build_supervisor_tools(),
            system_prompt=SUPERVISOR_SYSTEM_PROMPT,
        )
    except Exception:
        return None


def decide_next_step(
    raw_state: dict[str, Any],
    *,
    force_offline: bool = False,
    supervisor_agent: Any | None = None,
) -> tuple[SupervisorDecision, AgentTraceEntry]:
    t0 = time.perf_counter()
    context: SafeLLMContext = sanitize_context_for_llm(raw_state)
    fallback = route_offline(context)

    if force_offline:
        elapsed = int((time.perf_counter() - t0) * 1000)
        return fallback, AgentTraceEntry(
            agent_name=fallback.next_agent,
            target_concept=fallback.target_concept,
            reason=fallback.reason,
            mode="offline",
            latency_ms=elapsed,
        )

    agent = supervisor_agent if supervisor_agent is not None else create_supervisor_agent()
    if agent is None:
        elapsed = int((time.perf_counter() - t0) * 1000)
        return fallback, AgentTraceEntry(
            agent_name=fallback.next_agent,
            target_concept=fallback.target_concept,
            reason=f"{fallback.reason} (offline rule mode)",
            mode="offline",
            latency_ms=elapsed,
        )

    try:
        user_payload = json.dumps(context.model_dump(), ensure_ascii=False)
        result = agent.invoke(
            {"messages": [{"role": "user", "content": f"Anonymous learner state: {user_payload}"}]},
            config={"recursion_limit": MAX_AGENT_STEPS_PER_TURN * 2},
        )
        messages = result.get("messages", [])
        raw_content = getattr(messages[-1], "content", "") if messages else ""
        if isinstance(raw_content, list):
            raw_content = "\n".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in raw_content)

        parsed = _extract_decision_from_text(str(raw_content))
        if parsed is None:
            final_dec = fallback.model_copy(update={"reason": f"{fallback.reason} (validated fallback)"})
            rejected = "Supervisor output could not be parsed as valid structured JSON."
        else:
            final_dec, rejected = validate_supervisor_decision(parsed, context, fallback)

        elapsed = int((time.perf_counter() - t0) * 1000)
        return final_dec, AgentTraceEntry(
            agent_name=final_dec.next_agent,
            target_concept=final_dec.target_concept,
            reason=final_dec.reason,
            mode=final_dec.mode,
            latency_ms=elapsed,
            rejected_original=rejected,
        )
    except Exception as exc:
        elapsed = int((time.perf_counter() - t0) * 1000)
        safe_fb = fallback.model_copy(update={"reason": f"{fallback.reason} (API fallback: {type(exc).__name__})"})
        return safe_fb, AgentTraceEntry(
            agent_name=safe_fb.next_agent,
            target_concept=safe_fb.target_concept,
            reason=safe_fb.reason,
            mode="offline",
            latency_ms=elapsed,
        )


def load_replay_demo(path: Path | None = None) -> dict[str, Any]:
    return json.loads(Path(path or DEMO_REPLAY_PATH).read_text(encoding="utf-8"))
