"""Tests for capri_runtime.healthcare_eval_harness_patterns (S462)."""

import dataclasses

import pytest

from capri_runtime.healthcare_eval_harness_patterns import (
    AREA_CDSS, AREA_CI, AREA_DATA, AREA_INTEGRATION, AREA_PHI, AREA_WORKFLOW,
    ANTI_PATTERNS, PATTERN_AREAS, HealthcareEvalHarnessReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_healthcare_eval_harness_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("cdss accuracy gate", AREA_CDSS),
    ("phi exposure gate", AREA_PHI),
    ("data integrity gate", AREA_DATA),
    ("clinical workflow gate", AREA_WORKFLOW),
    ("integration compliance gate", AREA_INTEGRATION),
    ("ci/cd safety gate", AREA_CI),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_cdss():
    assert classify_pattern_area("unrelated") == AREA_CDSS


@pytest.mark.parametrize("area", [AREA_CDSS, AREA_PHI, AREA_DATA, AREA_WORKFLOW, AREA_INTEGRATION, AREA_CI])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_bail():
    code = "npx jest --testPathPattern='tests/cdss' --ci\n"
    assert "no_bail" in detect_anti_pattern(code)


def test_detect_no_coverage_threshold():
    code = "npx jest --coverage\n"
    assert "no_coverage_threshold" in detect_anti_pattern(code)


def test_detect_no_ci_gate():
    code = "deploy healthcare app on push\n"
    assert "no_ci_gate" in detect_anti_pattern(code)


def test_detect_clean():
    code = "npx jest --testPathPattern='tests/cdss' --bail --ci --coverageThreshold='{}'\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_healthcare_eval_harness_code("npx jest --coverage")
    assert isinstance(review, HealthcareEvalHarnessReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Healthcare Eval Harness Review" in out


def test_review_dataclass_is_frozen():
    review = review_healthcare_eval_harness_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_healthcare_eval_harness_patterns_cdss_accuracy_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_cdss_accuracy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_cdss_accuracy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_phi_exposure_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_phi_exposure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_phi_exposure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_data_integrity_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_data_integrity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_data_integrity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_clinical_workflow_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_clinical_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_clinical_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_integration_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_ci_gates_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_ci_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_ci_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_anti_missing_critical_gate_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_anti_missing_critical_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_anti_missing_critical_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_anti_no_bail_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_anti_no_bail_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_anti_no_bail_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_anti_no_coverage_threshold_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_anti_no_coverage_threshold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_anti_no_coverage_threshold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_anti_missing_test_category_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_anti_missing_test_category_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_anti_missing_test_category_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_anti_pass_rate_below_threshold_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_anti_pass_rate_below_threshold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_anti_pass_rate_below_threshold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_eval_harness_patterns_anti_no_ci_gate_decision():
    import capri_runtime.healthcare_eval_harness_patterns as m
    r1 = m.healthcare_eval_harness_patterns_anti_no_ci_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_eval_harness_patterns_anti_no_ci_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
