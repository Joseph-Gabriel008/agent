"""Clean, functional Student workspace for GapFinder."""

from __future__ import annotations

import html
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.agents.tools import (
    run_diagnostic_logic,
    run_peer_mentor_logic,
    run_study_coach_logic,
    run_tutor_logic,
)
from src.config import CONCEPT_ORDER, SESSION_DURATION_SECONDS, STUDY_MODULES_PATH
from src.db import (
    authenticate_student,
    award_xp,
    get_agent_traces,
    get_attendance_records,
    get_module_progress,
    get_quiz_attempts,
    get_student_mastery,
    list_students,
    record_agent_trace,
    record_module_progress,
    record_quiz_attempt,
    update_concept_mastery,
    update_student_lang,
)
from src.rules import (
    compute_attendance_metrics,
    compute_current_concept,
    evaluate_retry_outcome,
    grade_quiz,
    select_quiz_questions,
)
from src.schemas import Question
from src.services.adaptive_engine import (
    compute_exam_readiness,
    rank_study_priorities,
    run_adaptive_cycle,
    select_targeted_drill,
)
from src.services.audio_service import get_or_create_audio
from src.services.report_service import sync_all_check_in_flags
from src.services.session_manager import (
    check_turn_status,
    end_turn,
    enqueue_student,
    get_turn_queue,
    start_turn,
    touch_activity,
)
from src.services.worksheet_service import generate_worksheet_html
from src.ui.docs_sandbox import render_docs_sandbox
from src.ui.styles import render_stat_card
from src.ui.trace_panel import (
    render_agent_trace,
    render_concept_map,
    render_interactive_code_tracer,
)


@st.cache_data(show_spinner=False)
def _load_study_modules() -> list[dict[str, Any]]:
    return json.loads(Path(STUDY_MODULES_PATH).read_text(encoding="utf-8"))["modules"]


def _render_lab_queue(student_id: str | None) -> None:
    with st.sidebar.expander("Lab queue", expanded=False):
        queue = get_turn_queue()
        if queue:
            for idx, q in enumerate(queue, start=1):
                tag = "Active" if q["status"] == "active" else f"#{idx}"
                st.write(f"{tag} · {q['nickname']}")
        else:
            st.caption("No students waiting.")
        students = list_students()
        if students:
            names = {s["nickname"]: s["id"] for s in students}
            pick = st.selectbox("Add student", list(names.keys()), key="q_add_pick")
            if st.button("Add to queue", width="stretch"):
                enqueue_student(names[pick])
                st.rerun()
        if student_id and st.button("End session", width="stretch"):
            end_turn(student_id, "done")
            st.session_state.pop("student_user", None)
            st.session_state.pop("active_turn", None)
            st.rerun()


def render_student_login() -> None:
    students = list_students()
    _, c_mid, _ = st.columns([0.8, 1.4, 0.8])
    with c_mid:
        with st.container(border=True):
            st.markdown("### Sign in")
            st.caption("Use your student ID and passcode to open your coursework.")
            prefill_id = st.session_state.pop("login_prefill_id", None)
            prefill_pin = st.session_state.pop("login_prefill_pin", None)
            if prefill_id is not None:
                st.session_state["login_id_field"] = prefill_id
            if prefill_pin is not None:
                st.session_state["login_pin_field"] = prefill_pin

            with st.form("student_login_form"):
                handle = st.text_input("Student ID", key="login_id_field", placeholder="CS-01")
                pin = st.text_input("Passcode", key="login_pin_field", type="password", placeholder="••••")
                ok = st.form_submit_button("Sign in", type="primary", width="stretch")

            if ok:
                user = authenticate_student(handle, pin)
                if user:
                    turn = start_turn(user["id"])
                    st.session_state["student_user"] = user
                    st.session_state["student_lang"] = user.get("lang", "en")
                    st.session_state["active_turn"] = turn
                    st.session_state["student_session_id"] = str(uuid.uuid4())[:8]
                    st.session_state.pop("last_cycle_result", None)
                    st.session_state.pop("student_concept_pick", None)
                    st.rerun()
                else:
                    st.error("Incorrect student ID or passcode.")

        with st.expander("Sample accounts"):
            for s in students:
                if s["is_demo"] and s["pin_demo_hint"]:
                    if st.button(
                        f"{s['id']} · {s['nickname']} ({s['department']})",
                        key=f"pick_acc_{s['id']}",
                        width="stretch",
                    ):
                        st.session_state["login_prefill_id"] = s["id"]
                        st.session_state["login_prefill_pin"] = s["pin_demo_hint"]
                        st.rerun()


def _enforce_timers(student: dict[str, Any]) -> bool:
    turn = st.session_state.get("active_turn")
    if not turn:
        return True
    status = check_turn_status(turn["turn_started_at"], turn["last_activity_at"])
    if status["should_logout"]:
        end_turn(student["id"], "timeout")
        st.session_state.pop("student_user", None)
        st.session_state.pop("active_turn", None)
        st.warning("Your session timed out due to inactivity.")
        return False
    mins_t, secs_t = divmod(status["turn_remaining_sec"], 60)
    st.sidebar.progress(max(0.0, min(1.0, status["turn_remaining_sec"] / SESSION_DURATION_SECONDS)))
    st.sidebar.caption(f"Time left: {mins_t:02d}:{secs_t:02d}")
    turn["last_activity_at"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    touch_activity(student["id"])
    return True


def render_student_workspace(force_offline: bool) -> None:
    user = st.session_state.get("student_user")
    if not user:
        render_student_login()
        _render_lab_queue(None)
        return
    if not _enforce_timers(user):
        render_student_login()
        return

    student_id = user["id"]
    session_id = st.session_state.setdefault("student_session_id", str(uuid.uuid4())[:8])
    _render_lab_queue(student_id)

    mastery_rows = get_student_mastery(student_id)
    attempts = get_quiz_attempts(student_id)
    att_stats = compute_attendance_metrics(get_attendance_records(student_id, days=14), window_days=14)
    readiness = compute_exam_readiness(mastery_rows, attempts, att_stats["attendance_rate"])
    priorities = rank_study_priorities(mastery_rows, attempts)
    top_priority = priorities[0]["concept"]
    by_concept = {r["concept_id"]: r for r in mastery_rows}
    current_concept = compute_current_concept(mastery_rows)
    lang = st.session_state.get("student_lang", user.get("lang", "en"))

    # Apply deferred topic jump safely before selectbox renders
    if "pending_concept_pick" in st.session_state:
        st.session_state["student_concept_pick"] = st.session_state.pop("pending_concept_pick")
    elif "student_concept_pick" not in st.session_state:
        st.session_state["student_concept_pick"] = current_concept

    h1, h2, h3 = st.columns([2.8, 1.4, 0.8])
    h1.markdown(f"**{user['nickname']}** · `{student_id}` · {user.get('department', '')}")
    chosen_lang = h2.radio(
        "Language", ["en", "tanglish"],
        format_func=lambda c: "English" if c == "en" else "Tanglish",
        index=0 if lang == "en" else 1,
        horizontal=True, label_visibility="collapsed",
    )
    if chosen_lang != lang:
        st.session_state["student_lang"] = chosen_lang
        update_student_lang(student_id, chosen_lang)
        st.rerun()
    if h3.button("Sign out", width="stretch"):
        end_turn(student_id, "done")
        st.session_state.pop("student_user", None)
        st.session_state.pop("active_turn", None)
        st.rerun()

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_stat_card("Readiness", f"{readiness['score']}%", readiness["tier"])
    with k2:
        render_stat_card("Mastered", f"{readiness['mastered']}/5", "core topics")
    with k3:
        render_stat_card("Average score", f"{readiness['accuracy_pct']}%", f"{len(attempts)} quizzes")
    with k4:
        render_stat_card("Recommended next", top_priority.title(), f"~{priorities[0]['est_minutes']} min")

    render_concept_map(mastery_rows, lang=lang, highlight_concept=st.session_state["student_concept_pick"])

    tabs = st.tabs(["Study", "Quiz", "Skills", "Progress", "Log"])

    # ---------------- TAB 1: STUDY ----------------
    with tabs[0]:
        col_left, col_right = st.columns([1.7, 1])

        with col_left:
            selected_concept = st.selectbox("Topic", list(CONCEPT_ORDER), key="student_concept_pick")
            c_row = by_concept.get(selected_concept, {})
            recent_misc = [code for a in attempts[-4:] for code in a.get("misconceptions", [])]

            a1, a2 = st.columns([1.5, 1])
            if a1.button("Check weak prerequisite & build plan", type="primary", width="stretch"):
                raw_state = {
                    "student_id": student_id,
                    "lang": lang,
                    "current_concept": selected_concept,
                    "weak_concept": next((r["concept_id"] for r in mastery_rows if r["status"] == "weak"), None),
                    "mastered_concepts": [r["concept_id"] for r in mastery_rows if r["status"] == "mastered"],
                    "last_score": c_row.get("last_score"),
                    "retries_used": int(c_row.get("retries_used", 0)),
                    "recent_misconceptions": recent_misc,
                    "consecutive_absences": att_stats["consecutive_absences"],
                }
                cycle = run_adaptive_cycle(raw_state, lang=lang, force_offline=force_offline)
                for tr in cycle["traces"]:
                    record_agent_trace(
                        session_id=session_id,
                        student_id=student_id,
                        agent_name=tr.agent_name,
                        reason=tr.reason,
                        target_concept=tr.target_concept,
                        mode=tr.mode,
                        latency_ms=tr.latency_ms,
                        rejected_original=tr.rejected_original,
                    )
                st.session_state["last_cycle_result"] = cycle
                recommended = cycle["diagnostic"].weak_prerequisite
                if recommended and recommended in CONCEPT_ORDER and recommended != selected_concept:
                    st.session_state["pending_concept_pick"] = recommended
                st.rerun()

            strat = a2.radio(
                "View", ["concise_example", "trace_walkthrough"],
                format_func=lambda s: "Summary" if s == "concise_example" else "Walkthrough",
                horizontal=True, label_visibility="collapsed",
                key=f"strat_{selected_concept}",
            )

            active_cycle = st.session_state.get("last_cycle_result")
            if active_cycle and active_cycle.get("catchup"):
                st.info(active_cycle["catchup"].welcome_message)
            if active_cycle and active_cycle.get("diagnostic"):
                st.caption(f"Diagnosis: {active_cycle['diagnostic'].summary}")

            if active_cycle and active_cycle["lesson"].concept == selected_concept:
                lesson = active_cycle["lesson"]
            else:
                lesson = run_tutor_logic(selected_concept, lang=lang, strategy=strat, llm=None)

            if c_row.get("flagged_for_faculty"):
                st.warning("Retries are paused on this topic after 2 unsuccessful attempts. Visit office hours to review and unlock.")

            with st.container(border=True):
                st.markdown(f"#### {lesson.title}")
                st.write(lesson.explanation)
                st.caption(f"Key point: {lesson.takeaway}")

            render_interactive_code_tracer(selected_concept, key_prefix=f"tr_{student_id}")

            if st.button("Play audio summary", key=f"aud_{selected_concept}_{lang}"):
                clean_text = f"{lesson.title}. {lesson.explanation} {lesson.takeaway}".replace("`", "")
                audio_path = get_or_create_audio(clean_text, lang="en", offline=force_offline)
                if audio_path and audio_path.exists():
                    st.audio(str(audio_path))
                else:
                    st.info("Audio requires an internet connection the first time to generate and cache locally.")

        with col_right:
            st.markdown("**Study queue**")
            with st.container(border=True):
                for p in priorities:
                    score_txt = f"{p['best_score']}/5" if p["best_score"] is not None else "—"
                    st.markdown(
                        f'<div class="gf-row">'
                        f'<span><b>{p["concept"].title()}</b> · <span style="color:#6b7280;">{p["status"]}</span></span>'
                        f'<span>{score_txt} · {p["est_minutes"]}m</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            if active_cycle and active_cycle.get("plan"):
                with st.container(border=True):
                    st.markdown(f"**Recovery plan** ({active_cycle['plan'].estimated_minutes} min)")
                    for s_line in active_cycle["plan"].steps:
                        st.write(s_line)

            if user.get("peer_mentor"):
                with st.expander("Mentor tips"):
                    for s_tip in run_peer_mentor_logic(selected_concept, lang=lang).steps:
                        st.write(f"- {s_tip}")

    # ---------------- TAB 2: QUIZ ----------------
    with tabs[1]:
        qc1, qc2, qc3 = st.columns([1.4, 1, 1])
        q_concept = qc1.selectbox("Topic to test", list(CONCEPT_ORDER), index=list(CONCEPT_ORDER).index(top_priority), key="quiz_topic_pick")
        c_row_q = by_concept.get(q_concept, {})
        quiz_key = f"quiz_state_{student_id}_{q_concept}"
        target_misc = next((p["top_misconceptions"] for p in priorities if p["concept"] == q_concept), [])

        if qc2.button("Start 5-question quiz", type="primary", width="stretch"):
            qs = select_quiz_questions(q_concept, count=5)
            st.session_state[quiz_key] = {"mode": "full", "nonce": uuid.uuid4().hex[:6], "qs": [q.model_dump() for q in qs]}
            st.session_state.pop(f"res_{quiz_key}", None)
            st.rerun()

        if qc3.button("3-question practice drill", width="stretch"):
            qs = select_targeted_drill(q_concept, target_misc, count=3)
            st.session_state[quiz_key] = {"mode": "drill", "nonce": uuid.uuid4().hex[:6], "qs": [q.model_dump() for q in qs]}
            st.session_state.pop(f"res_{quiz_key}", None)
            st.rerun()

        if quiz_key in st.session_state:
            payload = st.session_state[quiz_key]
            qs = [Question(**q) for q in payload["qs"]]
            is_drill = payload["mode"] == "drill"
            nonce = payload["nonce"]
            st.caption("Practice drill (does not change topic status)." if is_drill else "Graded assessment — 4/5 or higher passes and unlocks the next topic.")

            with st.form(f"form_{quiz_key}_{nonce}"):
                answers: dict[str, str] = {}
                for i, q in enumerate(qs, start=1):
                    with st.container(border=True):
                        st.markdown(f"**{i}. {q.prompt}**")
                        if q.code_snippet:
                            st.code(q.code_snippet, language="python")
                        choice = st.radio(
                            f"Answer {i}",
                            [f"{o.id}: {o.text}" for o in q.options],
                            index=None,
                            key=f"ans_{quiz_key}_{nonce}_{q.id}",
                            label_visibility="collapsed",
                        )
                        st.caption(f"Hint: {q.hint_tanglish if lang == 'tanglish' else q.hint_en}")
                        answers[q.id] = choice.split(":", 1)[0] if choice else ""
                submitted = st.form_submit_button("Submit answers", type="primary", width="stretch")

            if submitted:
                grade = grade_quiz(q_concept, qs, answers)
                mode_tag = "offline" if force_offline else "live"
                if not is_drill:
                    retries_now = int(c_row_q.get("retries_used", 0))
                    outcome = evaluate_retry_outcome(q_concept, retries_now, grade.passed)
                    record_quiz_attempt(student_id, q_concept, grade.score, grade.total, grade.passed, grade.misconception_codes, mode=mode_tag)
                    update_concept_mastery(
                        student_id, q_concept,
                        status=outcome["new_status"], attempts_inc=1,
                        failures_inc=0 if grade.passed else 1,
                        retries_used=outcome["new_retries_used"], score=grade.score,
                        flagged_for_faculty=outcome["flag_for_faculty"],
                    )
                    if outcome["unlock_next"] and by_concept.get(outcome["unlock_next"], {}).get("status") == "locked":
                        update_concept_mastery(student_id, outcome["unlock_next"], status="learning")
                    if not grade.passed:
                        diag = run_diagnostic_logic(q_concept, grade.score, grade.misconception_codes, retries_now)
                        record_agent_trace(
                            session_id=session_id, student_id=student_id,
                            agent_name="faculty_assistant" if outcome["flag_for_faculty"] else "diagnostic",
                            target_concept=diag.weak_prerequisite or q_concept,
                            reason=diag.summary, mode=mode_tag, latency_ms=14,
                        )
                        if diag.weak_prerequisite and not outcome["flag_for_faculty"]:
                            update_concept_mastery(student_id, diag.weak_prerequisite, status="weak")
                    else:
                        record_agent_trace(
                            session_id=session_id, student_id=student_id,
                            agent_name="evaluator", target_concept=q_concept,
                            reason=f"Passed {grade.score}/{grade.total} on {q_concept}.",
                            mode=mode_tag, latency_ms=10,
                        )
                    sync_all_check_in_flags()
                    xp_add = 60 if grade.passed else 20
                else:
                    outcome = {"drill": True, "trace_back_to": None, "flag_for_faculty": False}
                    xp_add = 25 if grade.passed else 10

                user["xp_points"] = award_xp(student_id, xp_add)
                st.session_state["student_user"] = user
                st.session_state[f"res_{quiz_key}"] = (grade.model_dump(), outcome, xp_add)
                st.rerun()

            if f"res_{quiz_key}" in st.session_state:
                res, outcome, xp_add = st.session_state[f"res_{quiz_key}"]
                if res["passed"]:
                    st.success(f"Score: {res['score']}/{res['total']} ({res['percent']}%) — Passed (+{xp_add} pts).")
                    if outcome.get("unlock_next"):
                        st.info(f"Next unlocked: {outcome['unlock_next'].title()}")
                else:
                    st.warning(f"Score: {res['score']}/{res['total']} ({res['percent']}%) — Review below (+{xp_add} pts).")
                    expls = res["explanations_tanglish"] if lang == "tanglish" else res["explanations_en"]
                    for line in expls:
                        st.markdown(f"- {line}")
                    if outcome.get("flag_for_faculty"):
                        st.info("Retry limit reached. Check in during office hours to unlock a fresh attempt.")
                    elif outcome.get("trace_back_to"):
                        st.info(f"Recommended review before retrying: {outcome['trace_back_to'].title()}")
        else:
            st.caption("Choose either a 5-question quiz or a 3-question practice drill to begin.")

    # ---------------- TAB 3: SKILLS ----------------
    with tabs[2]:
        modules = _load_study_modules()
        prog = {p["module_id"]: p for p in get_module_progress(student_id)}
        earned_cnt = sum(1 for m in modules if prog.get(m["id"], {}).get("badge_earned"))
        st.progress(earned_cnt / len(modules), text=f"{earned_cnt} of {len(modules)} modules completed")

        for m in modules:
            done = bool(prog.get(m["id"], {}).get("badge_earned"))
            label = f"{m['title']}  (Completed)" if done else m["title"]
            with st.expander(label):
                st.write(m["goal"])
                st.caption(run_study_coach_logic(m["id"], lang=lang).tip)
                if m["type"] == "docs_search":
                    found = render_docs_sandbox()
                    if found and not done:
                        if st.button("Mark module complete", key="done_docs", type="primary"):
                            record_module_progress(student_id, m["id"], "completed", 100, True)
                            award_xp(student_id, 40)
                            st.rerun()
                elif m["type"] == "study_check":
                    typed = st.text_input(f"Enter `{m['target_phrase']}`:", key="sprint_in")
                    if st.button("Confirm", key="done_sprint"):
                        if typed.strip().upper() == m["target_phrase"]:
                            record_module_progress(student_id, m["id"], "completed", 100, True)
                            award_xp(student_id, 40)
                            st.rerun()
                        else:
                            st.warning("Check spelling and spacing.")
                elif m["type"] == "mcq_module":
                    st.markdown(f"**{m['prompt']}**")
                    pick = st.radio("Options", [f"{o['id']}: {o['label']}" for o in m["options"]], index=None, key=f"m_{m['id']}", label_visibility="collapsed")
                    if st.button("Check answer", key=f"bm_{m['id']}"):
                        cid = pick.split(":", 1)[0] if pick else ""
                        if any(o["id"] == cid and o["correct"] for o in m["options"]):
                            record_module_progress(student_id, m["id"], "completed", 100, True)
                            award_xp(student_id, 40)
                            st.success(m["tip"])
                            st.rerun()
                        else:
                            st.warning(m["tip"])

    # ---------------- TAB 4: PROGRESS ----------------
    with tabs[3]:
        ac1, ac2 = st.columns([1, 1.35])
        with ac1:
            radar_vals = [((by_concept.get(c, {}).get("best_score") or 0) / 5.0) * 100 for c in CONCEPT_ORDER]
            fig_r = go.Figure(
                data=go.Scatterpolar(
                    r=radar_vals + [radar_vals[0]],
                    theta=[c.title() for c in CONCEPT_ORDER] + [CONCEPT_ORDER[0].title()],
                    fill="toself",
                    line_color="#4338ca",
                )
            )
            fig_r.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])), showlegend=False, height=280, margin=dict(l=35, r=35, t=25, b=25), title="Topic mastery (%)")
            st.plotly_chart(fig_r, width="stretch")
        with ac2:
            rows = [{"Topic": m["concept_id"].title(), "First (/5)": m["baseline_score"], "Best (/5)": m["best_score"]} for m in mastery_rows if m["baseline_score"] is not None]
            if rows:
                df = pd.DataFrame(rows).melt(id_vars="Topic", var_name="Attempt", value_name="Score")
                fig_b = px.bar(df, x="Topic", y="Score", color="Attempt", barmode="group", range_y=[0, 5], color_discrete_sequence=["#d1d5db", "#16a34a"], title="First vs best score")
                fig_b.update_layout(height=280, margin=dict(l=20, r=20, t=35, b=20))
                st.plotly_chart(fig_b, width="stretch")
            else:
                st.info("Complete a quiz to track score changes.")

        if attempts:
            st.dataframe(
                [{"Topic": a["concept_id"].title(), "Score": f"{a['score']}/{a['total']}", "Result": "Passed" if a["passed"] else "Review", "Errors": ", ".join(a["misconceptions"]) or "None", "Date": a["created_at"][:10]} for a in attempts],
                width="stretch", hide_index=True,
            )

        st.divider()
        sc1, sc2 = st.columns([2, 1])
        ws_c = sc1.selectbox("Study sheet", list(CONCEPT_ORDER), key="dl_ws_c")
        sc2.write("")
        sc2.download_button(
            "Download HTML",
            data=generate_worksheet_html(ws_c, lang=lang, include_answer_key=False).encode("utf-8"),
            file_name=f"gapfinder_{ws_c}_{lang}.html", mime="text/html", width="stretch",
        )

    # ---------------- TAB 5: LOG ----------------
    with tabs[4]:
        render_agent_trace(get_agent_traces(student_id=student_id, limit=20), title="Routing & study activity")
