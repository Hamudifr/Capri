"""Tests for capri_runtime.carrier_relationship_management_patterns (S571)."""

import dataclasses

import pytest

from capri_runtime.carrier_relationship_management_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_CONTRACT, AREA_ESCALATE, AREA_EXIT,
    AREA_PERF, AREA_QUALIFY, AREA_SELECT,
    CarrierRelationshipManagementReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_carrier_relationship_management_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("carrier qualification fmcsa", AREA_QUALIFY),
    ("carrier selection sourcing lane", AREA_SELECT),
    ("contract spot decision spread", AREA_CONTRACT),
    ("performance review otd scorecard", AREA_PERF),
    ("carrier exit threshold remove", AREA_EXIT),
    ("escalation trigger protocol", AREA_ESCALATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_qualify():
    assert classify_pattern_area("unrelated") == AREA_QUALIFY


@pytest.mark.parametrize("area", [AREA_CONTRACT, AREA_ESCALATE, AREA_EXIT, AREA_PERF, AREA_QUALIFY, AREA_SELECT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_QUALIFY)


@pytest.mark.parametrize("anti,code", [
    ("unverified_insurance", "carrier insurance unverified"),
    ("unrated_accepted", "unrated carrier accepted"),
    ("no_service_history", "lane no service history"),
    ("trial_skipped", "award without trial"),
    ("exit_criteria_ignored", "exit criteria ignored"),
    ("double_brokering_accepted", "double brokering load accepted"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "unverified_insurance": "fmcsa insurance verified",
        "unrated_accepted": "unrated carrier csa checked",
        "no_service_history": "12 month service history requested",
        "trial_skipped": "30 day trial period awarded",
        "exit_criteria_ignored": "exit criteria applied to carrier",
        "double_brokering_accepted": "double broker load suspended",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_carrier_relationship_management_code("carrier qualification fmcsa")
    assert isinstance(review, CarrierRelationshipManagementReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_ESCALATE


def test_review_clean_code_no_anti_patterns():
    review = review_carrier_relationship_management_code("fmcsa insurance verified")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_carrier_relationship_management_code("award without trial")
    text = format_review(review)
    assert "Carrier Relationship Management Review" in text
    assert review.area in text
    assert "trial_skipped" in text


def test_carrier_relationship_management_patterns_carrier_qualification_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_carrier_qualification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_carrier_qualification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_carrier_selection_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_carrier_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_carrier_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_contract_spot_decision_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_contract_spot_decision_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_contract_spot_decision_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_performance_review_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_performance_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_performance_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_carrier_exit_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_carrier_exit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_carrier_exit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_escalation_protocols_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_escalation_protocols_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_escalation_protocols_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_anti_unverified_insurance_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_anti_unverified_insurance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_anti_unverified_insurance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_anti_unrated_accepted_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_anti_unrated_accepted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_anti_unrated_accepted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_anti_no_service_history_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_anti_no_service_history_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_anti_no_service_history_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_anti_trial_skipped_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_anti_trial_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_anti_trial_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_anti_exit_criteria_ignored_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_anti_exit_criteria_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_anti_exit_criteria_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_carrier_relationship_management_patterns_anti_double_brokering_accepted_decision():
    import capri_runtime.carrier_relationship_management_patterns as m
    r1 = m.carrier_relationship_management_patterns_anti_double_brokering_accepted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.carrier_relationship_management_patterns_anti_double_brokering_accepted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
