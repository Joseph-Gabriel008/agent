# GapFinder AI

An **agentic AI academic mentor** for **college CS & engineering students** and faculty.

Students often fail advanced topics like **recursion** because an earlier prerequisite like **functions** (`return` vs `print`, local scope) is weak. **GapFinder AI** diagnoses the root gap, builds a focused ≤4-step recovery study plan, explains concepts concisely in **English or Tanglish** with one concrete code example, re-tests using misconception-tagged MCQs (**zero student code execution**), tracks progress before & after, and escalates to faculty office hours after 2 failed retries.

> **Synthetic Demo Notice:** Pre-seeded students (`Arun`, `Priya`, `Divya`, `Karthik`) are made-up demo profiles for hackathon presentation.

---

## Architecture

```mermaid
flowchart TD
    UI["Streamlit UI (Student Portal / Faculty Dashboard / Replay Demo)"] --> AUTH["Auth & Lab Session Guard (scrypt PIN + 25m Turn / 5m Idle)"]
    AUTH --> GUARD["Python Rule Engine (Grading, Retry Cap=2, Flags, PII Firewall)"]
    GUARD -->|Online| SUP["Supervisor Agent (LangChain create_agent on LangGraph)"]
    GUARD -->|Offline / API Error| RULE["Offline Deterministic Router"]
    SUP -->|Structured JSON Decision| VALID["Decision Validator (Rejects Illegal Moves)"]
    VALID --> TOOLS["8 Specialist Subagent Tools"]
    RULE --> TOOLS
    TOOLS --> T1["diagnostic"]
    TOOLS --> T2["planner"]
    TOOLS --> T3["tutor (EN/Tanglish)"]
    TOOLS --> T4["evaluator"]
    TOOLS --> T5["continuity"]
    TOOLS --> T6["study_coach"]
    TOOLS --> T7["resource"]
    TOOLS --> T8["faculty_assistant"]
    GUARD --> DB[("SQLite DB + JSON Banks + Offline Cache")]
    VALID --> TRACE["Live Agent Trace & Graphviz Prerequisite Map"]
    RULE --> TRACE
```

---

## Core Capabilities
- **Supervisor Agent (`langchain.agents.create_agent` on LangGraph — no `langgraph-supervisor`)** powered by `gemini-3.5-flash-lite`, dynamically routing across 8 specialist tools with a live **Agent Trace**.
- **Prerequisite Chain:** `variables → conditions → loops → functions → recursion` with **50 verified college MCQs** (10/concept) tagged with real programming misconceptions (`ALIAS_VS_COPY`, `ELIF_ORDER_BUG`, `OFF_BY_ONE_RANGE`, `RETURN_VS_PRINT`, `MUTABLE_DEFAULT_ARG`, `MISSING_BASE_CASE`, `FORGOT_RETURN_RECURSE`, etc.).
- **Deterministic Python Guardrails:** Grading (≥4/5 pass), backtracking on failure, max 2 retries then office-hours escalation, harmful-label scrubbing, and **no student code execution**.
- **English & Tanglish Explanations** + offline **mental-model diagrams** (reference binding, evaluation pipeline, loop dry-run table, caller/callee frames, LIFO call stack).
- **6 Engineering Readiness Modules:** Debugging tracebacks, Git secret hygiene, offline Python docs search, ethical AI usage, spaced retrieval, and phishing awareness.
- **Faculty Command Center (password-protected):** Bulk lecture attendance, 14-day attendance strips, student deep-dive inspector, office-hours retry reset, misconception analytics (Plotly), editable advisor email drafts, printable study sheets + 5-topic exam revision booklet, CSV exports, and a live **Guardrail Simulator Lab**.
- **Three-Tier Reliability:** Live Gemini AI → **Offline Rule Router** → **Recorded Replay Demo** (`data/demo_replay.json`).

---

## Setup & Running

### 1. Environment (optional for live Gemini)
```powershell
Copy-Item .env.example .env
```
Add your `GOOGLE_API_KEY` to `.env` (defaults to `MODEL_NAME=gemini-3.5-flash-lite`). Without a key, the app runs seamlessly in **Offline Mode** and **Replay Demo** mode.

### 2. Run & Debug in IDE
Open the **Run and Debug** panel, select **`GapFinder AI`**, and press **`F5`** (configured in `.vscode/launch.json`). Terminal logs stay visible and `http://localhost:8501` opens automatically.

### 3. CLI Commands
```powershell
uv sync
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m data.seed_demo
.venv\Scripts\streamlit.exe run app.py
```

### Demo Credentials (Synthetic)
- **Faculty Dashboard:** `faculty` / `gapfinder-faculty-demo`
- **Student Portal:**
  - `CS-01` / `Arun` — PIN: `1234` (EN, 3 missed lectures + `recursion` 2/5 → 5/5 recovery)
  - `CS-02` / `Priya` — PIN: `2468` (Tanglish, Peer Mentor / TA)
  - `CS-03` / `Divya` — PIN: `1111` (Tanglish, paused after 2 retries on `loops`)
  - `CS-04` / `Karthik` — PIN: `4321` (EN, 50% 14-day attendance check-in)

---

## Limitations
- **Offline audio:** `gTTS` MP3 generation requires internet the first time; cached files play offline afterward.
- **Single-node SQLite:** Ideal for local/lab deployment; campus-wide multi-course rollout would use PostgreSQL.
- **Content scope:** Covers core Python/CS fundamentals (5 concepts, 50 MCQs); ready to extend with DSA, DBMS, or OS concept graphs via JSON.
