"""Tests for capri_runtime.ai_first_engineering_patterns (S480)."""

import dataclasses

import pytest

from capri_runtime.ai_first_engineering_patterns import (
    AREA_PROCESS, AREA_ARCH, AREA_REVIEW, AREA_EVAL, AREA_CRITERIA, AREA_TESTING,
    ANTI_PATTERNS, PATTERN_AREAS, AiFirstEngineeringReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_ai_first_engineering_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("process shift", AREA_PROCESS),
    ("agent-friendly architecture", AREA_ARCH),
    ("code review", AREA_REVIEW),
    ("eval coverage", AREA_EVAL),
    ("acceptance criteria", AREA_CRITERIA),
    ("testing standard", AREA_TESTING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_process():
    assert classify_pattern_area("unrelated") == AREA_PROCESS


@pytest.mark.parametrize("area", [AREA_PROCESS, AREA_ARCH, AREA_REVIEW, AREA_EVAL, AREA_CRITERIA, AREA_TESTING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_implicit_behavior():
    code = "behavior spread across hidden implicit conventions\n"
    assert "implicit_behavior" in detect_anti_pattern(code)


def test_detect_style_only_review():
    code = "review ai-generated code for style and format\n"
    assert "style_only_review" in detect_anti_pattern(code)


def test_detect_no_regression_coverage():
    code = "test the generated code without regression coverage\n"
    assert "no_regression_coverage" in detect_anti_pattern(code)


def test_detect_no_integration_checks():
    code = "check the interface boundary with no integration tests\n"
    assert "no_integration_checks" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "explicit boundaries and typed contracts; review behavior and security; "
        "eval coverage; measurable acceptance criteria; regression coverage + integration checks\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_ai_first_engineering_code("behavior spread across hidden implicit conventions")
    assert isinstance(review, AiFirstEngineeringReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# AI-First Engineering Review" in out


def test_review_dataclass_is_frozen():
    review = review_ai_first_engineering_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_ai_first_engineering_patterns_process_shifts_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_process_shifts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_process_shifts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_architecture_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_architecture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_architecture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_code_review_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_code_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_code_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_eval_coverage_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_eval_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_eval_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_acceptance_criteria_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_acceptance_criteria_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_acceptance_criteria_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_testing_standard_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_testing_standard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_testing_standard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_implicit_behavior_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_implicit_behavior_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_implicit_behavior_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_style_only_review_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_style_only_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_style_only_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_no_eval_coverage_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_no_eval_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_no_eval_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_no_acceptance_criteria_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_no_acceptance_criteria_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_no_acceptance_criteria_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_weak_decomposition_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_weak_decomposition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_weak_decomposition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_no_regression_coverage_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_no_regression_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_no_regression_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_first_engineering_patterns_anti_no_integration_checks_decision():
    import capri_runtime.ai_first_engineering_patterns as m
    r1 = m.ai_first_engineering_patterns_anti_no_integration_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_first_engineering_patterns_anti_no_integration_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
