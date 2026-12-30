"""Clean HTML prerequisite chain, interactive code tracer, and activity log renderer."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.config import CONCEPT_ORDER
from src.services.code_tracer import get_trace

_STATUS_LABEL = {
    "mastered": "Mastered",
    "learning": "In progress",
    "weak": "Needs review",
    "locked": "Not started",
}


def build_concept_svg(
    mastery_rows: list[dict[str, Any]],
    highlight_concept: str | None = None,
) -> str:
    """Exportable SVG representation (kept for tests and external exports)."""
    by_id = {r["concept_id"]: r for r in mastery_rows}
    parts = ['<svg viewBox="0 0 700 100" xmlns="http://www.w3.org/2000/svg">']
    for i, c in enumerate(CONCEPT_ORDER):
        row = by_id.get(c, {})
        score = f"{row['best_score']}/5" if row.get("best_score") is not None else "—"
        x = 10 + i * 138
        stroke = "#4338ca" if c == highlight_concept else "#cbd5e1"
        parts.append(f'<rect x="{x}" y="20" width="120" height="60" rx="8" fill="#ffffff" stroke="{stroke}"/>')
        parts.append(f'<text x="{x + 60}" y="48" text-anchor="middle" font-size="12">{c.title()}</text>')
        parts.append(f'<text x="{x + 60}" y="66" text-anchor="middle" font-size="11">{score}</text>')
    parts.append("</svg>")
    return "".join(parts)


def render_concept_map(
    mastery_rows: list[dict[str, Any]],
    lang: str = "en",
    highlight_concept: str | None = None,
) -> None:
    """Render crisp, sanitizer-safe HTML/CSS prerequisite progress chain."""
    by_id = {r["concept_id"]: r for r in mastery_rows}
    items = []
    for i, c in enumerate(CONCEPT_ORDER):
        row = by_id.get(c, {})
        status = row.get("status", "locked")
        cls = f"gf-node gf-node-{status}" + (" gf-node-focus" if c == highlight_concept else "")
        score_txt = f"{row['best_score']}/5" if row.get("best_score") is not None else "—"
        label = _STATUS_LABEL.get(status, "Not started")
        items.append(
            f'<div class="{cls}">'
            f'<div class="gf-node-title">{html.escape(c.title())}</div>'
            f'<div class="gf-node-meta">{html.escape(label)} · {html.escape(score_txt)}</div>'
            f'</div>'
        )
        if i < len(CONCEPT_ORDER) - 1:
            items.append('<div class="gf-arrow">→</div>')
    st.markdown(f'<div class="gf-chain">{"".join(items)}</div>', unsafe_allow_html=True)


def render_interactive_code_tracer(concept_id: str, key_prefix: str = "tracer") -> None:
    spec = get_trace(concept_id)
    steps = spec["steps"]
    idx_key = f"{key_prefix}_{concept_id}_step"
    idx = max(0, min(len(steps) - 1, int(st.session_state.get(idx_key, 0))))
    cur = steps[idx]

    with st.container(border=True):
        top1, top2, top3, top4 = st.columns([3.4, 0.75, 0.75, 0.75])
        top1.markdown(f"**{spec['title']}**  <span style='color:#6b7280;font-size:0.82rem;'>Step {idx + 1} of {len(steps)}</span>", unsafe_allow_html=True)
        if top2.button("Prev", key=f"{idx_key}_p", width="stretch", disabled=(idx == 0)):
            st.session_state[idx_key] = idx - 1
            st.rerun()
        if top3.button("Next", key=f"{idx_key}_n", type="primary", width="stretch", disabled=(idx == len(steps) - 1)):
            st.session_state[idx_key] = idx + 1
            st.rerun()
        if top4.button("Reset", key=f"{idx_key}_r", width="stretch"):
            st.session_state[idx_key] = 0
            st.rerun()

        c_code, c_state = st.columns([1.3, 1])
        with c_code:
            code_lines = []
            for li, text in enumerate(spec["code"]):
                cls = "gf-cline active" if li == cur["line"] else "gf-cline"
                code_lines.append(f'<div class="{cls}"><span class="gf-lnum">{li + 1}</span><span>{html.escape(text)}</span></div>')
            st.markdown(f'<div class="gf-codebox">{"".join(code_lines)}</div>', unsafe_allow_html=True)
        with c_state:
            st.markdown("**Variables**")
            vars_text = "  ".join(f"`{k} = {v}`" for k, v in cur["vars"].items())
            st.markdown(vars_text)
            st.markdown("**Call stack**")
            st.markdown(" → ".join(f"`{f}`" for f in cur["stack"]))
            if cur["out"]:
                st.code(cur["out"], language="text")
            st.caption(cur["note"])


def render_agent_trace(
    traces: list[dict[str, Any]],
    title: str = "Activity Log",
    max_items: int = 12,
) -> None:
    st.markdown(f"**{html.escape(title)}**")
    if not traces:
        st.info("No activity recorded yet.")
        return

    for idx, item in enumerate(traces[:max_items], start=1):
        agent = str(item.get("agent_name", "tutor"))
        mode = str(item.get("mode", "offline")).lower()
        concept = str(item.get("target_concept") or "general")
        latency = int(item.get("latency_ms", 0))
        reason = str(item.get("reason", ""))
        ts = str(item.get("created_at") or item.get("timestamp") or "")
        rejected = item.get("rejected_original")

        card_cls = "gf-log-item gf-log-warn" if rejected else "gf-log-item"
        guard_html = (
            f"<div style='margin-top:5px;font-size:0.78rem;color:#92400e;'>Rule override: {html.escape(str(rejected))}</div>"
            if rejected
            else ""
        )
        ts_html = f"<span style='color:#9ca3af;font-size:0.74rem;margin-left:8px;'>{html.escape(ts)}</span>" if ts else ""

        st.markdown(
            f"""
            <div class="{card_cls}">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                    <div><strong>{idx}. {html.escape(agent)}</strong><span class="gf-tag">{html.escape(concept)}</span>{ts_html}</div>
                    <div><span class="gf-tag">{html.escape(mode)}</span><span class="gf-tag">{latency} ms</span></div>
                </div>
                <div style="margin-top:4px;color:#374151;">{html.escape(reason)}</div>
                {guard_html}
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_attendance_strip(records: list[dict[str, Any]]) -> None:
    dots = []
    for r in records:
        st_code = r.get("status", "unmarked")
        day_num = str(r.get("date", ""))[-2:]
        cls = "gf-att-p" if st_code == "present" else ("gf-att-a" if st_code == "absent" else "gf-att-n")
        dots.append(f'<span class="gf-att-dot {cls}" title="{html.escape(r["date"])}: {st_code.title()}">{day_num}</span>')
    st.markdown(f'<div class="gf-att-strip">{"".join(dots)}</div>', unsafe_allow_html=True)
    st.caption("Green: present · Red: absent · Gray: unmarked")
