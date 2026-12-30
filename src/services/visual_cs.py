"""Offline conceptual memory & execution-model diagrams for CS undergraduates."""

from __future__ import annotations

import html


def render_concept_diagram(concept_id: str, lang: str = "en") -> str:
    """Return a clean HTML mental-model diagram for Python core concepts (100% offline)."""
    if concept_id == "variables":
        caption = "Reference Binding: b = a points to the SAME list object" if lang == "en" else "Alias vs Copy: b = a same list object-a point pannum"
        body = (
            "<div style='display:flex;gap:14px;flex-wrap:wrap;align-items:center;font-family:monospace;font-size:13px;'>"
            "<div style='background:#e0e7ff;border:1.5px solid #4f46e5;border-radius:8px;padding:6px 12px;font-weight:700;'>a ──┐</div>"
            "<div style='background:#e0e7ff;border:1.5px solid #4f46e5;border-radius:8px;padding:6px 12px;font-weight:700;'>b ──┤</div>"
            "<span style='font-size:18px;font-weight:800;color:#4f46e5;'>→</span>"
            "<div style='background:#ecfdf5;border:2px solid #059669;border-radius:10px;padding:8px 14px;font-weight:700;'>Heap: [1, 2, 3]</div>"
            "<div style='background:#fef3c7;border:1.5px dashed #d97706;border-radius:8px;padding:6px 12px;'>c = a.copy() → new [1, 2, 3]</div>"
            "</div>"
        )
    elif concept_id == "conditions":
        caption = "Evaluation Pipeline: First True branch wins; `and` short-circuits on False" if lang == "en" else "if/elif Order: First True win; `and` left False na stop!"
        body = (
            "<div style='display:flex;gap:10px;flex-wrap:wrap;align-items:center;font-size:12.5px;font-weight:700;'>"
            "<span style='background:#e0e7ff;border:1.5px solid #4f46e5;padding:6px 11px;border-radius:8px;'>if score >= 85</span>"
            "<span>→ False →</span>"
            "<span style='background:#cffafe;border:1.5px solid #0891b2;padding:6px 11px;border-radius:8px;'>elif score >= 70</span>"
            "<span>→ True →</span>"
            "<span style='background:#d1fae5;border:2px solid #059669;padding:6px 11px;border-radius:8px;'>Return 'B' (STOP)</span>"
            "</div>"
        )
    elif concept_id == "loops":
        caption = "Dry-Run Table for for i in range(1, 5): total += i" if lang == "en" else "Loop Trace Table (range stop value 5 excluded!)"
        body = (
            "<table style='width:100%;border-collapse:collapse;font-family:monospace;font-size:12.5px;'>"
            "<tr style='background:#f1f5f9;'><th style='border:1px solid #cbd5e1;padding:4px;'>Iter</th><th style='border:1px solid #cbd5e1;padding:4px;'>i</th><th style='border:1px solid #cbd5e1;padding:4px;'>total (before)</th><th style='border:1px solid #cbd5e1;padding:4px;'>total (after)</th></tr>"
            "<tr><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>1</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>1</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>0</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'><b>1</b></td></tr>"
            "<tr><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>2</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>2</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>1</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'><b>3</b></td></tr>"
            "<tr><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>3</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>3</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>3</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'><b>6</b></td></tr>"
            "<tr><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>4</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>4</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'>6</td><td style='border:1px solid #cbd5e1;padding:4px;text-align:center;'><b>10</b></td></tr>"
            "</table>"
        )
    elif concept_id == "functions":
        caption = "Caller vs Callee: `return` passes a value back; `print` yields None" if lang == "en" else "Caller vs Callee: `return` value tharum; `print` None dhaan"
        body = (
            "<div style='display:flex;gap:12px;flex-wrap:wrap;align-items:center;font-family:monospace;font-size:12.5px;'>"
            "<span style='background:#f1f5f9;border:1.5px solid #64748b;padding:7px 11px;border-radius:8px;'>Caller: res = f(5)</span>"
            "<span>→</span>"
            "<span style='background:#e0e7ff;border:1.5px solid #4f46e5;padding:7px 11px;border-radius:8px;'>Local frame: n = 5</span>"
            "<span>→ return 10 →</span>"
            "<span style='background:#d1fae5;border:2px solid #059669;padding:7px 11px;border-radius:8px;'>res == 10</span>"
            "</div>"
        )
    else:  # recursion
        caption = "LIFO Call Stack: fact(3) → fact(2) → fact(1) Base Case → Unwind" if lang == "en" else "LIFO Call Stack: push down to base case, pop up with return!"
        body = (
            "<div style='display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-family:monospace;font-size:12.5px;'>"
            "<div style='background:#e0e7ff;border:1.5px solid #4f46e5;padding:6px 10px;border-radius:8px;'>fact(3): 3 * ?</div>"
            "<span>→</span>"
            "<div style='background:#cffafe;border:1.5px solid #0891b2;padding:6px 10px;border-radius:8px;'>fact(2): 2 * ?</div>"
            "<span>→</span>"
            "<div style='background:#fef3c7;border:2px solid #d97706;padding:6px 10px;border-radius:8px;'>fact(1) → returns 1</div>"
            "<span>→ unwind →</span>"
            "<div style='background:#d1fae5;border:2px solid #059669;padding:6px 10px;border-radius:8px;'><b>6</b></div>"
            "</div>"
        )

    return (
        "<div style='background:#ffffff;border:1px solid #cbd5e1;border-radius:12px;padding:10px 14px;margin:8px 0 12px;'>"
        f"<div style='font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:0.04em;color:#475569;margin-bottom:7px;'>Mental Model · {html.escape(caption)}</div>"
        f"{body}</div>"
    )
