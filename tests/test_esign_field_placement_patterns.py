"""Tests for capri_runtime.esign_field_placement_patterns (S590)."""

import dataclasses

import pytest

from capri_runtime.esign_field_placement_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_CALIBRATION, AREA_EVIDENCE,
    AREA_HARD_GATE, AREA_PLACEMENT, AREA_RECIPIENTS, AREA_TARGET_GATE,
    EsignFieldPlacementReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_esign_field_placement_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("validate trusted origin before mutation", AREA_TARGET_GATE),
    ("set recipient signing order", AREA_RECIPIENTS),
    ("solve coordinate scale and origin", AREA_CALIBRATION),
    ("place fields with numeric location inputs", AREA_PLACEMENT),
    ("capture screenshot evidence before send", AREA_EVIDENCE),
    ("save as draft by default with operator approval gate", AREA_HARD_GATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_target_gate():
    assert classify_pattern_area("unrelated") == AREA_TARGET_GATE


@pytest.mark.parametrize("area", [AREA_CALIBRATION, AREA_EVIDENCE, AREA_HARD_GATE, AREA_PLACEMENT, AREA_RECIPIENTS, AREA_TARGET_GATE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_TARGET_GATE)


@pytest.mark.parametrize("anti,code", [
    ("unverified_origin", "mutate composer without trusted origin gate"),
    ("degenerate_calibration", "degenerate calibration from one point"),
    ("drag_positioning", "position field by drag"),
    ("field_wrong_owner", "field placed under wrong recipient"),
    ("evidence_missing", "send decision without screenshot"),
    ("draft_skipped", "send envelope without draft default"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "unverified_origin": "trusted origin validated before mutation",
        "degenerate_calibration": "two points used for calibration",
        "drag_positioning": "numeric location panel used for positioning",
        "field_wrong_owner": "field owner verified for the recipient",
        "evidence_missing": "screenshot captured and bound to envelope",
        "draft_skipped": "save as draft by default",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_esign_field_placement_code("validate trusted origin before mutation")
    assert isinstance(review, EsignFieldPlacementReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_HARD_GATE


def test_review_clean_code_no_anti_patterns():
    review = review_esign_field_placement_code("trusted origin validated before mutation")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_esign_field_placement_code("position field by drag")
    text = format_review(review)
    assert "Esign Field Placement Review" in text
    assert review.area in text
    assert "drag_positioning" in text


def test_esign_field_placement_patterns_trusted_target_gate_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_trusted_target_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_trusted_target_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_recipient_setup_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_recipient_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_recipient_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_coordinate_calibration_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_coordinate_calibration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_coordinate_calibration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_field_placement_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_field_placement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_field_placement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_evidence_capture_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_evidence_capture_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_evidence_capture_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_send_hard_gate_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_send_hard_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_send_hard_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_anti_unverified_origin_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_anti_unverified_origin_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_anti_unverified_origin_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_anti_degenerate_calibration_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_anti_degenerate_calibration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_anti_degenerate_calibration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_anti_drag_positioning_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_anti_drag_positioning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_anti_drag_positioning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_anti_field_wrong_owner_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_anti_field_wrong_owner_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_anti_field_wrong_owner_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_anti_evidence_missing_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_anti_evidence_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_anti_evidence_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_esign_field_placement_patterns_anti_draft_skipped_decision():
    import capri_runtime.esign_field_placement_patterns as m
    r1 = m.esign_field_placement_patterns_anti_draft_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.esign_field_placement_patterns_anti_draft_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
