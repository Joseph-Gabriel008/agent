"""Clean, functional Instructor view for GapFinder."""

from __future__ import annotations

from datetime import date

import plotly.express as px
import streamlit as st

from src.agents.llm import probe_model_connection
from src.agents.tools import run_faculty_assistant_logic
from src.config import CONCEPT_ORDER, DEFAULT_FACULTY_USERNAME
from src.db import (
    approve_advisor_draft,
    authenticate_faculty,
    create_student,
    get_agent_traces,
    get_attendance_for_date,
    get_module_progress,
    get_quiz_attempts,
    get_student_attendance_strip,
    get_student_mastery,
    list_advisor_drafts,
    list_students,
    mark_bulk_attendance,
    record_agent_trace,
    reset_concept_retries_after_office_hours,
    resolve_check_in_flag,
    save_advisor_draft,
    update_advisor_draft,
)
from src.offline_router import route_offline
from src.rules import validate_supervisor_decision
from src.schemas import SafeLLMContext, SupervisorDecision
from src.security import require_faculty_role, scrub_harmful_labels
from src.services.report_service import (
    build_faculty_summary,
    export_misconceptions_csv,
    export_weekly_report_csv,
    sync_all_check_in_flags,
)
from src.services.worksheet_service import generate_revision_packet_html, generate_worksheet_html
from src.ui.styles import render_stat_card
from src.ui.trace_panel import render_agent_trace, render_attendance_strip, render_concept_map


def render_faculty_login() -> None:
    _, c_mid, _ = st.columns([0.8, 1.4, 0.8])
    with c_mid:
        with st.container(border=True):
            st.markdown("### Instructor sign in")
            with st.form("faculty_login_form"):
                username = st.text_input("Username", value=DEFAULT_FACULTY_USERNAME)
                password = st.text_input("Password", type="password")
                ok = st.form_submit_button("Sign in", type="primary", width="stretch")
            if ok:
                user = authenticate_faculty(username, password)
                if user:
                    st.session_state["role"] = "faculty"
                    st.session_state["faculty_user"] = user
                    st.rerun()
                else:
                    st.error("Incorrect username or password.")


def render_faculty_workspace() -> None:
    if not require_faculty_role(st.session_state.get("role")):
        render_faculty_login()
        return

    h1, h2 = st.columns([4.5, 0.8])
    h1.markdown("### Cohort overview")
    if h2.button("Sign out", width="stretch"):
        st.session_state.pop("role", None)
        st.session_state.pop("faculty_user", None)
        st.rerun()

    summary = build_faculty_summary()
    students_df = summary["students_df"]
    concepts_df = summary["concepts_df"]
    misc_df = summary["misconceptions_df"]
    progress_df = summary["progress_df"]
    flags = summary["flags"]
    kpis = summary["kpis"]

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_stat_card("Students", kpis["total_students"])
    with k2:
        render_stat_card("Open check-ins", kpis["active_flags"])
    with k3:
        render_stat_card("Attendance (14d)", f"{kpis['avg_attendance_pct']}%")
    with k4:
        render_stat_card("Avg gain", f"+{kpis['avg_gain']}" if kpis["avg_gain"] >= 0 else f"{kpis['avg_gain']}", "out of 5")
    with k5:
        render_stat_card("Modules done", kpis["total_badges"], f"{kpis['total_xp']} pts")

    tabs = st.tabs(["Overview", "Students", "Analytics", "Messages", "Materials", "System"])

    with tabs[0]:
        if flags:
            st.markdown("**Check-ins**")
            for f in flags:
                with st.container(border=True):
                    fc1, fc2 = st.columns([4, 1.1])
                    fc1.markdown(f"**{f['student_id']}** · `{f['reason_code']}` — {f['detail']}")
                    if fc2.button("Resolve", key=f"res_{f['id']}", width="stretch"):
                        resolve_check_in_flag(f["id"])
                        st.rerun()

        st.markdown("**Students**")
        st.dataframe(students_df, width="stretch", hide_index=True)

        st.divider()
        c_att, c_add = st.columns([1.25, 1])
        students = list_students()
        with c_att:
            st.markdown("**Attendance**")
            if students:
                att_day = st.date_input("Date", value=date.today(), key="att_date_pick")
                existing_att = get_attendance_for_date(att_day)
                with st.form("bulk_att_form"):
                    entries = []
                    for s in students:
                        saved_status = existing_att.get(s["id"], "present")
                        idx = 0 if saved_status == "present" else 1
                        val = st.radio(
                            f"{s['id']} · {s['nickname']}",
                            ["present", "absent"],
                            index=idx,
                            horizontal=True,
                            key=f"ba_{att_day.isoformat()}_{s['id']}",
                        )
                        entries.append((s["id"], val))
                    if st.form_submit_button("Save attendance", type="primary", width="stretch"):
                        count = mark_bulk_attendance(entries, att_day)
                        sync_all_check_in_flags()
                        st.success(f"Saved {count} entries for {att_day}.")
                        st.rerun()

        with c_add:
            st.markdown("**Add student**")
            with st.form("add_student_form"):
                nick = st.text_input("Name / handle")
                dept = st.text_input("Department / year", value="CSE - Year 2")
                lc1, lc2 = st.columns(2)
                lang = lc1.selectbox("Language", ["en", "tanglish"])
                pin = lc2.text_input("Passcode", value="1234", type="password")
                mentor = st.checkbox("Peer mentor")
                if st.form_submit_button("Add", width="stretch"):
                    if nick.strip() and len(pin.strip()) >= 4:
                        try:
                            create_student(nick.strip(), pin.strip(), lang=lang, department=dept, peer_mentor=mentor)
                            st.success(f"Added {nick.strip()}.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                    else:
                        st.warning("Enter a name and passcode (4+ chars).")

    with tabs[1]:
        if students:
            s_map = {f"{s['id']} · {s['nickname']} ({s['department']})": s for s in students}
            s_obj = s_map[st.selectbox("Student", list(s_map.keys()), key="ins_s")]
            sid = s_obj["id"]
            m_rows = get_student_mastery(sid)
            render_concept_map(m_rows, lang=s_obj["lang"])

            d1, d2 = st.columns([1.4, 1])
            with d1:
                st.markdown("**14-day attendance**")
                render_attendance_strip(get_student_attendance_strip(sid, days=14))
                flagged = [m["concept_id"] for m in m_rows if m["flagged_for_faculty"]]
                for fc in flagged:
                    if st.button(f"Unlock retry for {fc}", key=f"un_{sid}_{fc}", type="primary"):
                        reset_concept_retries_after_office_hours(sid, fc)
                        record_agent_trace("office-hours", sid, "faculty_assistant", f"Retry window reset on {fc}.", target_concept=fc, mode="offline", latency_ms=4)
                        st.rerun()
                attempts = get_quiz_attempts(sid)
                if attempts:
                    st.dataframe(
                        [{"Topic": a["concept_id"], "Score": f"{a['score']}/{a['total']}", "Errors": ", ".join(a["misconceptions"]) or "None"} for a in attempts],
                        width="stretch", hide_index=True,
                    )
            with d2:
                mods = sum(1 for d in get_module_progress(sid) if d["badge_earned"])
                render_stat_card("Progress", f"{s_obj['xp_points']} pts", f"{mods}/6 modules completed")
                if st.button("Draft check-in message", width="stretch"):
                    focus = flagged[0] if flagged else "functions"
                    draft = run_faculty_assistant_logic(sid, focus, s_obj["xp_points"], "office-hours walkthrough", lang=s_obj["lang"])  # type: ignore[arg-type]
                    save_advisor_draft(sid, s_obj["lang"], draft.subject, draft.body)
                    st.session_state["draft_saved_notice"] = f"Draft created for {sid}. Open Messages tab to review."
                if st.session_state.get("draft_saved_notice"):
                    st.success(st.session_state.pop("draft_saved_notice"))

    with tabs[2]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Average score by topic**")
            if not concepts_df.empty:
                fig = px.bar(concepts_df, x="Concept", y="Avg Score (/5)", range_y=[0, 5], color="Pass Rate %", color_continuous_scale="Blues")
                fig.update_layout(height=280, margin=dict(l=20, r=20, t=20, b=20))
                st.plotly_chart(fig, width="stretch")
                st.dataframe(concepts_df, width="stretch", hide_index=True)
        with c2:
            st.markdown("**Frequent errors**")
            if not misc_df.empty:
                fig2 = px.bar(misc_df, x="Occurrences", y="Misconception Code", orientation="h", color_discrete_sequence=["#dc2626"])
                fig2.update_layout(height=280, margin=dict(l=20, r=20, t=20, b=20), yaxis={"categoryorder": "total ascending"})
                st.plotly_chart(fig2, width="stretch")
                st.dataframe(misc_df, width="stretch", hide_index=True)
        if not progress_df.empty:
            st.divider()
            melted = progress_df.melt(id_vars=["Student ID", "Concept", "Gain"], value_vars=["Before (/5)", "Best (/5)"], var_name="Stage", value_name="Score")
            fig3 = px.bar(melted, x="Concept", y="Score", color="Stage", facet_col="Student ID", barmode="group", range_y=[0, 5], color_discrete_sequence=["#d1d5db", "#16a34a"], title="First vs best score")
            st.plotly_chart(fig3, width="stretch")

    with tabs[3]:
        if students:
            with st.form("draft_adv_form"):
                s_map = {f"{s['id']} · {s['nickname']}": s for s in students}
                s_obj = s_map[st.selectbox("Student", list(s_map.keys()))]
                dc1, dc2 = st.columns(2)
                focus = dc1.selectbox("Topic", list(CONCEPT_ORDER))
                lang = dc2.selectbox("Language", ["en", "tanglish"])
                note = st.text_input("Note", value="quick walkthrough could help")
                if st.form_submit_button("Create draft", type="primary"):
                    draft = run_faculty_assistant_logic(s_obj["id"], focus, s_obj["xp_points"], note, lang=lang)  # type: ignore[arg-type]
                    save_advisor_draft(s_obj["id"], lang, draft.subject, draft.body)
                    st.rerun()
        for d in list_advisor_drafts():
            with st.container(border=True):
                st.markdown(f"**{d['student_id']}** · {d['lang'].upper()} · {'Approved' if d['approved'] else 'Draft'}")
                ns = st.text_input("Subject", value=d["subject"], key=f"s_{d['id']}")
                nb = st.text_area("Body", value=d["body"], height=90, key=f"b_{d['id']}")
                b1, b2 = st.columns(2)
                if b1.button("Save edits", key=f"sv_{d['id']}", width="stretch"):
                    update_advisor_draft(d["id"], scrub_harmful_labels(ns), scrub_harmful_labels(nb))
                    st.rerun()
                if not d["approved"] and b2.button("Approve", key=f"ap_{d['id']}", type="primary", width="stretch"):
                    update_advisor_draft(d["id"], scrub_harmful_labels(ns), scrub_harmful_labels(nb))
                    approve_advisor_draft(d["id"])
                    st.rerun()

    with tabs[4]:
        wc1, wc2 = st.columns(2)
        with wc1:
            ws_c = st.selectbox("Topic sheet", list(CONCEPT_ORDER), key="fwc")
            ws_l = st.selectbox("Language", ["en", "tanglish"], key="fwl")
            st.download_button("Download sheet (HTML)", data=generate_worksheet_html(ws_c, lang=ws_l, include_answer_key=True).encode("utf-8"), file_name=f"sheet_{ws_c}_{ws_l}.html", mime="text/html", width="stretch")
        with wc2:
            pk_l = st.selectbox("Full booklet language", ["en", "tanglish"], key="fpl")
            st.download_button("Download revision booklet", data=generate_revision_packet_html(lang=pk_l, include_answer_key=True).encode("utf-8"), file_name=f"revision_booklet_{pk_l}.html", mime="text/html", width="stretch")
        st.divider()
        e1, e2 = st.columns(2)
        e1.download_button("Export cohort CSV", data=export_weekly_report_csv(), file_name=f"cohort_{date.today().isoformat()}.csv", mime="text/csv", width="stretch")
        e2.download_button("Export errors CSV", data=export_misconceptions_csv(), file_name=f"errors_{date.today().isoformat()}.csv", mime="text/csv", width="stretch")

    with tabs[5]:
        gc1, gc2 = st.columns(2)
        if gc1.button("Check model connection", width="stretch"):
            st_api = probe_model_connection()
            (st.success if st_api["ok"] else st.info)(f"{st_api['message']} ({st_api['model']})")
        if gc2.button("Verify retry rule override", width="stretch"):
            ctx = SafeLLMContext(learner_token="CS-03", current_concept="loops", last_score=2, retries_used=2, max_retries=2)
            bad = SupervisorDecision(next_agent="evaluator", target_concept="loops", reason="Continue testing.", mode="live")
            fb = route_offline(ctx)
            final_d, rej = validate_supervisor_decision(bad, ctx, fb)
            record_agent_trace("rule-check", "CS-03", final_d.next_agent, final_d.reason, target_concept=final_d.target_concept, mode="offline", latency_ms=2, rejected_original=rej)
            st.warning(f"Blocked invalid loop — routed to {final_d.next_agent}.")
            st.rerun()
        render_agent_trace(get_agent_traces(limit=25), title="System routing log")
