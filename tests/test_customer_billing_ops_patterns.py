"""Tests for capri_runtime.customer_billing_ops_patterns (S579)."""

import dataclasses

import pytest

from capri_runtime.customer_billing_ops_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_ACTION, AREA_CLASSIFY, AREA_GAPS,
    AREA_HANDOFF, AREA_IDENTITY, AREA_PORTAL,
    CustomerBillingOpsReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_customer_billing_ops_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("customer identity stripe", AREA_IDENTITY),
    ("issue classification case", AREA_CLASSIFY),
    ("safest action refund reversible", AREA_ACTION),
    ("portal first self-serve", AREA_PORTAL),
    ("product gap backlog", AREA_GAPS),
    ("operator handoff follow-up", AREA_HANDOFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_identity():
    assert classify_pattern_area("unrelated") == AREA_IDENTITY


@pytest.mark.parametrize("area", [AREA_ACTION, AREA_CLASSIFY, AREA_GAPS, AREA_HANDOFF, AREA_IDENTITY, AREA_PORTAL])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_IDENTITY)


@pytest.mark.parametrize("anti,code", [
    ("blind_refund", "blind refund action first"),
    ("issue_not_classified", "issue not classified"),
    ("pii_exposed", "pii card details exposed"),
    ("portal_skipped_custom", "custom code instead of portal"),
    ("product_gap_not_called_out", "product gap not called out"),
    ("followup_omitted", "follow-up omitted from handoff"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "blind_refund": "classify before refund action",
        "issue_not_classified": "issue classified before action",
        "pii_exposed": "pii redacted from response",
        "portal_skipped_custom": "portal preferred over custom",
        "product_gap_not_called_out": "product gap flagged to team",
        "followup_omitted": "follow-up sent to customer",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_customer_billing_ops_code("customer identity stripe")
    assert isinstance(review, CustomerBillingOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_HANDOFF


def test_review_clean_code_no_anti_patterns():
    review = review_customer_billing_ops_code("classify before refund action")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_customer_billing_ops_code("blind refund action first")
    text = format_review(review)
    assert "Customer Billing Ops Review" in text
    assert review.area in text
    assert "blind_refund" in text


def test_customer_billing_ops_patterns_customer_identity_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_customer_identity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_customer_identity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_issue_classification_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_issue_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_issue_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_safest_action_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_safest_action_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_safest_action_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_portal_first_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_portal_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_portal_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_product_gaps_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_product_gaps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_product_gaps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_operator_handoff_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_operator_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_operator_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_anti_blind_refund_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_anti_blind_refund_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_anti_blind_refund_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_anti_issue_not_classified_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_anti_issue_not_classified_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_anti_issue_not_classified_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_anti_pii_exposed_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_anti_pii_exposed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_anti_pii_exposed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_anti_portal_skipped_custom_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_anti_portal_skipped_custom_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_anti_portal_skipped_custom_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_anti_product_gap_not_called_out_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_anti_product_gap_not_called_out_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_anti_product_gap_not_called_out_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_customer_billing_ops_patterns_anti_followup_omitted_decision():
    import capri_runtime.customer_billing_ops_patterns as m
    r1 = m.customer_billing_ops_patterns_anti_followup_omitted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.customer_billing_ops_patterns_anti_followup_omitted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
