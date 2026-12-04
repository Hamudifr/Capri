"""Tests for capri_runtime.operator_approval_loop_patterns (S506)."""

import dataclasses

import pytest

from capri_runtime.operator_approval_loop_patterns import (
    AREA_CONTRACT, AREA_BASELINE, AREA_EPOCH, AREA_DISPATCH, AREA_CLAIM, AREA_SNAPSHOT,
    ANTI_PATTERNS, PATTERN_AREAS, OperatorApprovalLoopReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_operator_approval_loop_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("approval contract obligation", AREA_CONTRACT),
    ("baseline gate unsigned contract", AREA_BASELINE),
    ("epoch validation", AREA_EPOCH),
    ("dispatch flow claim", AREA_DISPATCH),
    ("claim lifecycle replay", AREA_CLAIM),
    ("snapshot drift submission", AREA_SNAPSHOT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_contract():
    assert classify_pattern_area("unrelated") == AREA_CONTRACT


@pytest.mark.parametrize("area", [AREA_CONTRACT, AREA_BASELINE, AREA_EPOCH, AREA_DISPATCH, AREA_CLAIM, AREA_SNAPSHOT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_CONTRACT)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("a signed contract dispatched with epoch validation") == []


def test_detect_unsigned_contract():
    assert "unsigned_contract" in detect_anti_pattern("contract dispatched without signature")


def test_detect_force_stamp():
    assert "force_stamp" in detect_anti_pattern("approval stamp with force override")


def test_detect_stale_epoch():
    assert "stale_epoch" in detect_anti_pattern("dispatch with stale epoch mismatch")


def test_detect_replayed_claim():
    assert "replayed_claim" in detect_anti_pattern("claim replayed as a duplicate")


def test_detect_drifted_snapshot():
    assert "drifted_snapshot" in detect_anti_pattern("snapshot drift, submission modified")


def test_detect_unavailable_completion():
    assert "unavailable_completion" in detect_anti_pattern("delivery with completion never completes")


def test_detect_auto_send():
    assert "auto_send" in detect_anti_pattern("auto-send without approval")


def test_review_is_frozen_dataclass():
    review = review_operator_approval_loop_code("approval contract")
    assert isinstance(review, OperatorApprovalLoopReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_CONTRACT
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_operator_approval_loop_code("contract dispatched without signature and auto-send")
    assert "unsigned_contract" in review.anti_patterns
    assert "auto_send" in review.anti_patterns


def test_format_review_renders():
    review = review_operator_approval_loop_code("approval contract")
    text = format_review(review)
    assert "Operator Approval Loop" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_operator_approval_loop_code("stale epoch mismatch on dispatch")
    text = format_review(review)
    assert "stale_epoch" in text


def test_operator_approval_loop_patterns_approval_contract_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_approval_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_approval_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_baseline_gate_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_baseline_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_baseline_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_epoch_validation_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_epoch_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_epoch_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_dispatch_flow_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_dispatch_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_dispatch_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_claim_lifecycle_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_claim_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_claim_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_snapshot_drift_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_snapshot_drift_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_snapshot_drift_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_unsigned_contract_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_unsigned_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_unsigned_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_force_stamp_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_force_stamp_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_force_stamp_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_stale_epoch_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_stale_epoch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_stale_epoch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_replayed_claim_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_replayed_claim_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_replayed_claim_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_drifted_snapshot_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_drifted_snapshot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_drifted_snapshot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_unavailable_completion_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_unavailable_completion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_unavailable_completion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_operator_approval_loop_patterns_anti_auto_send_decision():
    import capri_runtime.operator_approval_loop_patterns as m
    r1 = m.operator_approval_loop_patterns_anti_auto_send_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operator_approval_loop_patterns_anti_auto_send_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
