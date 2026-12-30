"""Eight specialist subagent tools for GapFinder AI (college CS & academics)."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from src.config import CONCEPT_ORDER, FALLBACK_LESSONS_PATH, MAX_PLAN_STEPS
from src.rules import get_previous_concept
from src.schemas import (
    AdvisorEmailDraft,
    CatchUpPlan,
    DiagnosticReport,
    LangCode,
    LearningPath,
    LessonPlan,
    PeerMentorTip,
    StudyCoachTip,
)
from src.security import scrub_harmful_labels


from functools import lru_cache


@lru_cache(maxsize=1)
def _load_fallback_lessons() -> dict[str, Any]:
    return json.loads(FALLBACK_LESSONS_PATH.read_text(encoding="utf-8"))


def run_diagnostic_logic(
    current_concept: str,
    last_score: int | None,
    misconception_codes: list[str] | None = None,
    retries_used: int = 0,
) -> DiagnosticReport:
    codes = misconception_codes or []
    prev = get_previous_concept(current_concept)

    if retries_used >= 2 and last_score is not None and last_score < 4:
        return DiagnosticReport(
            checked_concept=current_concept,
            weak_prerequisite=prev,
            summary=f"Retry limit reached on '{current_concept}'. Pausing auto-quizzes and flagging for office-hours mentoring.",
            recommended_action="escalate_faculty",
        )

    if any(c in ("FORGOT_RETURN_RECURSE", "MISSING_BASE_CASE", "BASE_CASE_BOUNDARY") for c in codes):
        return DiagnosticReport(
            checked_concept=current_concept,
            weak_prerequisite="functions" if current_concept == "recursion" else prev,
            summary="Recursion errors point to weak `return`/stack-frame understanding in 'functions'. Backtracking now.",
            recommended_action="teach_prerequisite",
        )
    if any(c in ("OFF_BY_ONE_RANGE", "ACCUMULATOR_IN_LOOP", "CONTINUE_AS_BREAK") for c in codes):
        return DiagnosticReport(
            checked_concept=current_concept,
            weak_prerequisite="conditions" if current_concept == "loops" else prev,
            summary="Loop control errors detected; reinforcing branch logic & stopping conditions first.",
            recommended_action="teach_prerequisite",
        )
    if any(c in ("RETURN_VS_PRINT", "MUTABLE_DEFAULT_ARG", "LOCAL_VS_GLOBAL_SCOPE") for c in codes):
        return DiagnosticReport(
            checked_concept=current_concept,
            weak_prerequisite="variables" if current_concept == "functions" else prev,
            summary="Scope/reference misconceptions found; revisiting memory binding in 'variables'.",
            recommended_action="teach_prerequisite",
        )

    if prev and last_score is not None and last_score < 4:
        return DiagnosticReport(
            checked_concept=current_concept,
            weak_prerequisite=prev,
            summary=f"Score below 70% on '{current_concept}'; inspecting prerequisite '{prev}'.",
            recommended_action="teach_prerequisite",
        )

    return DiagnosticReport(
        checked_concept=current_concept,
        weak_prerequisite=None,
        summary=f"No deeper prerequisite gap found; re-teaching '{current_concept}' using a trace walkthrough.",
        recommended_action="reteach_current",
    )


def run_planner_logic(
    goal_concept: str,
    weak_prerequisite: str | None = None,
    lang: LangCode = "en",
) -> LearningPath:
    target = weak_prerequisite or goal_concept
    if lang == "tanglish":
        steps = (
            [
                f"1. First prerequisite '{weak_prerequisite}'-oda concise concept + code example padikkanum.",
                f"2. '{weak_prerequisite}' dry-run trace table podanum (code run pannaama).",
                f"3. 5-question check pass pannitu (≥4/5), thirumba '{goal_concept}'-ku varanum.",
                f"4. Final check on '{goal_concept}' to confirm gap closed.",
            ]
            if weak_prerequisite
            else [
                f"1. '{goal_concept}' trace walkthrough example paaru.",
                "2. Top misconception-ai notebook-la note pannu.",
                f"3. Fresh 5-question quiz attempt on '{goal_concept}'.",
            ]
        )[:MAX_PLAN_STEPS]
    else:
        steps = (
            [
                f"1. Review the core concept and code example for prerequisite '{weak_prerequisite}'.",
                f"2. Dry-run one trace walkthrough for '{weak_prerequisite}' on paper.",
                f"3. Pass a 5-question check (≥4/5) on '{weak_prerequisite}'.",
                f"4. Return to '{goal_concept}' and complete a mastery retest.",
            ]
            if weak_prerequisite
            else [
                f"1. Walk through the step-by-step trace example for '{goal_concept}'.",
                "2. Review each tagged misconception from your last attempt.",
                f"3. Retake a fresh 5-question quiz on '{goal_concept}' (pass ≥4/5).",
            ]
        )[:MAX_PLAN_STEPS]

    return LearningPath(
        goal_concept=goal_concept,
        weak_prerequisite=weak_prerequisite,
        steps=steps,
        estimated_minutes=20 if weak_prerequisite else 12,
        lang=lang,
    )


def run_tutor_logic(
    concept: str,
    lang: LangCode = "en",
    strategy: str = "concise_example",
    misconception_hint: str | None = None,
    llm: Any | None = None,
) -> LessonPlan:
    safe_concept = concept if concept in CONCEPT_ORDER else "variables"
    strat = strategy if strategy in ("concise_example", "trace_walkthrough") else "concise_example"
    fb = _load_fallback_lessons()[safe_concept][strat]

    if llm is not None:
        from src.agents.llm import invoke_llm_safe

        lang_desc = (
            "friendly Tanglish (Tamil written in English letters mixed with accurate CS technical terms)"
            if lang == "tanglish"
            else "crisp, clear college-level English"
        )
        hint_line = f"Target this misconception specifically: {misconception_hint}." if misconception_hint else ""
        prompt = (
            f"You are GapFinder AI, a concise CS/engineering academic mentor for college undergraduates. "
            f"Explain '{safe_concept}' using strategy '{strat}' in {lang_desc}. {hint_line} "
            f"Include ONE short Python code example. Never include personal names. "
            f"Respond ONLY as JSON with keys: title, explanation, code_example, takeaway."
        )
        try:
            raw = invoke_llm_safe(llm, prompt)
            cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            parsed = json.loads(cleaned)
            return LessonPlan(
                concept=safe_concept,
                title=scrub_harmful_labels(str(parsed.get("title", fb[f"title_{lang}"]))),
                explanation=scrub_harmful_labels(str(parsed.get("explanation", fb[f"explanation_{lang}"]))),
                code_example=str(parsed.get("code_example", fb["code_example"])),
                takeaway=scrub_harmful_labels(str(parsed.get("takeaway", fb[f"takeaway_{lang}"]))),
                strategy=strat,
                lang=lang,
                mode="live",
            )
        except Exception:
            pass

    return LessonPlan(
        concept=safe_concept,
        title=fb[f"title_{lang}"],
        explanation=fb[f"explanation_{lang}"],
        code_example=fb["code_example"],
        takeaway=fb[f"takeaway_{lang}"],
        strategy=strat,
        lang=lang,
        mode="offline",
    )


def run_continuity_logic(focus_concept: str, days_missed: int, lang: LangCode = "en") -> CatchUpPlan:
    safe_days = max(1, int(days_missed))
    if lang == "tanglish":
        return CatchUpPlan(
            days_missed=safe_days,
            welcome_message=f"Welcome back! {safe_days} lectures miss aana tension venaam — 10-min quick catch-up bridge ready.",
            steps=[
                f"1. '{focus_concept}'-oda 2-minute summary + code example scan pannunga.",
                "2. Earlier prerequisite concept quick-aa check pannunga.",
                "3. Ready aanadhukapram 5-question diagnostic quiz edunga.",
            ][:MAX_PLAN_STEPS],
            focus_concept=focus_concept,
            lang="tanglish",
        )
    return CatchUpPlan(
        days_missed=safe_days,
        welcome_message=f"Welcome back — you missed {safe_days} lecture(s). Here is a focused 10-minute catch-up bridge:",
        steps=[
            f"1. Skim the key concept summary and code trace for '{focus_concept}'.",
            "2. Double-check the immediate prerequisite topic before testing.",
            "3. Complete a calm 5-question diagnostic check to pinpoint any remaining gap.",
        ][:MAX_PLAN_STEPS],
        focus_concept=focus_concept,
        lang="en",
    )


def run_study_coach_logic(module_id: str, lang: LangCode = "en") -> StudyCoachTip:
    if lang == "tanglish":
        return StudyCoachTip(
            module_id=module_id,
            tip="Code memorize pannaama, ovvoru line-kum enna memory change aagudhu nu trace pannunga.",
            action_item="Oru 25-min Pomodoro block mudinjadhum active-recall quiz attempt pannunga.",
            lang="tanglish",
        )
    return StudyCoachTip(
        module_id=module_id,
        tip="Prioritize mental tracing and root-cause debugging over memorizing syntax.",
        action_item="End every 25-minute study sprint with a 5-question self-assessment.",
        lang="en",
    )


def run_faculty_assistant_logic(
    learner_token: str,
    focus_concept: str,
    xp_points: int,
    reason_summary: str,
    lang: LangCode = "en",
) -> AdvisorEmailDraft:
    safe_reason = scrub_harmful_labels(reason_summary)
    if lang == "tanglish":
        return AdvisorEmailDraft(
            learner_token=learner_token,
            lang="tanglish",
            subject=f"Quick office-hours check-in — {focus_concept.title()}",
            body=(
                f"Hi! Good effort so far ({xp_points} XP earned). "
                f"'{focus_concept}'-la konjam extra practice help pannum ({safe_reason}). "
                "Indha week office hours-ku vaanga, serndhu 2 examples trace pannalaam!"
            ),
            requires_faculty_review=True,
        )
    return AdvisorEmailDraft(
        learner_token=learner_token,
        lang="en",
        subject=f"Office-hours check-in: {focus_concept.title()} ({learner_token})",
        body=(
            f"Hi! Great work keeping up your practice momentum ({xp_points} XP earned so far). "
            f"I noticed '{focus_concept}' could use a brief walkthrough ({safe_reason}). "
            "Feel free to stop by office hours this week so we can trace a couple of examples together!"
        ),
        requires_faculty_review=True,
    )


def run_peer_mentor_logic(concept: str, lang: LangCode = "en") -> PeerMentorTip:
    if lang == "tanglish":
        return PeerMentorTip(
            concept=concept,
            lang="tanglish",
            steps=[
                "Direct answer sollama, peer-ah dry-run trace panna guide pannunga.",
                f"'{concept}'-oda exact misconception line-ai mattum point out pannunga.",
                "Mudinjadhum oru fresh variation question solve panna sollunga.",
            ],
        )
    return PeerMentorTip(
        concept=concept,
        lang="en",
        steps=[
            "Avoid giving the answer directly — ask your peer to trace the variables aloud.",
            f"Isolate the exact line where the '{concept}' misconception happens.",
            "Have them explain the takeaway back in one sentence before trying a fresh MCQ.",
        ],
    )


def build_supervisor_tools() -> list[Any]:
    """Return all 8 college specialist subagent tools exposed to the LangChain Supervisor."""

    @tool
    def diagnostic(current_concept: str, last_score: int = 0, misconceptions_csv: str = "", retries_used: int = 0) -> str:
        """1. Diagnostic: identify weak prerequisite concepts from quiz misconceptions."""
        codes = [c.strip() for c in misconceptions_csv.split(",") if c.strip()]
        return run_diagnostic_logic(current_concept, last_score, codes, retries_used).model_dump_json()

    @tool
    def planner(goal_concept: str, weak_prerequisite: str = "", lang: str = "en") -> str:
        """2. Planner: create a focused recovery study path of at most 4 steps."""
        safe_lang: LangCode = "tanglish" if lang == "tanglish" else "en"
        return run_planner_logic(goal_concept, weak_prerequisite or None, safe_lang).model_dump_json()

    @tool
    def tutor(concept: str, lang: str = "en", strategy: str = "concise_example") -> str:
        """3. Tutor: deliver a short explanation with one code example in English or Tanglish."""
        safe_lang: LangCode = "tanglish" if lang == "tanglish" else "en"
        return run_tutor_logic(concept, safe_lang, strategy, llm=None).model_dump_json()

    @tool
    def evaluator(concept: str, score: int = 0, total: int = 5) -> str:
        """4. Evaluator: report deterministic Python quiz grading (pass >= 4/5)."""
        return json.dumps({
            "concept": concept,
            "score": score,
            "total": total,
            "passed": score >= 4,
            "note": "Grading enforced strictly in Python; zero student code executed.",
        })

    @tool
    def continuity(focus_concept: str, days_missed: int = 3, lang: str = "en") -> str:
        """5. Continuity: create a missed-lecture catch-up plan after 3+ consecutive absences."""
        safe_lang: LangCode = "tanglish" if lang == "tanglish" else "en"
        return run_continuity_logic(focus_concept, days_missed, safe_lang).model_dump_json()

    @tool
    def study_coach(module_id: str, lang: str = "en") -> str:
        """6. Study Coach: guide college debugging, Git, docs, AI ethics, and exam-prep modules."""
        safe_lang: LangCode = "tanglish" if lang == "tanglish" else "en"
        return run_study_coach_logic(module_id, safe_lang).model_dump_json()

    @tool
    def resource(concept: str, lang: str = "en") -> str:
        """7. Resource: prepare printable study sheets and 5-topic exam revision packets."""
        return json.dumps({"concept": concept, "lang": lang, "status": "ready"})

    @tool
    def faculty_assistant(learner_token: str, focus_concept: str, xp_points: int = 100, lang: str = "en") -> str:
        """8. Faculty Assistant: draft a supportive advisor check-in email for faculty review."""
        safe_lang: LangCode = "tanglish" if lang == "tanglish" else "en"
        return run_faculty_assistant_logic(
            learner_token, focus_concept, xp_points, "office-hours walkthrough recommended", safe_lang
        ).model_dump_json()

    return [diagnostic, planner, tutor, evaluator, continuity, study_coach, resource, faculty_assistant]
