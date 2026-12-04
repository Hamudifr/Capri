"""Tests for capri_runtime.returns_reverse_logistics_patterns (S633)."""

import dataclasses

import pytest

from capri_runtime.returns_reverse_logistics_patterns import (
    AREA_RMA, AREA_GRADING, AREA_DISPOSITION, AREA_FRAUD, AREA_VENDOR, AREA_WARRANTY,
    ANTI_PATTERNS, PATTERN_AREAS, ReturnsReverseLogisticsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_returns_reverse_logistics_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ('rma eligibility and authorization', AREA_RMA),
    ('inspection grading condition', AREA_GRADING),
    ('disposition routing restock', AREA_DISPOSITION),
    ('fraud detection and scoring', AREA_FRAUD),
    ('vendor recovery and rtv', AREA_VENDOR),
    ('warranty claim management', AREA_WARRANTY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_area_rma():
    assert classify_pattern_area("unrelated") == AREA_RMA


@pytest.mark.parametrize("area", [AREA_RMA, AREA_GRADING, AREA_DISPOSITION, AREA_FRAUD, AREA_VENDOR, AREA_WARRANTY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_RMA)


@pytest.mark.parametrize("anti,code", [
    ('eligibility_skipped', 'rma eligibility skipped without policy check'),
    ('grade_by_speed', 'grade assigned by inspection speed'),
    ('disposition_without_economics', 'disposition routed without recovery economics'),
    ('fraud_friction_ignored', 'fraud hold leaks fraud language and friction ignored'),
    ('rtv_window_missed', 'rtv window missed for vendor claim'),
    ('warranty_return_confused', 'warranty processed as a return claim'),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        'eligibility_skipped': 'rma eligibility validated against policy',
        'grade_by_speed': 'grade inspected against standards',
        'disposition_without_economics': 'disposition decided with recovery economics considered',
        'fraud_friction_ignored': 'fraud language avoided with friction balanced',
        'rtv_window_missed': 'claim window tracked before rtv window',
        'warranty_return_confused': 'warranty separated into a distinct workflow',
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_returns_reverse_logistics_code('rma eligibility and authorization')
    assert isinstance(review, ReturnsReverseLogisticsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_RMA


def test_review_clean_code_no_anti_patterns():
    review = review_returns_reverse_logistics_code('rma eligibility validated with fraud language avoided')
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_returns_reverse_logistics_code('rma eligibility skipped without policy check')
    text = format_review(review)
    assert 'Returns & Reverse Logistics Review' in text
    assert review.area in text
    assert 'eligibility_skipped' in text


def test_returns_reverse_logistics_patterns_rma_eligibility_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_rma_eligibility_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_rma_eligibility_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_inspection_grading_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_inspection_grading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_inspection_grading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_disposition_routing_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_disposition_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_disposition_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_fraud_detection_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_fraud_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_fraud_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_vendor_recovery_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_vendor_recovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_vendor_recovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_warranty_management_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_warranty_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_warranty_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_anti_eligibility_skipped_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_anti_eligibility_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_anti_eligibility_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_anti_grade_by_speed_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_anti_grade_by_speed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_anti_grade_by_speed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_anti_disposition_without_economics_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_anti_disposition_without_economics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_anti_disposition_without_economics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_anti_fraud_friction_ignored_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_anti_fraud_friction_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_anti_fraud_friction_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_anti_rtv_window_missed_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_anti_rtv_window_missed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_anti_rtv_window_missed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_returns_reverse_logistics_patterns_anti_warranty_return_confused_decision():
    import capri_runtime.returns_reverse_logistics_patterns as m
    r1 = m.returns_reverse_logistics_patterns_anti_warranty_return_confused_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.returns_reverse_logistics_patterns_anti_warranty_return_confused_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
