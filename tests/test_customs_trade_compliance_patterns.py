"""Tests for capri_runtime.customs_trade_compliance_patterns (S580)."""

import dataclasses

import pytest

from capri_runtime.customs_trade_compliance_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_CLASSIFICATION, AREA_DOCUMENTATION,
    AREA_DUTY_OPTIMIZATION, AREA_INCOTERMS, AREA_PENALTIES, AREA_SCREENING,
    CustomsTradeComplianceReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_customs_trade_compliance_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("classify goods under HS tariff codes", AREA_CLASSIFICATION),
    ("prepare customs documentation invoice", AREA_DOCUMENTATION),
    ("choose incoterm DAP for shipment", AREA_INCOTERMS),
    ("evaluate FTA qualification duty savings", AREA_DUTY_OPTIMIZATION),
    ("screen parties against denied lists", AREA_SCREENING),
    ("respond to penalty notice prior disclosure", AREA_PENALTIES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_classification():
    assert classify_pattern_area("unrelated") == AREA_CLASSIFICATION


@pytest.mark.parametrize("area", [AREA_CLASSIFICATION, AREA_DOCUMENTATION, AREA_INCOTERMS, AREA_DUTY_OPTIMIZATION, AREA_SCREENING, AREA_PENALTIES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_CLASSIFICATION)


@pytest.mark.parametrize("anti,code", [
    ("guessing_classification", "classify the widget from product name only"),
    ("skipping_documentation", "skip the invoice documentation for entry"),
    ("wrong_incoterm", "use fob for containerised ocean freight"),
    ("unclaimed_fta", "fta savings missed on eligible shipment"),
    ("unscreened_party", "ship goods without screening parties"),
    ("no_prior_disclosure", "penalty response without prior disclosure"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "guessing_classification": "classify goods with gri analysis and rationale documented",
        "skipping_documentation": "invoice elements included and documentation validated",
        "wrong_incoterm": "fca preferred for container carriage",
        "unclaimed_fta": "fta claim filed with preferential evidence",
        "unscreened_party": "all transaction parties screened before shipment",
        "no_prior_disclosure": "prior disclosure filed before the investigation",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_customs_trade_compliance_code("classify goods under HS tariff codes")
    assert isinstance(review, CustomsTradeComplianceReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PENALTIES


def test_review_clean_code_no_anti_patterns():
    review = review_customs_trade_compliance_code("classify goods with gri analysis and rationale documented")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_customs_trade_compliance_code("penalty response without prior disclosure")
    text = format_review(review)
    assert "Customs Trade Compliance Review" in text
    assert review.area in text
    assert "no_prior_disclosure" in text


def test_customs_trade_compliance_patterns_tariff_classification_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_tariff_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_tariff_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_entry_documentation_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_entry_documentation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_entry_documentation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_incoterms_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_incoterms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_incoterms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_duty_optimization_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_duty_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_duty_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_party_screening_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_party_screening_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_party_screening_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_penalty_mitigation_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_penalty_mitigation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_penalty_mitigation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_anti_guessing_classification_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_anti_guessing_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_anti_guessing_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_anti_skipping_documentation_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_anti_skipping_documentation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_anti_skipping_documentation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_anti_wrong_incoterm_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_anti_wrong_incoterm_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_anti_wrong_incoterm_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_anti_unclaimed_fta_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_anti_unclaimed_fta_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_anti_unclaimed_fta_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_anti_unscreened_party_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_anti_unscreened_party_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_anti_unscreened_party_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customs_trade_compliance_patterns_anti_no_prior_disclosure_decision():
    import capri_runtime.customs_trade_compliance_patterns as m
    r1 = m.customs_trade_compliance_patterns_anti_no_prior_disclosure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customs_trade_compliance_patterns_anti_no_prior_disclosure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
