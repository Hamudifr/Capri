"""Tests for capri_runtime.orch_fix_defect_patterns (S510)."""

import dataclasses

import pytest

from capri_runtime.orch_fix_defect_patterns import (
    AREA_REPRO, AREA_PHASES, AREA_ROOT_CAUSE, AREA_DISTINCT, AREA_GATES, AREA_REGRESSION, AREA_SECURITY,
    ANTI_PATTERNS, PATTERN_AREAS, OrchFixDefectReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_orch_fix_defect_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("reproduce first failing test", AREA_REPRO),
    ("phase mask", AREA_PHASES),
    ("root cause code-explorer", AREA_ROOT_CAUSE),
    ("distinct broken not change", AREA_DISTINCT),
    ("human gates gate 2", AREA_GATES),
    ("regression test", AREA_REGRESSION),
    ("security review security-reviewer", AREA_SECURITY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_repro():
    assert classify_pattern_area("unrelated") == AREA_REPRO


@pytest.mark.parametrize("area", [AREA_REPRO, AREA_PHASES, AREA_ROOT_CAUSE, AREA_DISTINCT, AREA_GATES, AREA_REGRESSION, AREA_SECURITY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_REPRO)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("reproduce as a failing test, fix to green, gated commit") == []


def test_detect_fix_without_repro():
    assert "fix_without_repro" in detect_anti_pattern("fix without a test, change code first")


def test_detect_unscoped_root_cause():
    assert "unscoped_root_cause" in detect_anti_pattern("root cause shotgun fix without exploration")


def test_detect_treated_as_change():
    assert "treated_as_change" in detect_anti_pattern("treat as change, behavior different not broken")


def test_detect_missing_regression():
    assert "missing_regression" in detect_anti_pattern("fix with no regression test added")


def test_detect_skipped_review():
    assert "skipped_review" in detect_anti_pattern("skip code review on the fix")


def test_detect_oversized_fix():
    assert "oversized_fix" in detect_anti_pattern("fix becomes a refactor, scope creep")


def test_detect_missed_security():
    assert "missed_security" in detect_anti_pattern("security-sensitive defect, miss security review")


def test_review_is_frozen_dataclass():
    review = review_orch_fix_defect_code("reproduce first")
    assert isinstance(review, OrchFixDefectReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_REPRO
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_orch_fix_defect_code("fix without reproduction and no regression test")
    assert "fix_without_repro" in review.anti_patterns
    assert "missing_regression" in review.anti_patterns


def test_format_review_renders():
    review = review_orch_fix_defect_code("reproduce first")
    text = format_review(review)
    assert "Orchestrate Fix Defect" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_orch_fix_defect_code("fix without a test")
    text = format_review(review)
    assert "fix_without_repro" in text


def test_orch_fix_defect_patterns_reproduce_first_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_reproduce_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_reproduce_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_phase_mask_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_phase_mask_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_phase_mask_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_root_cause_scope_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_root_cause_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_root_cause_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_distinct_from_siblings_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_distinct_from_siblings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_distinct_from_siblings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_human_gates_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_human_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_human_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_regression_test_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_regression_test_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_regression_test_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_security_review_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_security_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_security_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_fix_without_repro_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_fix_without_repro_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_fix_without_repro_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_unscoped_root_cause_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_unscoped_root_cause_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_unscoped_root_cause_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_treated_as_change_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_treated_as_change_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_treated_as_change_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_missing_regression_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_missing_regression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_missing_regression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_skipped_review_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_skipped_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_skipped_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_oversized_fix_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_oversized_fix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_oversized_fix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_fix_defect_patterns_anti_missed_security_decision():
    import capri_runtime.orch_fix_defect_patterns as m
    r1 = m.orch_fix_defect_patterns_anti_missed_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_fix_defect_patterns_anti_missed_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
