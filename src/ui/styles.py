"""Minimal, understated university learning app theme for GapFinder."""

from __future__ import annotations

import html
import streamlit as st


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1180px;
        }
        [data-testid="stSidebar"] {
            background: #fafafa;
            border-right: 1px solid #e5e7eb;
        }
        /* Clean underline tabs (like GitHub / Canvas / Linear) */
        .stTabs [data-baseweb="tab-list"] {
            gap: 1.25rem;
            border-bottom: 1px solid #e5e7eb;
            background: transparent;
            padding: 0;
        }
        .stTabs [data-baseweb="tab"] {
            padding: 0.5rem 0.15rem 0.65rem;
            font-weight: 500;
            font-size: 0.9rem;
            color: #6b7280;
            background: transparent;
            border: none;
            border-bottom: 2px solid transparent;
            border-radius: 0;
        }
        .stTabs [aria-selected="true"] {
            color: #111827 !important;
            font-weight: 600;
            border-bottom: 2px solid #4338ca !important;
            background: transparent !important;
        }
        /* Restrained button polish */
        .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
            border-radius: 8px !important;
            font-weight: 500 !important;
            font-size: 0.87rem !important;
        }
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
            background: #4338ca !important;
            border: 1px solid #4338ca !important;
            color: #ffffff !important;
        }
        /* Calm page header */
        .gf-page-head {
            border-bottom: 1px solid #e5e7eb;
            padding-bottom: 0.85rem;
            margin-bottom: 1.15rem;
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            flex-wrap: wrap;
            gap: 0.75rem;
        }
        .gf-page-head h1 {
            margin: 0;
            font-size: 1.45rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #111827;
        }
        .gf-page-head p {
            margin: 0.2rem 0 0;
            font-size: 0.89rem;
            color: #6b7280;
        }
        .gf-status-dot {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-right: 6px;
        }
        .gf-status-tag {
            font-size: 0.78rem;
            color: #4b5563;
            font-weight: 500;
            display: inline-flex;
            align-items: center;
        }
        /* Clean flat metric */
        .gf-stat {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 10px;
            padding: 0.8rem 1rem;
            margin-bottom: 0.6rem;
        }
        .gf-stat-label {
            font-size: 0.75rem;
            color: #6b7280;
            font-weight: 500;
        }
        .gf-stat-val {
            font-size: 1.48rem;
            font-weight: 700;
            color: #111827;
            margin-top: 0.15rem;
            line-height: 1.2;
        }
        .gf-stat-note {
            font-size: 0.74rem;
            color: #6b7280;
            margin-top: 0.15rem;
        }
        /* Prerequisite HTML chain (renders everywhere, zero SVG stripping) */
        .gf-chain {
            display: flex;
            align-items: stretch;
            gap: 0.45rem;
            overflow-x: auto;
            padding: 0.4rem 0 0.6rem;
            margin-bottom: 0.5rem;
        }
        .gf-node {
            flex: 1;
            min-width: 120px;
            background: #ffffff;
            border: 1px solid #d1d5db;
            border-radius: 10px;
            padding: 0.65rem 0.75rem;
        }
        .gf-node-mastered { background: #f0fdf4; border-color: #86efac; }
        .gf-node-learning { background: #fffbeb; border-color: #fcd34d; }
        .gf-node-weak { background: #fef2f2; border-color: #fca5a5; }
        .gf-node-focus { box-shadow: 0 0 0 2px #4338ca; border-color: #4338ca; }
        .gf-node-title {
            font-size: 0.86rem;
            font-weight: 600;
            color: #111827;
        }
        .gf-node-meta {
            font-size: 0.74rem;
            color: #4b5563;
            margin-top: 0.22rem;
        }
        .gf-arrow {
            display: flex;
            align-items: center;
            color: #9ca3af;
            font-size: 1rem;
            font-weight: 600;
            padding: 0 0.1rem;
        }
        /* Priority item */
        .gf-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.55rem 0.75rem;
            border-bottom: 1px solid #f3f4f6;
            font-size: 0.85rem;
        }
        .gf-row:last-child { border-bottom: none; }
        /* Code trace box */
        .gf-codebox {
            background: #111827;
            color: #e5e7eb;
            font-family: 'Cascadia Code', Consolas, monospace;
            font-size: 0.83rem;
            border-radius: 8px;
            padding: 0.65rem 0;
            overflow-x: auto;
        }
        .gf-cline {
            padding: 0.16rem 0.9rem;
            white-space: pre;
            display: flex;
            gap: 0.75rem;
        }
        .gf-cline.active {
            background: rgba(99, 102, 241, 0.35);
            border-left: 3px solid #818cf8;
            color: #ffffff;
        }
        .gf-lnum { color: #6b7280; min-width: 18px; text-align: right; user-select: none; }
        /* Plain engineering log item */
        .gf-log-item {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 0.65rem 0.85rem;
            margin-bottom: 0.45rem;
            font-size: 0.86rem;
        }
        .gf-log-warn { border-left: 3px solid #d97706; background: #fffbeb; }
        .gf-tag {
            display: inline-block;
            border-radius: 4px;
            padding: 0.08rem 0.42rem;
            font-size: 0.7rem;
            font-weight: 600;
            background: #f3f4f6;
            color: #374151;
            margin-left: 0.3rem;
        }
        /* Attendance strip */
        .gf-att-strip { display: flex; gap: 4px; flex-wrap: wrap; margin: 0.35rem 0; }
        .gf-att-dot {
            width: 24px; height: 24px; border-radius: 5px;
            display: inline-flex; align-items: center; justify-content: center;
            font-size: 0.66rem; font-weight: 600; color: #ffffff;
        }
        .gf-att-p { background: #16a34a; }
        .gf-att-a { background: #dc2626; }
        .gf-att-n { background: #e5e7eb; color: #6b7280; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, status_text: str = "", status_color: str = "#16a34a") -> None:
    right = ""
    if status_text:
        right = (
            f'<div class="gf-status-tag">'
            f'<span class="gf-status-dot" style="background:{html.escape(status_color)};"></span>'
            f'{html.escape(status_text)}</div>'
        )
    st.markdown(
        f"""
        <div class="gf-page-head">
            <div>
                <h1>{html.escape(title)}</h1>
                <p>{html.escape(subtitle)}</p>
            </div>
            {right}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(label: str, value: str | int, note: str = "") -> None:
    note_html = f'<div class="gf-stat-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f"""
        <div class="gf-stat">
            <div class="gf-stat-label">{html.escape(label)}</div>
            <div class="gf-stat-val">{html.escape(str(value))}</div>
            {note_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
