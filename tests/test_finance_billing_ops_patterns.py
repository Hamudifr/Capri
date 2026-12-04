"""Tests for capri_runtime.finance_billing_ops_patterns (S593)."""

import dataclasses

import pytest

from capri_runtime.finance_billing_ops_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_DECISION, AREA_EVIDENCE, AREA_GAP,
    AREA_INCIDENT, AREA_SNAPSHOT, AREA_TRUTH, FinanceBillingOpsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_finance_billing_ops_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("start from freshest billing evidence", AREA_EVIDENCE),
    ("normalize the sales snapshot", AREA_SNAPSHOT),
    ("classify the customer incident", AREA_INCIDENT),
    ("inspect code-backed billing behavior", AREA_TRUTH),
    ("decide refund preserve or convert", AREA_DECISION),
    ("report the exact product gap", AREA_GAP),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_evidence():
    assert classify_pattern_area("unrelated") == AREA_EVIDENCE


@pytest.mark.parametrize("area", [AREA_DECISION, AREA_EVIDENCE, AREA_GAP, AREA_INCIDENT, AREA_SNAPSHOT, AREA_TRUTH])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_EVIDENCE)


@pytest.mark.parametrize("anti,code", [
    ("stale_snapshot", "present stale snapshot as live data"),
    ("failed_as_revenue", "count failed checkout as revenue"),
    ("marketing_truth", "infer team billing from marketing language"),
    ("no_code_truth", "claim behavior without code inspection"),
    ("refund_before_classify", "refund before classifying the issue"),
    ("conflated_impact", "customer impact conflated with product truth"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "stale_snapshot": "live data used with snapshot timestamp",
        "failed_as_revenue": "failed attempts excluded from net revenue",
        "marketing_truth": "entitlement path verified in code",
        "no_code_truth": "code inspected for the claim",
        "refund_before_classify": "issue classified before refund",
        "conflated_impact": "customer impact separated from product truth",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_finance_billing_ops_code("start from freshest billing evidence")
    assert isinstance(review, FinanceBillingOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_GAP


def test_review_clean_code_no_anti_patterns():
    review = review_finance_billing_ops_code("live data used with snapshot timestamp")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_finance_billing_ops_code("refund before classifying the issue")
    text = format_review(review)
    assert "Finance Billing Ops Review" in text
    assert review.area in text
    assert "refund_before_classify" in text


def test_finance_billing_ops_patterns_evidence_freshness_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_evidence_freshness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_evidence_freshness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_snapshot_normalization_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_snapshot_normalization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_snapshot_normalization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_incident_classification_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_incident_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_incident_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_code_backed_truth_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_code_backed_truth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_code_backed_truth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_decision_making_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_decision_making_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_decision_making_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_product_gap_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_product_gap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_product_gap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_anti_stale_snapshot_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_anti_stale_snapshot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_anti_stale_snapshot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_anti_failed_as_revenue_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_anti_failed_as_revenue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_anti_failed_as_revenue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_anti_marketing_truth_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_anti_marketing_truth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_anti_marketing_truth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_anti_no_code_truth_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_anti_no_code_truth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_anti_no_code_truth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_anti_refund_before_classify_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_anti_refund_before_classify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_anti_refund_before_classify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_finance_billing_ops_patterns_anti_conflated_impact_decision():
    import capri_runtime.finance_billing_ops_patterns as m
    r1 = m.finance_billing_ops_patterns_anti_conflated_impact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.finance_billing_ops_patterns_anti_conflated_impact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
