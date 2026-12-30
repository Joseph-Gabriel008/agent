"""Printable HTML study guides & 5-topic exam revision booklet (with faculty answer key)."""

from __future__ import annotations

import hashlib
import html
from pathlib import Path

from src.config import WORKSHEET_CACHE_DIR, ensure_runtime_dirs
from src.db import register_cached_resource
from src.rules import load_concept_chain, load_question_bank
from src.schemas import LangCode


def generate_worksheet_html(
    concept_id: str,
    lang: LangCode = "en",
    include_answer_key: bool = True,
    max_questions: int = 8,
) -> str:
    chain = {c["id"]: c for c in load_concept_chain()}
    meta = chain.get(concept_id, {"title_en": concept_id.title(), "title_tanglish": concept_id, "summary_en": "", "summary_tanglish": ""})
    title = meta["title_tanglish"] if lang == "tanglish" else meta["title_en"]
    summary = meta["summary_tanglish"] if lang == "tanglish" else meta["summary_en"]

    bank = [q for q in load_question_bank() if q.concept == concept_id][:max_questions]
    rows_html: list[str] = []
    key_html: list[str] = []

    for idx, q in enumerate(bank, start=1):
        code_block = f"<pre><code>{html.escape(q.code_snippet)}</code></pre>" if q.code_snippet else ""
        opts = "".join(f"<li><strong>{o.id}.</strong> {html.escape(o.text)}</li>" for o in q.options)
        rows_html.append(f"<div class='q'><h3>Q{idx}. {html.escape(q.prompt)}</h3>{code_block}<ul>{opts}</ul></div>")
        correct_opt = next((o for o in q.options if o.id == q.correct_option), None)
        correct_label = html.escape(correct_opt.text if correct_opt else q.correct_option)
        key_html.append(f"<li><strong>Q{idx}:</strong> {q.correct_option} — {correct_label}</li>")

    answer_section = ""
    if include_answer_key:
        answer_section = f"<section class='key'><h2>Faculty Answer Key</h2><ol>{''.join(key_html)}</ol></section>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>GapFinder AI Study Sheet — {html.escape(title)}</title>
<style>
  body {{ font-family: Arial, sans-serif; max-width: 820px; margin: 24px auto; color: #0f172a; line-height: 1.5; }}
  header {{ border-bottom: 3px solid #4f46e5; padding-bottom: 12px; margin-bottom: 18px; }}
  h1 {{ margin: 0 0 4px; font-size: 24px; color: #1e293b; }}
  .meta {{ display: flex; justify-content: space-between; font-size: 13px; margin-top: 8px; color: #475569; }}
  .q {{ border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px 16px; margin-bottom: 12px; page-break-inside: avoid; }}
  .q h3 {{ margin: 0 0 6px; font-size: 15px; }}
  pre {{ background: #f1f5f9; border-radius: 8px; padding: 8px 10px; overflow-x: auto; font-size: 13px; }}
  ul {{ list-style: none; padding: 0; margin: 6px 0 0; display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
  .key {{ margin-top: 28px; border-top: 2px dashed #64748b; padding-top: 14px; page-break-before: always; }}
  .key h2 {{ font-size: 18px; color: #4f46e5; }}
</style>
</head>
<body>
<header>
  <h1>GapFinder AI — {html.escape(title)}</h1>
  <p>{html.escape(summary)}</p>
  <div class="meta"><span>Student ID / Handle: ___________________</span><span>Date: _______________</span></div>
</header>
{''.join(rows_html)}
{answer_section}
</body>
</html>"""


def save_worksheet_file(concept_id: str, lang: LangCode = "en", cache_dir: Path | None = None, db_path: Path | None = None) -> Path:
    ensure_runtime_dirs()
    root = Path(cache_dir or WORKSHEET_CACHE_DIR)
    root.mkdir(parents=True, exist_ok=True)
    html_doc = generate_worksheet_html(concept_id, lang=lang, include_answer_key=True)
    key = hashlib.sha256(f"ws:{concept_id}:{lang}".encode("utf-8")).hexdigest()[:16]
    out_path = root / f"studysheet_{concept_id}_{lang}_{key}.html"
    out_path.write_text(html_doc, encoding="utf-8")
    register_cached_resource(key, "worksheet", lang, str(out_path), db_path=db_path)
    return out_path


def generate_revision_packet_html(lang: LangCode = "en", include_answer_key: bool = True, questions_per_concept: int = 3) -> str:
    chain = load_concept_chain()
    bank = load_question_bank()
    sections: list[str] = []
    answer_sections: list[str] = []

    for meta in chain:
        cid = meta["id"]
        title = meta["title_tanglish"] if lang == "tanglish" else meta["title_en"]
        summary = meta["summary_tanglish"] if lang == "tanglish" else meta["summary_en"]
        qs = [q for q in bank if q.concept == cid][:questions_per_concept]
        q_cards = []
        key_items = []
        for idx, q in enumerate(qs, start=1):
            code_block = f"<pre><code>{html.escape(q.code_snippet)}</code></pre>" if q.code_snippet else ""
            opts = "".join(f"<li><strong>{o.id}.</strong> {html.escape(o.text)}</li>" for o in q.options)
            q_cards.append(f"<div class='q'><h4>{idx}. {html.escape(q.prompt)}</h4>{code_block}<ul>{opts}</ul></div>")
            key_items.append(f"<li><strong>{idx}:</strong> {q.correct_option}</li>")
        sections.append(f"<section class='topic'><h2>{html.escape(title)}</h2><p class='sub'>{html.escape(summary)}</p>{''.join(q_cards)}</section>")
        answer_sections.append(f"<div><strong>{html.escape(title)}:</strong> <ol class='inline'>{''.join(key_items)}</ol></div>")

    key_block = f"<section class='key'><h2>Faculty Answer Key</h2>{''.join(answer_sections)}</section>" if include_answer_key else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>GapFinder AI — 5-Topic Exam Revision Booklet</title>
<style>
  body {{ font-family: Arial, sans-serif; max-width: 840px; margin: 20px auto; color: #0f172a; line-height: 1.45; }}
  header {{ border-bottom: 3px solid #0891b2; padding-bottom: 10px; margin-bottom: 18px; }}
  h1 {{ margin: 0; color: #0f172a; }}
  .topic {{ margin-bottom: 22px; page-break-inside: avoid; }}
  .topic h2 {{ color: #4f46e5; margin-bottom: 4px; }}
  .sub {{ color: #475569; margin-top: 0; font-size: 13px; }}
  .q {{ border: 1px solid #cbd5e1; border-radius: 10px; padding: 10px 14px; margin-bottom: 10px; }}
  pre {{ background: #f1f5f9; border-radius: 6px; padding: 7px 10px; font-size: 12.5px; }}
  ul {{ list-style: none; padding: 0; margin: 4px 0 0; display: grid; grid-template-columns: 1fr 1fr; gap: 5px; }}
  .key {{ border-top: 2px dashed #64748b; padding-top: 12px; page-break-before: always; }}
  ol.inline {{ display: inline-flex; gap: 16px; padding-left: 16px; margin: 4px 0; }}
</style>
</head>
<body>
<header>
  <h1>GapFinder AI — 5-Topic Exam Revision Booklet</h1>
  <p>Student Handle: _______________________ &nbsp;&nbsp; Date: ______________</p>
</header>
{''.join(sections)}
{key_block}
</body>
</html>"""
