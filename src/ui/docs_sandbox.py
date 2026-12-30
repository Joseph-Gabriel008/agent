"""Offline Python reference lookup for the docs module."""

from __future__ import annotations

import streamlit as st

_DOCS = [
    {
        "title": "Mutable Default Arguments",
        "keywords": ["mutable", "default", "list", "function", "arg", "args", "dict"],
        "summary": "Default arguments are evaluated once at function definition time. Use `None` as the default and create `[]` or `{}` inside the function body.",
    },
    {
        "title": "range(start, stop, step)",
        "keywords": ["range", "loop", "for", "bound", "step", "off-by-one"],
        "summary": "Generates integers starting at `start` up to — but excluding — `stop`. Use `range(1, n + 1)` to include `n`.",
    },
    {
        "title": "Variable Scope & LEGB",
        "keywords": ["scope", "local", "global", "unbound", "variable", "legb"],
        "summary": "Names resolve in order: Local, Enclosing, Global, Built-in. Assigning inside a function creates a local name unless declared `global` or returned.",
    },
    {
        "title": "Short-Circuit Boolean Evaluation",
        "keywords": ["short", "circuit", "short-circuit", "and", "or", "bool", "condition", "truthy"],
        "summary": "`A and B` stops as soon as `A` is falsy; `A or B` stops when `A` is truthy. Put bounds checks on the left to guard indexing or division.",
    },
    {
        "title": "Recursion Limit & Call Stack",
        "keywords": ["recursion", "stack", "base", "case", "error", "depth"],
        "summary": "Every recursive function needs a terminating base case and a shrinking step. Python defaults to ~1000 stack frames with no tail-call optimization.",
    },
    {
        "title": "return vs print()",
        "keywords": ["return", "print", "none", "nonetype", "function", "output"],
        "summary": "`print()` writes to stdout and returns `None`. Always use `return` when callers need the computed value.",
    },
]


def render_docs_sandbox() -> bool:
    st.caption("Try: `mutable`, `range`, `scope`, `recursion`, `return`, `short-circuit`")
    query = st.text_input("Search reference", key="docs_sandbox_query", placeholder="Search a concept...")
    if not query.strip():
        return False

    q_low = query.strip().lower()
    tokens = [t for t in q_low.replace("-", " ").split() if t]
    matches = [
        d for d in _DOCS
        if q_low in d["title"].lower()
        or q_low in d["summary"].lower()
        or any(tok in kw for tok in tokens for kw in d["keywords"])
    ]
    if not matches:
        st.info("No entries matched. Try `range`, `scope`, `recursion`, `return`, or `mutable`.")
        return False

    for m in matches:
        with st.container(border=True):
            st.markdown(f"**{m['title']}**")
            st.write(m["summary"])
    return True
