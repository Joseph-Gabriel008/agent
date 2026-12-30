"""FastAPI backend serving GapFinder's Python AI agents, SQLite store, and Flutter Web build."""

from __future__ import annotations

import json
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from data.seed_demo import seed_demo_data
from src.agents.llm import probe_model_connection
from src.agents.supervisor import load_replay_demo
from src.agents.tools import (
    run_diagnostic_logic,
    run_faculty_assistant_logic,
    run_peer_mentor_logic,
    run_study_coach_logic,
    run_tutor_logic,
)
from src.config import (
    BASE_DIR,
    CONCEPT_ORDER,
    MODEL_NAME,
    STUDY_MODULES_PATH,
    ensure_runtime_dirs,
    is_api_configured,
)
from src.db import (
    approve_advisor_draft,
    authenticate_faculty,
    authenticate_student,
    award_xp,
    create_student,
    get_agent_traces,
    get_attendance_for_date,
    get_attendance_records,
    get_module_progress,
    get_quiz_attempts,
    get_student_attendance_strip,
    get_student_by_id,
    get_student_mastery,
    init_db,
    list_advisor_drafts,
    list_students,
    mark_bulk_attendance,
    record_agent_trace,
    record_module_progress,
    record_quiz_attempt,
    reset_concept_retries_after_office_hours,
    resolve_check_in_flag,
    save_advisor_draft,
    update_advisor_draft,
    update_concept_mastery,
    update_student_lang,
)
from src.offline_router import route_offline
from src.rules import (
    compute_attendance_metrics,
    compute_current_concept,
    evaluate_retry_outcome,
    grade_quiz,
    load_question_bank,
    select_quiz_questions,
    validate_supervisor_decision,
)
from src.schemas import LangCode, SafeLLMContext, SupervisorDecision
from src.security import scrub_harmful_labels
from src.services.adaptive_engine import (
    compute_exam_readiness,
    rank_study_priorities,
    run_adaptive_cycle,
    select_targeted_drill,
)
from src.services.code_tracer import get_trace
from src.services.report_service import (
    build_faculty_summary,
    export_misconceptions_csv,
    export_weekly_report_csv,
    sync_all_check_in_flags,
)
from src.services.session_manager import end_turn, enqueue_student, get_turn_queue, start_turn
from src.services.worksheet_service import generate_revision_packet_html, generate_worksheet_html

_DOCS_INDEX = [
    {
        "title": "Mutable Default Arguments",
        "keywords": ["mutable", "default", "list", "function", "arg", "args", "dict"],
        "summary": "Default arguments are evaluated once at definition time. Use None as default and create [] or {} inside the function body.",
    },
    {
        "title": "range(start, stop, step)",
        "keywords": ["range", "loop", "for", "bound", "step", "off-by-one"],
        "summary": "Generates integers starting at start up to — excluding — stop. Use range(1, n + 1) to include n.",
    },
    {
        "title": "Variable Scope & LEGB",
        "keywords": ["scope", "local", "global", "unbound", "variable", "legb"],
        "summary": "Names resolve Local → Enclosing → Global → Built-in. Assigning inside a function creates a local name unless returned or declared global.",
    },
    {
        "title": "Short-Circuit Boolean Evaluation",
        "keywords": ["short", "circuit", "and", "or", "bool", "condition", "truthy"],
        "summary": "A and B stops as soon as A is falsy; A or B stops when A is truthy. Put bounds checks on the left.",
    },
    {
        "title": "Recursion Limit & Call Stack",
        "keywords": ["recursion", "stack", "base", "case", "error", "depth"],
        "summary": "Every recursive function needs a base case and shrinking step. Python defaults to ~1000 stack frames with no tail-call optimization.",
    },
    {
        "title": "return vs print()",
        "keywords": ["return", "print", "none", "nonetype", "function", "output"],
        "summary": "print() writes to stdout and returns None. Always use return when callers need the computed value.",
    },
]

@asynccontextmanager
async def _lifespan(_: FastAPI):
    ensure_runtime_dirs()
    init_db()
    seed_demo_data()
    yield


app = FastAPI(title="GapFinder API", version="1.0.0", lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- Request Models ----------------

class StudentLoginReq(BaseModel):
    handle: str
    pin: str


class InstructorLoginReq(BaseModel):
    username: str
    password: str


class LangReq(BaseModel):
    lang: LangCode


class CycleReq(BaseModel):
    concept: str
    lang: LangCode = "en"
    offline: bool = False


class QuizStartReq(BaseModel):
    concept: str
    mode: str = "full"  # "full" | "drill"


class QuizSubmitReq(BaseModel):
    concept: str
    mode: str = "full"
    question_ids: list[str]
    answers: dict[str, str]
    lang: LangCode = "en"
    offline: bool = False


class ModuleCompleteReq(BaseModel):
    module_id: str


class QueueReq(BaseModel):
    student_id: str


class BulkAttendanceReq(BaseModel):
    day: str
    entries: list[dict[str, str]]


class AddStudentReq(BaseModel):
    nickname: str
    department: str = "CSE - Year 2"
    lang: LangCode = "en"
    pin: str
    peer_mentor: bool = False


class CreateDraftReq(BaseModel):
    student_id: str
    concept: str
    lang: LangCode = "en"
    note: str = "office-hours walkthrough recommended"


class UpdateDraftReq(BaseModel):
    subject: str
    body: str


# ---------------- Status & Auth ----------------

@app.get("/api/status")
def get_status() -> dict[str, Any]:
    configured = is_api_configured()
    return {
        "api_configured": configured,
        "offline_default": not configured,
        "model_name": MODEL_NAME,
        "concepts": list(CONCEPT_ORDER),
    }


@app.get("/api/sample-accounts")
def get_sample_accounts() -> list[dict[str, Any]]:
    return [
        {
            "id": s["id"],
            "nickname": s["nickname"],
            "department": s["department"],
            "lang": s["lang"],
            "pin": s["pin_demo_hint"],
            "peer_mentor": bool(s["peer_mentor"]),
        }
        for s in list_students()
        if s["is_demo"] and s["pin_demo_hint"]
    ]


@app.get("/api/walkthrough")
def get_walkthrough() -> dict[str, Any]:
    return load_replay_demo()


@app.post("/api/auth/student")
def auth_student(req: StudentLoginReq) -> dict[str, Any]:
    user = authenticate_student(req.handle, req.pin)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect student ID or passcode.")
    turn = start_turn(user["id"])
    return {
        "student": {
            "id": user["id"],
            "nickname": user["nickname"],
            "lang": user["lang"],
            "department": user["department"],
            "xp_points": user["xp_points"],
            "peer_mentor": bool(user["peer_mentor"]),
        },
        "turn": turn,
    }


@app.post("/api/auth/instructor")
def auth_instructor(req: InstructorLoginReq) -> dict[str, Any]:
    user = authenticate_faculty(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    return {"instructor": user}


# ---------------- Student Endpoints ----------------

@app.get("/api/student/{student_id}/dashboard")
def student_dashboard(student_id: str) -> dict[str, Any]:
    student = get_student_by_id(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    mastery = get_student_mastery(student_id)
    attempts = get_quiz_attempts(student_id)
    att = get_attendance_records(student_id, days=14)
    att_stats = compute_attendance_metrics(att, window_days=14)
    readiness = compute_exam_readiness(mastery, attempts, att_stats["attendance_rate"])
    priorities = rank_study_priorities(mastery, attempts)
    modules = get_module_progress(student_id)
    traces = get_agent_traces(student_id=student_id, limit=25)
    current = compute_current_concept(mastery)

    return {
        "student": student,
        "current_concept": current,
        "mastery": mastery,
        "attempts": attempts,
        "attendance": att_stats,
        "readiness": readiness,
        "priorities": priorities,
        "module_progress": modules,
        "traces": traces,
        "queue": get_turn_queue(),
        "mentor_tips": run_peer_mentor_logic(current, student["lang"]).model_dump() if student["peer_mentor"] else None,
    }


@app.post("/api/student/{student_id}/language")
def set_student_language(student_id: str, req: LangReq) -> dict[str, Any]:
    update_student_lang(student_id, req.lang)
    return {"ok": True, "lang": req.lang}


@app.get("/api/lesson/{concept}")
def get_lesson(concept: str, lang: LangCode = "en", strategy: str = "concise_example") -> dict[str, Any]:
    if concept not in CONCEPT_ORDER:
        raise HTTPException(status_code=400, detail="Unknown concept.")
    lesson = run_tutor_logic(concept, lang=lang, strategy=strategy, llm=None)
    return {
        "lesson": lesson.model_dump(),
        "trace": get_trace(concept),
    }


@app.post("/api/student/{student_id}/cycle")
def trigger_adaptive_cycle(student_id: str, req: CycleReq) -> dict[str, Any]:
    student = get_student_by_id(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    if req.concept not in CONCEPT_ORDER:
        raise HTTPException(status_code=400, detail="Unknown concept.")

    mastery = get_student_mastery(student_id)
    by_concept = {r["concept_id"]: r for r in mastery}
    c_row = by_concept.get(req.concept, {})
    attempts = get_quiz_attempts(student_id)
    att_stats = compute_attendance_metrics(get_attendance_records(student_id, days=14), window_days=14)
    recent_misc = [code for a in attempts[-4:] for code in a.get("misconceptions", [])]

    raw_state = {
        "student_id": student_id,
        "lang": req.lang,
        "current_concept": req.concept,
        "weak_concept": next((r["concept_id"] for r in mastery if r["status"] == "weak"), None),
        "mastered_concepts": [r["concept_id"] for r in mastery if r["status"] == "mastered"],
        "last_score": c_row.get("last_score"),
        "retries_used": int(c_row.get("retries_used", 0)),
        "recent_misconceptions": recent_misc,
        "consecutive_absences": att_stats["consecutive_absences"],
    }
    cycle = run_adaptive_cycle(raw_state, lang=req.lang, force_offline=(req.offline or not is_api_configured()))
    sid_session = uuid.uuid4().hex[:8]
    for tr in cycle["traces"]:
        record_agent_trace(
            session_id=sid_session,
            student_id=student_id,
            agent_name=tr.agent_name,
            reason=tr.reason,
            target_concept=tr.target_concept,
            mode=tr.mode,
            latency_ms=tr.latency_ms,
            rejected_original=tr.rejected_original,
        )

    return {
        "decision": cycle["decision"].model_dump(),
        "catchup": cycle["catchup"].model_dump() if cycle["catchup"] else None,
        "diagnostic": cycle["diagnostic"].model_dump(),
        "plan": cycle["plan"].model_dump(),
        "lesson": cycle["lesson"].model_dump(),
        "trace": get_trace(cycle["lesson"].concept),
        "traces": [t.model_dump() for t in cycle["traces"]],
    }


@app.post("/api/student/{student_id}/quiz/start")
def start_quiz(student_id: str, req: QuizStartReq) -> dict[str, Any]:
    if req.concept not in CONCEPT_ORDER:
        raise HTTPException(status_code=400, detail="Unknown concept.")
    if req.mode == "drill":
        attempts = get_quiz_attempts(student_id)
        priorities = rank_study_priorities(get_student_mastery(student_id), attempts)
        targets = next((p["top_misconceptions"] for p in priorities if p["concept"] == req.concept), [])
        qs = select_targeted_drill(req.concept, targets, count=3)
    else:
        qs = select_quiz_questions(req.concept, count=5)

    # Do NOT expose correct_option to the client before submission
    safe_qs = [
        {
            "id": q.id,
            "concept": q.concept,
            "difficulty": q.difficulty,
            "prompt": q.prompt,
            "code_snippet": q.code_snippet,
            "options": [{"id": o.id, "text": o.text} for o in q.options],
            "hint_en": q.hint_en,
            "hint_tanglish": q.hint_tanglish,
        }
        for q in qs
    ]
    return {"concept": req.concept, "mode": req.mode, "questions": safe_qs}


@app.post("/api/student/{student_id}/quiz/submit")
def submit_quiz(student_id: str, req: QuizSubmitReq) -> dict[str, Any]:
    student = get_student_by_id(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    bank_by_id = {q.id: q for q in load_question_bank()}
    questions = [bank_by_id[qid] for qid in req.question_ids if qid in bank_by_id]
    if not questions:
        raise HTTPException(status_code=400, detail="No valid questions submitted.")

    grade = grade_quiz(req.concept, questions, req.answers)
    mode_tag = "offline" if (req.offline or not is_api_configured()) else "live"
    mastery = get_student_mastery(student_id)
    by_concept = {r["concept_id"]: r for r in mastery}
    c_row = by_concept.get(req.concept, {})

    if req.mode != "drill":
        retries_now = int(c_row.get("retries_used", 0))
        outcome = evaluate_retry_outcome(req.concept, retries_now, grade.passed)
        record_quiz_attempt(student_id, req.concept, grade.score, grade.total, grade.passed, grade.misconception_codes, mode=mode_tag)
        update_concept_mastery(
            student_id,
            req.concept,
            status=outcome["new_status"],
            attempts_inc=1,
            failures_inc=0 if grade.passed else 1,
            retries_used=outcome["new_retries_used"],
            score=grade.score,
            flagged_for_faculty=outcome["flag_for_faculty"],
        )
        if outcome["unlock_next"] and by_concept.get(outcome["unlock_next"], {}).get("status") == "locked":
            update_concept_mastery(student_id, outcome["unlock_next"], status="learning")
        if not grade.passed:
            diag = run_diagnostic_logic(req.concept, grade.score, grade.misconception_codes, retries_now)
            record_agent_trace(
                session_id=uuid.uuid4().hex[:8],
                student_id=student_id,
                agent_name="faculty_assistant" if outcome["flag_for_faculty"] else "diagnostic",
                target_concept=diag.weak_prerequisite or req.concept,
                reason=diag.summary,
                mode=mode_tag,
                latency_ms=14,
            )
            if diag.weak_prerequisite and not outcome["flag_for_faculty"]:
                update_concept_mastery(student_id, diag.weak_prerequisite, status="weak")
        else:
            record_agent_trace(
                session_id=uuid.uuid4().hex[:8],
                student_id=student_id,
                agent_name="evaluator",
                target_concept=req.concept,
                reason=f"Passed {grade.score}/{grade.total} ({grade.percent}%) on {req.concept}.",
                mode=mode_tag,
                latency_ms=10,
            )
        sync_all_check_in_flags()
        xp_add = 60 if grade.passed else 20
    else:
        outcome = {"drill": True, "trace_back_to": None, "flag_for_faculty": False, "unlock_next": None}
        xp_add = 25 if grade.passed else 10

    new_xp = award_xp(student_id, xp_add)
    return {
        "grade": grade.model_dump(),
        "outcome": outcome,
        "xp_added": xp_add,
        "total_xp": new_xp,
    }


@app.get("/api/modules")
def list_modules(lang: LangCode = "en") -> dict[str, Any]:
    raw = json.loads(Path(STUDY_MODULES_PATH).read_text(encoding="utf-8"))["modules"]
    for m in raw:
        m["coach_tip"] = run_study_coach_logic(m["id"], lang=lang).tip
    return {"modules": raw}


@app.post("/api/student/{student_id}/modules/complete")
def complete_module(student_id: str, req: ModuleCompleteReq) -> dict[str, Any]:
    record_module_progress(student_id, req.module_id, "completed", 100, True)
    new_xp = award_xp(student_id, 40)
    return {"ok": True, "total_xp": new_xp}


@app.get("/api/docs/search")
def search_docs(q: str = Query(default="")) -> list[dict[str, Any]]:
    query = q.strip().lower()
    if not query:
        return []
    tokens = [t for t in query.replace("-", " ").split() if t]
    return [
        d for d in _DOCS_INDEX
        if query in d["title"].lower()
        or query in d["summary"].lower()
        or any(tok in kw for tok in tokens for kw in d["keywords"])
    ]


@app.post("/api/queue/join")
def join_queue(req: QueueReq) -> dict[str, Any]:
    enqueue_student(req.student_id)
    return {"queue": get_turn_queue()}


@app.post("/api/queue/end")
def finish_queue_turn(req: QueueReq) -> dict[str, Any]:
    end_turn(req.student_id, "done")
    return {"queue": get_turn_queue()}


# ---------------- Instructor Endpoints ----------------

@app.get("/api/instructor/summary")
def instructor_summary() -> dict[str, Any]:
    s = build_faculty_summary()
    return {
        "kpis": s["kpis"],
        "students": s["students_df"].to_dict(orient="records"),
        "concepts": s["concepts_df"].to_dict(orient="records"),
        "misconceptions": s["misconceptions_df"].to_dict(orient="records"),
        "progress": s["progress_df"].to_dict(orient="records"),
        "flags": s["flags"],
    }


@app.post("/api/instructor/flags/{flag_id}/resolve")
def resolve_flag(flag_id: int) -> dict[str, Any]:
    resolve_check_in_flag(flag_id)
    return {"ok": True}


@app.get("/api/instructor/attendance")
def attendance_for_day(day: str = Query(default_factory=lambda: date.today().isoformat())) -> dict[str, Any]:
    return {"day": day, "statuses": get_attendance_for_date(day)}


@app.post("/api/instructor/attendance/bulk")
def save_bulk_attendance(req: BulkAttendanceReq) -> dict[str, Any]:
    pairs = [(e["student_id"], e["status"]) for e in req.entries if "student_id" in e and "status" in e]
    count = mark_bulk_attendance(pairs, req.day)
    sync_all_check_in_flags()
    return {"saved": count, "day": req.day}


@app.post("/api/instructor/students")
def enroll_student(req: AddStudentReq) -> dict[str, Any]:
    try:
        st_obj = create_student(req.nickname, req.pin, lang=req.lang, department=req.department, peer_mentor=req.peer_mentor)
        return {"student": st_obj}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/instructor/students/{student_id}")
def inspect_student(student_id: str) -> dict[str, Any]:
    st_obj = get_student_by_id(student_id)
    if not st_obj:
        raise HTTPException(status_code=404, detail="Student not found.")
    return {
        "student": st_obj,
        "mastery": get_student_mastery(student_id),
        "attendance_strip": get_student_attendance_strip(student_id, days=14),
        "attempts": get_quiz_attempts(student_id),
        "modules": get_module_progress(student_id),
    }


@app.post("/api/instructor/students/{student_id}/unlock/{concept}")
def unlock_retry(student_id: str, concept: str) -> dict[str, Any]:
    reset_concept_retries_after_office_hours(student_id, concept)
    record_agent_trace("office-hours", student_id, "faculty_assistant", f"Retry window reset on {concept}.", target_concept=concept, mode="offline", latency_ms=4)
    return {"ok": True}


@app.get("/api/instructor/messages")
def get_messages() -> list[dict[str, Any]]:
    return list_advisor_drafts()


@app.post("/api/instructor/messages")
def create_message(req: CreateDraftReq) -> dict[str, Any]:
    st_obj = get_student_by_id(req.student_id)
    if not st_obj:
        raise HTTPException(status_code=404, detail="Student not found.")
    draft = run_faculty_assistant_logic(req.student_id, req.concept, st_obj["xp_points"], req.note, lang=req.lang)
    did = save_advisor_draft(req.student_id, req.lang, draft.subject, draft.body)
    return {"id": did, "draft": draft.model_dump()}


@app.put("/api/instructor/messages/{draft_id}")
def edit_message(draft_id: int, req: UpdateDraftReq) -> dict[str, Any]:
    update_advisor_draft(draft_id, scrub_harmful_labels(req.subject), scrub_harmful_labels(req.body))
    return {"ok": True}


@app.post("/api/instructor/messages/{draft_id}/approve")
def approve_message(draft_id: int) -> dict[str, Any]:
    approve_advisor_draft(draft_id)
    return {"ok": True}


@app.get("/api/instructor/traces")
def list_traces(limit: int = 30) -> list[dict[str, Any]]:
    return get_agent_traces(limit=limit)


@app.post("/api/instructor/system/check-model")
def check_model() -> dict[str, Any]:
    return probe_model_connection()


@app.post("/api/instructor/system/check-rule")
def check_rule() -> dict[str, Any]:
    ctx = SafeLLMContext(learner_token="CS-03", current_concept="loops", last_score=2, retries_used=2, max_retries=2)
    bad = SupervisorDecision(next_agent="evaluator", target_concept="loops", reason="Continue testing.", mode="live")
    fb = route_offline(ctx)
    final_d, rej = validate_supervisor_decision(bad, ctx, fb)
    record_agent_trace("rule-check", "CS-03", final_d.next_agent, final_d.reason, target_concept=final_d.target_concept, mode="offline", latency_ms=2, rejected_original=rej)
    return {"enforced_agent": final_d.next_agent, "rejected": rej}


# ---------------- Downloadable Materials ----------------

@app.get("/api/materials/sheet/{concept}", response_class=HTMLResponse)
def download_sheet(concept: str, lang: LangCode = "en", key: bool = False) -> HTMLResponse:
    if concept not in CONCEPT_ORDER:
        raise HTTPException(status_code=400, detail="Unknown concept.")
    return HTMLResponse(
        content=generate_worksheet_html(concept, lang=lang, include_answer_key=key),
        headers={"Content-Disposition": f'attachment; filename="gapfinder_{concept}_{lang}.html"'},
    )


@app.get("/api/materials/booklet", response_class=HTMLResponse)
def download_booklet(lang: LangCode = "en") -> HTMLResponse:
    return HTMLResponse(
        content=generate_revision_packet_html(lang=lang, include_answer_key=True),
        headers={"Content-Disposition": f'attachment; filename="gapfinder_booklet_{lang}.html"'},
    )


@app.get("/api/materials/csv/cohort")
def download_cohort_csv() -> Response:
    return Response(
        content=export_weekly_report_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="cohort_{date.today().isoformat()}.csv"'},
    )


@app.get("/api/materials/csv/errors")
def download_errors_csv() -> Response:
    return Response(
        content=export_misconceptions_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="errors_{date.today().isoformat()}.csv"'},
    )


# ---------------- TypeScript / Three.js Academy Web Hosting ----------------

_WEB_DIST_DIR = BASE_DIR / "web" / "dist"
_FLUTTER_WEB_DIR = BASE_DIR / "frontend" / "build" / "web"
_ACTIVE_SPA_DIR = _WEB_DIST_DIR if _WEB_DIST_DIR.exists() else _FLUTTER_WEB_DIR

if _ACTIVE_SPA_DIR.exists():
    assets_dir = _ACTIVE_SPA_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
    canvaskit_dir = _ACTIVE_SPA_DIR / "canvaskit"
    if canvaskit_dir.exists():
        app.mount("/canvaskit", StaticFiles(directory=str(canvaskit_dir)), name="canvaskit")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        candidate = _ACTIVE_SPA_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_ACTIVE_SPA_DIR / "index.html"))


if __name__ == "__main__":
    import os
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("api:app", host=host, port=port, reload=False)
