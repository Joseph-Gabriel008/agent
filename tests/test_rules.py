"""Tests for college CS question bank, grading, backtracking, and retry limit."""

from src.config import CONCEPT_ORDER, MAX_RETRIES_PER_CONCEPT, PASS_MARK, QUIZ_LENGTH
from src.rules import (
    evaluate_retry_outcome,
    get_next_concept,
    get_previous_concept,
    grade_quiz,
    load_question_bank,
    select_quiz_questions,
)


def test_question_bank_has_10_per_concept_with_misconceptions():
    bank = load_question_bank()
    assert len(bank) == 50
    for concept in CONCEPT_ORDER:
        items = [q for q in bank if q.concept == concept]
        assert len(items) == 10, f"{concept} should have 10 MCQs"
        for q in items:
            assert len(q.options) == 4
            wrong_opts = [o for o in q.options if o.id != q.correct_option]
            assert len(wrong_opts) == 3
            for w in wrong_opts:
                assert w.misconception_code


def test_concept_chain_links():
    assert get_previous_concept("variables") is None
    assert get_previous_concept("recursion") == "functions"
    assert get_next_concept("variables") == "conditions"
    assert get_next_concept("recursion") is None


def test_grading_pass_mark_and_misconceptions():
    qs = select_quiz_questions("loops", count=QUIZ_LENGTH, seed=11)
    answers_4 = {q.id: q.correct_option for q in qs}
    wrong0 = next(o.id for o in qs[0].options if o.id != qs[0].correct_option)
    answers_4[qs[0].id] = wrong0
    res_pass = grade_quiz("loops", qs, answers_4)
    assert res_pass.score == PASS_MARK
    assert res_pass.passed is True
    assert len(res_pass.misconception_codes) == 1

    answers_3 = dict(answers_4)
    wrong1 = next(o.id for o in qs[1].options if o.id != qs[1].correct_option)
    answers_3[qs[1].id] = wrong1
    res_fail = grade_quiz("loops", qs, answers_3)
    assert res_fail.score == 3
    assert res_fail.passed is False
    assert len(res_fail.misconception_codes) == 2


def test_retry_limit_stops_after_2_retries_and_flags_faculty():
    r1 = evaluate_retry_outcome("recursion", current_retries_used=0, passed=False)
    assert r1["flag_for_faculty"] is False
    assert r1["new_retries_used"] == 1
    assert r1["trace_back_to"] == "functions"

    r2 = evaluate_retry_outcome("recursion", current_retries_used=1, passed=False)
    assert r2["flag_for_faculty"] is False
    assert r2["new_retries_used"] == 2

    r3 = evaluate_retry_outcome("recursion", current_retries_used=MAX_RETRIES_PER_CONCEPT, passed=False)
    assert r3["flag_for_faculty"] is True
    assert r3["trace_back_to"] is None

    rp = evaluate_retry_outcome("functions", current_retries_used=1, passed=True)
    assert rp["new_status"] == "mastered"
    assert rp["new_retries_used"] == 0
    assert rp["unlock_next"] == "recursion"
