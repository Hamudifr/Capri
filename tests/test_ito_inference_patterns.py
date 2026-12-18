"""Tests for capri_runtime.ito_inference_patterns (S610)."""

import dataclasses

import pytest

from capri_runtime.ito_inference_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    ItoInferenceReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_ito_inference_code,
    select_idiom,
    AREA_BOUNDARY,
    AREA_ENTITLEMENT,
    AREA_MANIFEST,
    AREA_CONFIRMATION,
    AREA_LIFECYCLE,
    AREA_REPORTING
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("boundary check for serve", AREA_BOUNDARY),
        ("entitlement gate for the booking", AREA_ENTITLEMENT),
        ("manifest preparation for the digest", AREA_MANIFEST),
        ("confirmation gates for the workload", AREA_CONFIRMATION),
        ("lifecycle recovery after timeout", AREA_LIFECYCLE),
        ("reporting ready for the canary", AREA_REPORTING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_BOUNDARY


@pytest.mark.parametrize("area", [AREA_BOUNDARY, AREA_ENTITLEMENT, AREA_MANIFEST, AREA_CONFIRMATION, AREA_LIFECYCLE, AREA_REPORTING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_BOUNDARY)


@pytest.mark.parametrize("anti,code", [
    ("local_runner_substitute", "substitute a local runner as a local ssh helper draft"),
        ("entitlement_from_memory", "entitlement from memory using the rfq as proof"),
        ("secret_in_manifest", "the key in manifest and the bearer in logs"),
        ("confirmation_skipped", "workload created without confirmation and no idempotency key"),
        ("retry_without_status", "retry without status and retry immediately"),
        ("ready_claimed_early", "ready claimed before health and endpoint live before checks"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "local_runner_substitute": "reject serve and never use a local substitute",
                "entitlement_from_memory": "require server-verified fresh eligibility",
                "secret_in_manifest": "keep no secret in the manifest and exclude secrets",
                "confirmation_skipped": "require the confirmation and set the idempotency key",
                "retry_without_status": "query status by idempotency key before retry",
                "ready_claimed_early": "report ready after health and once the canary passed",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ito_inference_code("boundary check for serve")
    assert isinstance(review, ItoInferenceReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_BOUNDARY


def test_format_review_contains_area_and_anti_patterns():
    review = review_ito_inference_code("substitute a local runner as a local ssh helper draft")
    out = format_review(review)
    assert "Itô Inference Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_ito_inference_patterns_boundary_check_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_boundary_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_boundary_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_entitlement_gate_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_entitlement_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_entitlement_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_manifest_preparation_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_manifest_preparation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_manifest_preparation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_confirmation_gates_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_confirmation_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_confirmation_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_lifecycle_recovery_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_lifecycle_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_lifecycle_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_honest_reporting_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_honest_reporting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_honest_reporting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_anti_local_runner_substitute_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_anti_local_runner_substitute_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_anti_local_runner_substitute_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_anti_entitlement_from_memory_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_anti_entitlement_from_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_anti_entitlement_from_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_anti_secret_in_manifest_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_anti_secret_in_manifest_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_anti_secret_in_manifest_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_anti_confirmation_skipped_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_anti_confirmation_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_anti_confirmation_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_anti_retry_without_status_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_anti_retry_without_status_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_anti_retry_without_status_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ito_inference_patterns_anti_ready_claimed_early_decision():
    import capri_runtime.ito_inference_patterns as m
    r1 = m.ito_inference_patterns_anti_ready_claimed_early_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ito_inference_patterns_anti_ready_claimed_early_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
