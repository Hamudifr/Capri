"""Tests for capri_runtime.eval_harness_patterns (S495)."""

import dataclasses

import pytest

from capri_runtime.eval_harness_patterns import (
    AREA_EDD, AREA_CAPABILITY, AREA_REGRESSION, AREA_GRADING, AREA_STATS,
    AREA_ISOLATION, ANTI_PATTERNS, PATTERN_AREAS, EvalHarnessReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_eval_harness_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("edd framework", AREA_EDD),
    ("capability eval", AREA_CAPABILITY),
    ("regression eval", AREA_REGRESSION),
    ("grading", AREA_GRADING),
    ("statistics", AREA_STATS),
    ("isolation gate", AREA_ISOLATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_edd():
    assert classify_pattern_area("unrelated") == AREA_EDD


@pytest.mark.parametrize("area", [AREA_EDD, AREA_CAPABILITY, AREA_REGRESSION, AREA_GRADING, AREA_STATS, AREA_ISOLATION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_uncalibrated_grading():
    code = "the eval grader scores on a gut feeling\n"
    assert "uncalibrated_grading" in detect_anti_pattern(code)


def test_detect_missing_eval():
    code = "ship the capability change without any check\n"
    assert "missing_eval" in detect_anti_pattern(code)


def test_detect_unsandboxed_execution():
    code = "execute candidate code in the main process\n"
    assert "unsandboxed_execution" in detect_anti_pattern(code)


def test_detect_no_discriminating_power():
    code = "the eval check has weak discriminating power\n"
    assert "no_discriminating_power" in detect_anti_pattern(code)


def test_detect_stale_evals():
    code = "the regression eval set is stale and outdated\n"
    assert "stale_evals" in detect_anti_pattern(code)


def test_detect_candidate_exec():
    code = "enable candidate execution for the harness\n"
    assert "candidate_exec" in detect_anti_pattern(code)


def test_detect_mixed_graders():
    code = "mix code and model graders inconsistently\n"
    assert "mixed_graders" in detect_anti_pattern(code)


def test_detect_weak_baseline():
    code = "the comparison baseline is weak\n"
    assert "weak_baseline" in detect_anti_pattern(code)


def test_detect_clean():
    code = "write EDD; run regression evals; isolated execution; pass@k with enough trials\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_eval_harness_code("edd framework")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_EDD
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_eval_harness_code("isolation gate")
    text = format_review(review)
    assert "# Eval Harness Review" in text
    assert f"area: {AREA_ISOLATION}" in text
    assert "idiom:" in text


def test_eval_harness_patterns_edd_framework_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_edd_framework_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_edd_framework_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_capability_eval_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_capability_eval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_capability_eval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_regression_eval_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_regression_eval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_regression_eval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_grading_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_grading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_grading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_statistics_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_statistics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_statistics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_isolation_gate_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_isolation_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_isolation_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_uncalibrated_grading_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_uncalibrated_grading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_uncalibrated_grading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_missing_eval_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_missing_eval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_missing_eval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_unsandboxed_execution_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_unsandboxed_execution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_unsandboxed_execution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_no_discriminating_power_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_no_discriminating_power_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_no_discriminating_power_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_stale_evals_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_stale_evals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_stale_evals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_candidate_exec_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_candidate_exec_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_candidate_exec_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_mixed_graders_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_mixed_graders_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_mixed_graders_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_harness_patterns_anti_weak_baseline_decision():
    import capri_runtime.eval_harness_patterns as m
    r1 = m.eval_harness_patterns_anti_weak_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_harness_patterns_anti_weak_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
