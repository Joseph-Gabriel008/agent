"""GapFinder — Academic prerequisite mentor."""

from __future__ import annotations

import streamlit as st

from data.seed_demo import seed_demo_data
from src.agents.supervisor import load_replay_demo
from src.config import MODEL_NAME, ensure_runtime_dirs, is_api_configured
from src.db import init_db
from src.ui.faculty_view import render_faculty_workspace
from src.ui.student_view import render_student_workspace
from src.ui.styles import inject_custom_css, render_page_header, render_stat_card
from src.ui.trace_panel import render_agent_trace, render_concept_map

st.set_page_config(
    page_title="GapFinder",
    page_icon="G",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner=False)
def _bootstrap_app() -> bool:
    ensure_runtime_dirs()
    init_db()
    seed_demo_data()
    return True


_bootstrap_app()
inject_custom_css()

st.sidebar.markdown("## GapFinder")
st.sidebar.caption("Python & CS Fundamentals")

api_ready = is_api_configured()
offline_toggle = st.sidebar.toggle("Offline mode", value=not api_ready)
effective_offline = offline_toggle or not api_ready

view_mode = st.sidebar.radio(
    "View",
    ["Student", "Instructor", "Walkthrough"],
    label_visibility="collapsed",
)

st.sidebar.divider()
status_label = "Offline" if effective_offline else f"Connected · {MODEL_NAME}"
status_color = "#d97706" if effective_offline else "#16a34a"
st.sidebar.caption(status_label)

if view_mode == "Student":
    render_page_header(
        "GapFinder",
        "Identify weak prerequisites, trace examples, and strengthen core CS topics.",
        status_text=status_label,
        status_color=status_color,
    )
    render_student_workspace(force_offline=effective_offline)

elif view_mode == "Instructor":
    render_page_header(
        "Instructor Dashboard",
        "Track cohort readiness, attendance, common errors, and check-ins.",
        status_text=status_label,
        status_color=status_color,
    )
    render_faculty_workspace()

else:
    render_page_header(
        "Example walkthrough",
        "Step through a sample recovery flow from missed lectures to mastery.",
        status_text="Sample run",
        status_color="#4338ca",
    )

    replay = load_replay_demo()
    steps = replay["steps"]
    total = len(steps)
    st.session_state.setdefault("replay_step", total)
    cur = max(1, min(total, int(st.session_state["replay_step"])))

    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.2])
    if c1.button("First", width="stretch"):
        st.session_state["replay_step"] = 1
        st.rerun()
    if c2.button("Back", width="stretch"):
        st.session_state["replay_step"] = max(1, cur - 1)
        st.rerun()
    if c3.button("Next", type="primary", width="stretch"):
        st.session_state["replay_step"] = min(total, cur + 1)
        st.rerun()
    if c4.button("Show all", width="stretch"):
        st.session_state["replay_step"] = total
        st.rerun()

    def _replay_map_state(step_num: int) -> list[dict]:
        st_map = {
            "variables": {"concept_id": "variables", "status": "mastered", "best_score": 5},
            "conditions": {"concept_id": "conditions", "status": "mastered", "best_score": 4},
            "loops": {"concept_id": "loops", "status": "mastered", "best_score": 4},
            "functions": {"concept_id": "functions", "status": "learning", "best_score": None},
            "recursion": {"concept_id": "recursion", "status": "learning", "best_score": None},
        }
        if step_num >= 2:
            st_map["recursion"] = {"concept_id": "recursion", "status": "weak", "best_score": 2}
        if step_num >= 3:
            st_map["functions"] = {"concept_id": "functions", "status": "weak", "best_score": None}
        if step_num >= 6:
            st_map["functions"] = {"concept_id": "functions", "status": "mastered", "best_score": 4}
        if step_num >= 7:
            st_map["recursion"] = {"concept_id": "recursion", "status": "learning", "best_score": 2}
        if step_num >= 8:
            st_map["recursion"] = {"concept_id": "recursion", "status": "mastered", "best_score": 5}
        return list(st_map.values())

    render_concept_map(_replay_map_state(cur), lang="en", highlight_concept=steps[cur - 1].get("target_concept"))
    st.progress(cur / total, text=f"Step {cur} of {total}")

    rm1, rm2 = st.columns([1.5, 1])
    with rm1:
        render_agent_trace(steps[:cur], title=f"Sequence ({cur}/{total})")
    with rm2:
        render_stat_card("Initial score", "2 / 5", "Recursion")
        render_stat_card(
            "Current score",
            "5 / 5" if cur >= 8 else ("4 / 5" if cur >= 6 else "In progress"),
            "Recursion" if cur >= 8 else ("Functions" if cur >= 6 else "Reviewing prerequisite"),
        )
        st.caption(replay["description"])
