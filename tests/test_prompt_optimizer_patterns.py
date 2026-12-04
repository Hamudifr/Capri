"""Tests for capri_runtime.prompt_optimizer_patterns (S554)."""

import dataclasses

import pytest

from capri_runtime.prompt_optimizer_patterns import (
    AREA_ANALYZE, AREA_CONSTRAINTS, AREA_TECHNIQUES, AREA_DRAFT, AREA_VALIDATE, AREA_REPORT,
    ANTI_PATTERNS, PATTERN_AREAS, PromptOptimizerReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_prompt_optimizer_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("analyze structure tone", AREA_ANALYZE),
    ("constraints check language", AREA_CONSTRAINTS),
    ("techniques structural", AREA_TECHNIQUES),
    ("draft and score", AREA_DRAFT),
    ("validate regression", AREA_VALIDATE),
    ("report output advisory", AREA_REPORT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_analyze():
    assert classify_pattern_area("unrelated") == AREA_ANALYZE


@pytest.mark.parametrize("area", [AREA_ANALYZE, AREA_CONSTRAINTS, AREA_TECHNIQUES, AREA_DRAFT, AREA_VALIDATE, AREA_REPORT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_ANALYZE)


@pytest.mark.parametrize("anti,code", [
    ("skip_analyze", "optimize without the analyze phase"),
    ("auto_apply_destructive", "apply destructive changes automatically"),
    ("constraint_dropped", "drop a constraint during optimization"),
    ("no_scoring", "draft without score"),
    ("no_regression_check", "skip the regression validation"),
    ("one_shot_only", "one shot only"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "skip_analyze": "analyze the structure and tone before optimizing",
        "auto_apply_destructive": "output an advisory report, never an automatic edit",
        "constraint_dropped": "preserve the language constraint during optimization",
        "no_scoring": "score the optimized draft",
        "no_regression_check": "validate against dropped instructions",
        "one_shot_only": "iterate on the optimized prompt",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_prompt_optimizer_code("analyze structure tone")
    assert isinstance(review, PromptOptimizerReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_REPORT


def test_review_clean_code_no_anti_patterns():
    review = review_prompt_optimizer_code("analyze the structure and tone before optimizing")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_prompt_optimizer_code("skip the regression validation")
    text = format_review(review)
    assert "Prompt Optimizer Review" in text
    assert review.area in text
    assert "no_regression_check" in text


def test_prompt_optimizer_patterns_analyze_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_analyze_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_analyze_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_constraints_check_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_constraints_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_constraints_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_techniques_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_techniques_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_techniques_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_draft_and_score_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_draft_and_score_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_draft_and_score_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_validate_regression_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_validate_regression_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_validate_regression_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_report_output_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_report_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_report_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_anti_skip_analyze_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_anti_skip_analyze_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_anti_skip_analyze_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_anti_auto_apply_destructive_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_anti_auto_apply_destructive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_anti_auto_apply_destructive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_anti_constraint_dropped_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_anti_constraint_dropped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_anti_constraint_dropped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_anti_no_scoring_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_anti_no_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_anti_no_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_anti_no_regression_check_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_anti_no_regression_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_anti_no_regression_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_optimizer_patterns_anti_one_shot_only_decision():
    import capri_runtime.prompt_optimizer_patterns as m
    r1 = m.prompt_optimizer_patterns_anti_one_shot_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_optimizer_patterns_anti_one_shot_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
