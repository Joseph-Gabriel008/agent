"""Central configuration for GapFinder AI (college academic mentor)."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
CACHE_DIR = BASE_DIR / "cache"
AUDIO_CACHE_DIR = CACHE_DIR / "audio"
WORKSHEET_CACHE_DIR = CACHE_DIR / "worksheets"

DB_PATH = Path(os.getenv("GAPFINDER_DB_PATH", str(DATA_DIR / "gapfinder_ai.db")))
CONCEPT_CHAIN_PATH = DATA_DIR / "concept_chain.json"
QUESTIONS_PATH = DATA_DIR / "questions.json"
STUDY_MODULES_PATH = DATA_DIR / "study_modules.json"
FALLBACK_LESSONS_PATH = DATA_DIR / "fallback_lessons.json"
DEMO_REPLAY_PATH = DATA_DIR / "demo_replay.json"

# LLM configuration (never hardcode API keys)
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
FORCE_OFFLINE = os.getenv("GAPFINDER_OFFLINE", "false").lower() in {"1", "true", "yes"}

# Faculty dashboard demo credentials (stored as salted scrypt hash in SQLite)
DEFAULT_FACULTY_USERNAME = os.getenv("FACULTY_USERNAME", "faculty").strip() or "faculty"
DEFAULT_FACULTY_PASSWORD = os.getenv("FACULTY_PASSWORD", "gapfinder-faculty-demo").strip() or "gapfinder-faculty-demo"

# Pedagogical & guardrail constants (enforced strictly in Python)
CONCEPT_ORDER: tuple[str, ...] = (
    "variables",
    "conditions",
    "loops",
    "functions",
    "recursion",
)
QUIZ_LENGTH = 5
PASS_MARK = 4
PASS_PERCENT = 70.0
MAX_RETRIES_PER_CONCEPT = 2
MAX_AGENT_STEPS_PER_TURN = 6
MAX_PLAN_STEPS = 4

# Attendance & faculty-only academic check-in thresholds
ATTENDANCE_WINDOW_DAYS = 14
LOW_ATTENDANCE_THRESHOLD = 0.65
CONSECUTIVE_ABSENCE_THRESHOLD = 3
CONCEPT_FAILURE_FLAG_THRESHOLD = 3

# Shared lab-workstation session limits (seconds)
SESSION_DURATION_SECONDS = 25 * 60
IDLE_LOGOUT_SECONDS = 5 * 60

SUPPORTED_LANGS: dict[str, str] = {
    "en": "English",
    "tanglish": "Tanglish",
}

AGENT_NAMES: tuple[str, ...] = (
    "diagnostic",
    "planner",
    "tutor",
    "evaluator",
    "continuity",
    "study_coach",
    "resource",
    "faculty_assistant",
    "complete",
)


def is_api_configured() -> bool:
    """Return True only when a non-placeholder Gemini key is present and offline mode is not forced."""
    if FORCE_OFFLINE:
        return False
    if not GOOGLE_API_KEY:
        return False
    lowered = GOOGLE_API_KEY.lower()
    if "your_" in lowered or "placeholder" in lowered or "example" in lowered:
        return False
    return True


def ensure_runtime_dirs() -> None:
    """Create runtime cache and data directories if missing."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    WORKSHEET_CACHE_DIR.mkdir(parents=True, exist_ok=True)
