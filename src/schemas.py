"""Pydantic schemas for strict structured outputs across GapFinder AI."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

AgentName = Literal[
    "diagnostic",
    "planner",
    "tutor",
    "evaluator",
    "continuity",
    "study_coach",
    "resource",
    "faculty_assistant",
    "complete",
]

ConceptStatus = Literal["locked", "weak", "learning", "mastered"]
RunMode = Literal["live", "offline", "replay"]
LangCode = Literal["en", "tanglish"]
FlagCode = Literal[
    "LOW_ATTENDANCE_14D",
    "THREE_MISSED_LECTURES",
    "THREE_CONCEPT_FAILS",
]


class SafeLLMContext(BaseModel):
    """Privacy-filtered snapshot sent to the LLM. Contains NO names, passwords, or attendance logs."""

    learner_token: str = Field(..., description="Anonymous ID such as CS-01")
    lang: LangCode = "en"
    current_concept: str
    weak_concept: str | None = None
    mastered_concepts: list[str] = Field(default_factory=list)
    last_score: int | None = None
    quiz_total: int = 5
    retries_used: int = 0
    max_retries: int = 2
    recent_misconceptions: list[str] = Field(default_factory=list)
    consecutive_absences: int = 0
    needs_study_module: bool = False
    faculty_requested_summary: bool = False
    available_agents: list[str] = Field(default_factory=list)


class SupervisorDecision(BaseModel):
    """Structured routing decision emitted by the Supervisor or Offline Router."""

    next_agent: AgentName
    target_concept: str | None = None
    reason: str = Field(..., min_length=4, max_length=240)
    strategy: str = Field(
        default="concise_example",
        description="Action strategy (e.g. concise_example, trace_walkthrough, backtrack, catch_up, escalate)",
    )
    mode: RunMode = "offline"


class AgentTraceEntry(BaseModel):
    """One row shown in the live Agent Trace panel and persisted in SQLite."""

    agent_name: AgentName
    reason: str
    target_concept: str | None = None
    mode: RunMode = "offline"
    latency_ms: int = 0
    timestamp: str = ""
    rejected_original: str | None = None


class MCQOption(BaseModel):
    """Single multiple-choice option tagged with the misconception it reveals."""

    id: Literal["A", "B", "C", "D"]
    text: str
    misconception_code: str | None = None
    feedback_en: str = ""
    feedback_tanglish: str = ""


class Question(BaseModel):
    """Verified college-level MCQ item (no student code execution required)."""

    id: str
    concept: str
    difficulty: Literal["core", "applied"] = "core"
    prompt: str
    code_snippet: str = ""
    options: list[MCQOption] = Field(..., min_length=4, max_length=4)
    correct_option: Literal["A", "B", "C", "D"]
    hint_en: str = ""
    hint_tanglish: str = ""


class QuizGradeResult(BaseModel):
    """Deterministic grading output computed strictly in Python."""

    concept: str
    score: int
    total: int
    passed: bool
    percent: float
    missed_questions: list[str] = Field(default_factory=list)
    misconception_codes: list[str] = Field(default_factory=list)
    explanations_en: list[str] = Field(default_factory=list)
    explanations_tanglish: list[str] = Field(default_factory=list)


class LessonPlan(BaseModel):
    """Concise college-level explanation with one concrete code example."""

    concept: str
    title: str
    explanation: str
    code_example: str
    takeaway: str
    strategy: str = "concise_example"
    lang: LangCode = "en"
    mode: RunMode = "offline"


class LearningPath(BaseModel):
    """Focused study path of at most 4 actionable steps."""

    goal_concept: str
    weak_prerequisite: str | None = None
    steps: list[str] = Field(..., min_length=1, max_length=4)
    estimated_minutes: int = 15
    lang: LangCode = "en"


class DiagnosticReport(BaseModel):
    """Prerequisite gap diagnosis from assessment errors."""

    checked_concept: str
    weak_prerequisite: str | None
    summary: str
    recommended_action: Literal["teach_prerequisite", "reteach_current", "escalate_faculty"]


class CatchUpPlan(BaseModel):
    """Missed-lecture catch-up plan after consecutive absences."""

    days_missed: int
    welcome_message: str
    steps: list[str] = Field(..., min_length=1, max_length=4)
    focus_concept: str
    lang: LangCode = "en"


class StudyCoachTip(BaseModel):
    """Guidance for an academic readiness module."""

    module_id: str
    tip: str
    action_item: str
    lang: LangCode = "en"


class AdvisorEmailDraft(BaseModel):
    """Supportive check-in email drafted for faculty review (never auto-sent)."""

    learner_token: str
    lang: LangCode = "en"
    subject: str
    body: str
    requires_faculty_review: bool = True


class AcademicCheckInFlag(BaseModel):
    """Faculty-only supportive academic check-in flag."""

    student_id: str
    reason_code: FlagCode
    detail: str
    resolved: bool = False
    created_at: str = ""


class PeerMentorTip(BaseModel):
    """Tips for a senior student / TA guiding a peer."""

    concept: str
    lang: LangCode = "en"
    steps: list[str]
