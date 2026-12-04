"""Tests for capri_runtime.product_capability_patterns (S523)."""

import dataclasses

import pytest

from capri_runtime.product_capability_patterns import (
    AREA_RESTATE, AREA_CONSTRAINTS, AREA_CONTRACT, AREA_NON_GOALS, AREA_OPEN, AREA_HANDOFF,
    ANTI_PATTERNS, PATTERN_AREAS, ProductCapabilityReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_product_capability_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("restate capability outcome changes", AREA_RESTATE),
    ("resolve constraints invariants boundaries", AREA_CONSTRAINTS),
    ("implementation contract actors states", AREA_CONTRACT),
    ("non goals does not own", AREA_NON_GOALS),
    ("open questions blockers", AREA_OPEN),
    ("handoff next ecc lane", AREA_HANDOFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_restate():
    assert classify_pattern_area("unrelated") == AREA_RESTATE


@pytest.mark.parametrize("area", [AREA_RESTATE, AREA_CONSTRAINTS, AREA_CONTRACT, AREA_NON_GOALS, AREA_OPEN, AREA_HANDOFF])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_RESTATE)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("capability restated, constraints defined, contract, non goals, open questions, handoff") == []


def test_detect_invented_truth():
    assert "invented_truth" in detect_anti_pattern("capability plan that invents truth and assumes the answer")


def test_detect_blurred_promises():
    assert "blurred_promises" in detect_anti_pattern("blur the promise and mix implementation into user visible promises")


def test_detect_smoothed_conflict():
    assert "smoothed_conflict" in detect_anti_pattern("smooth over the conflict with existing repo constraints")


def test_detect_scattered_notes():
    assert "scattered_notes" in detect_anti_pattern("scattered notes and no reusable artifact for the capability")


def test_detect_missing_constraints():
    assert "missing_constraints" in detect_anti_pattern("capability plan with no constraint and without invariant")


def test_detect_missing_non_goals():
    assert "missing_non_goals" in detect_anti_pattern("plan with no non goal and without a non goal")


def test_detect_missing_open():
    assert "missing_open" in detect_anti_pattern("open question review with no open question and without open")


def test_detect_no_handoff():
    assert "no_handoff" in detect_anti_pattern("capability with no handoff and no next lane")


def test_review_is_frozen_dataclass():
    review = review_product_capability_code("restate capability")
    assert isinstance(review, ProductCapabilityReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_RESTATE
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_product_capability_code("capability that invents truth and smooths over the conflict")
    assert "invented_truth" in review.anti_patterns
    assert "smoothed_conflict" in review.anti_patterns


def test_format_review_renders():
    review = review_product_capability_code("restate capability")
    text = format_review(review)
    assert "Product Capability" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_product_capability_code("capability with no handoff and no next lane")
    text = format_review(review)
    assert "no_handoff" in text


def test_product_capability_patterns_restate_capability_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_restate_capability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_restate_capability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_resolve_constraints_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_resolve_constraints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_resolve_constraints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_implementation_contract_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_implementation_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_implementation_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_non_goals_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_non_goals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_non_goals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_open_questions_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_open_questions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_open_questions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_translate_handoff_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_translate_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_translate_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_invented_truth_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_invented_truth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_invented_truth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_blurred_promises_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_blurred_promises_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_blurred_promises_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_smoothed_conflict_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_smoothed_conflict_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_smoothed_conflict_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_scattered_notes_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_scattered_notes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_scattered_notes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_missing_constraints_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_missing_constraints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_missing_constraints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_missing_non_goals_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_missing_non_goals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_missing_non_goals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_missing_open_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_missing_open_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_missing_open_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_product_capability_patterns_anti_no_handoff_decision():
    import capri_runtime.product_capability_patterns as m
    r1 = m.product_capability_patterns_anti_no_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.product_capability_patterns_anti_no_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
