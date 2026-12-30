"""Security helpers: salted scrypt hashing, faculty RBAC checks, and strict PII firewall."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from typing import Any

from src.schemas import SafeLLMContext

_SENSITIVE_KEYS = {
    "name",
    "nickname",
    "full_name",
    "student_name",
    "email",
    "pin",
    "pin_hash",
    "password",
    "password_hash",
    "phone",
    "address",
    "attendance_records",
    "attendance_dates",
}

_BLOCKED_LABEL_PATTERNS = (
    re.compile(r"\bdropout\s*risk\b", re.IGNORECASE),
    re.compile(r"\bdrop[-\s]?out\b", re.IGNORECASE),
    re.compile(r"\bhope\s*less\b", re.IGNORECASE),
    re.compile(r"\bfailure\s+student\b", re.IGNORECASE),
)


def hash_secret(secret: str, salt: str | None = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(
        secret.encode("utf-8"),
        salt=bytes.fromhex(salt_hex),
        n=2**14,
        r=8,
        p=1,
        dklen=32,
    ).hex()
    return f"scrypt${salt_hex}${digest}"


def verify_secret(secret: str, stored_hash: str) -> bool:
    try:
        scheme, salt_hex, _ = stored_hash.split("$", 2)
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    candidate = hash_secret(secret, salt=salt_hex)
    return hmac.compare_digest(candidate, stored_hash)


def sanitize_context_for_llm(raw_state: dict[str, Any]) -> SafeLLMContext:
    """Strip names, emails, PINs, and raw attendance logs before any LLM call."""
    student_id = str(raw_state.get("student_id") or raw_state.get("learner_token") or "CS-ANON")
    if not re.fullmatch(r"CS-[A-Za-z0-9_-]{1,12}", student_id):
        short_hash = hashlib.sha256(student_id.encode("utf-8")).hexdigest()[:6].upper()
        student_id = f"CS-{short_hash}"

    lang = raw_state.get("lang", "en")
    if lang not in ("en", "tanglish"):
        lang = "en"

    return SafeLLMContext(
        learner_token=student_id,
        lang=lang,
        current_concept=str(raw_state.get("current_concept", "variables")),
        weak_concept=raw_state.get("weak_concept"),
        mastered_concepts=list(raw_state.get("mastered_concepts", [])),
        last_score=raw_state.get("last_score"),
        quiz_total=int(raw_state.get("quiz_total", 5)),
        retries_used=int(raw_state.get("retries_used", 0)),
        max_retries=int(raw_state.get("max_retries", 2)),
        recent_misconceptions=list(raw_state.get("recent_misconceptions", []))[:6],
        consecutive_absences=int(raw_state.get("consecutive_absences", 0)),
        needs_study_module=bool(raw_state.get("needs_study_module", False)),
        faculty_requested_summary=bool(raw_state.get("faculty_requested_summary", False)),
        available_agents=list(raw_state.get("available_agents", [])),
    )


def assert_no_pii_in_payload(payload: dict[str, Any]) -> bool:
    for key in payload:
        if key.lower() in _SENSITIVE_KEYS:
            return False
    return True


def scrub_harmful_labels(text: str) -> str:
    cleaned = text
    for pattern in _BLOCKED_LABEL_PATTERNS:
        cleaned = pattern.sub("needs academic support", cleaned)
    return cleaned


def require_faculty_role(session_role: str | None) -> bool:
    return session_role == "faculty"
