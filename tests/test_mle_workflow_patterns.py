"""Tests for capri_runtime.mle_workflow_patterns (S518)."""

import dataclasses

import pytest

from capri_runtime.mle_workflow_patterns import (
    AREA_CONTRACT, AREA_TRAINING, AREA_EVAL, AREA_DEPLOY, AREA_MONITOR, AREA_ROLLBACK, AREA_SCOPE,
    ANTI_PATTERNS, PATTERN_AREAS, MleWorkflowReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_mle_workflow_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("data contract", AREA_CONTRACT),
    ("reproducible training", AREA_TRAINING),
    ("model evaluation eval", AREA_EVAL),
    ("deployment canary", AREA_DEPLOY),
    ("monitoring drift", AREA_MONITOR),
    ("rollback", AREA_ROLLBACK),
    ("scope calibration assumptions", AREA_SCOPE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_contract():
    assert classify_pattern_area("unrelated") == AREA_CONTRACT


@pytest.mark.parametrize("area", [AREA_CONTRACT, AREA_TRAINING, AREA_EVAL, AREA_DEPLOY, AREA_MONITOR, AREA_ROLLBACK, AREA_SCOPE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_CONTRACT)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("data contract, reproducible training, eval, rollback, monitoring") == []


def test_detect_notebook_only():
    assert "notebook_only" in detect_anti_pattern("model as one-off notebook only")


def test_detect_missing_contract():
    assert "missing_contract" in detect_anti_pattern("training without a data contract")


def test_detect_no_rollback():
    assert "no_rollback" in detect_anti_pattern("deployment with no rollback path")


def test_detect_no_monitoring():
    assert "no_monitoring" in detect_anti_pattern("deploy with no monitoring after")


def test_detect_leakage_unchecked():
    assert "leakage_unchecked" in detect_anti_pattern("leakage unchecked, no leakage check")


def test_detect_baseline_skipped():
    assert "baseline_skipped" in detect_anti_pattern("skip baseline model before complexity")


def test_detect_heavy_mlops():
    assert "heavy_mlops" in detect_anti_pattern("heavy mlops machinery overkill")


def test_detect_unexplicit_assumptions():
    assert "unexplicit_assumptions" in detect_anti_pattern("assumptions implicit and unstated")


def test_review_is_frozen_dataclass():
    review = review_mle_workflow_code("data contract")
    assert isinstance(review, MleWorkflowReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_CONTRACT
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_mle_workflow_code("training without a contract and no rollback")
    assert "missing_contract" in review.anti_patterns
    assert "no_rollback" in review.anti_patterns


def test_format_review_renders():
    review = review_mle_workflow_code("data contract")
    text = format_review(review)
    assert "MLE Workflow" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_mle_workflow_code("model as notebook only")
    text = format_review(review)
    assert "notebook_only" in text


def test_mle_workflow_patterns_data_contract_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_data_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_data_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_reproducible_training_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_reproducible_training_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_reproducible_training_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_model_evaluation_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_model_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_model_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_deployment_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_deployment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_deployment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_monitoring_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_monitoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_monitoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_rollback_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_rollback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_rollback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_scope_calibration_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_scope_calibration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_scope_calibration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_notebook_only_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_notebook_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_notebook_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_missing_contract_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_missing_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_missing_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_no_rollback_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_no_rollback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_no_rollback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_no_monitoring_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_no_monitoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_no_monitoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_leakage_unchecked_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_leakage_unchecked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_leakage_unchecked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_baseline_skipped_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_baseline_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_baseline_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_heavy_mlops_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_heavy_mlops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_heavy_mlops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mle_workflow_patterns_anti_unexplicit_assumptions_decision():
    import capri_runtime.mle_workflow_patterns as m
    r1 = m.mle_workflow_patterns_anti_unexplicit_assumptions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mle_workflow_patterns_anti_unexplicit_assumptions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
