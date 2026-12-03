"""Tests for capri_runtime.ito_training_patterns (S611)."""

import dataclasses

import pytest

from capri_runtime.ito_training_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    ItoTrainingReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_ito_training_code,
    select_idiom,
    AREA_BOUNDARY,
    AREA_ENTITLEMENT,
    AREA_MANIFEST,
    AREA_CONFIRMATION,
    AREA_LIFECYCLE,
    AREA_STAGES
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("boundary check for train", AREA_BOUNDARY),
        ("entitlement gate for the booking", AREA_ENTITLEMENT),
        ("manifest preparation with budget", AREA_MANIFEST),
        ("confirmation gates for the run", AREA_CONFIRMATION),
        ("lifecycle recovery after failure", AREA_LIFECYCLE),
        ("stage reporting for the eval", AREA_STAGES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_BOUNDARY


@pytest.mark.parametrize("area", [AREA_BOUNDARY, AREA_ENTITLEMENT, AREA_MANIFEST, AREA_CONFIRMATION, AREA_LIFECYCLE, AREA_STAGES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_BOUNDARY)


@pytest.mark.parametrize("anti,code", [
    ("local_trainer_substitute", "substitute a local trainer as a local train runner"),
        ("entitlement_from_memory", "entitlement from memory using the quote as entitlement"),
        ("secret_in_manifest", "the token in manifest with a dataset credential in logs"),
        ("confirmation_skipped", "run created without confirmation and no idempotency key"),
        ("retry_without_status", "retry without status and retry immediately"),
        ("failed_gate_overridden", "override the failed gate and failed eval gate skipped"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "local_trainer_substitute": "reject train and never use a local substitute",
                "entitlement_from_memory": "require server-verified fresh eligibility",
                "secret_in_manifest": "keep no secret in the manifest and exclude secrets",
                "confirmation_skipped": "require the confirmation and set the idempotency key",
                "retry_without_status": "query status by idempotency key before retry",
                "failed_gate_overridden": "honor the gate and let a failed gate stop the run",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_ito_training_code("boundary check for train")
    assert isinstance(review, ItoTrainingReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_BOUNDARY


def test_format_review_contains_area_and_anti_patterns():
    review = review_ito_training_code("substitute a local trainer as a local train runner")
    out = format_review(review)
    assert "Itô Training Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out
