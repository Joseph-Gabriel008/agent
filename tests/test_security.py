"""Tests for salted scrypt hashing, faculty RBAC, PII firewall, and label scrubbing."""

from src.security import (
    assert_no_pii_in_payload,
    hash_secret,
    require_faculty_role,
    sanitize_context_for_llm,
    scrub_harmful_labels,
    verify_secret,
)


def test_scrypt_hash_and_verify():
    hashed = hash_secret("2468")
    assert hashed.startswith("scrypt$")
    assert verify_secret("2468", hashed) is True
    assert verify_secret("0000", hashed) is False


def test_pii_firewall_strips_names_and_attendance():
    raw = {
        "student_id": "Arun Kumar",
        "nickname": "Arun",
        "email": "arun@college.edu",
        "attendance_records": [{"date": "2026-12-01", "status": "absent"}],
        "current_concept": "recursion",
        "last_score": 2,
    }
    safe = sanitize_context_for_llm(raw)
    payload = safe.model_dump()
    assert assert_no_pii_in_payload(payload) is True
    assert safe.learner_token.startswith("CS-")
    assert "Arun" not in safe.learner_token


def test_harmful_label_scrubbed_and_rbac():
    assert "dropout" not in scrub_harmful_labels("Student is a dropout risk").lower()
    assert require_faculty_role("faculty") is True
    assert require_faculty_role("student") is False
    assert require_faculty_role(None) is False
