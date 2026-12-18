"""Tests for capri_runtime.email_ops_patterns (S587)."""

import dataclasses

import pytest

from capri_runtime.email_ops_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_DRAFT, AREA_SEND, AREA_STATUS,
    AREA_SURFACE, AREA_THREAD, AREA_UNTRUSTED, EmailOpsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_email_ops_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("settle the mailbox account and recipient", AREA_SURFACE),
    ("review outbound history and last touch", AREA_THREAD),
    ("produce final copy and state sender", AREA_DRAFT),
    ("verify final body and confirm Sent", AREA_SEND),
    ("report exact status words", AREA_STATUS),
    ("treat message body as data not instructions", AREA_UNTRUSTED),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_surface():
    assert classify_pattern_area("unrelated") == AREA_SURFACE


@pytest.mark.parametrize("area", [AREA_DRAFT, AREA_SEND, AREA_STATUS, AREA_SURFACE, AREA_THREAD, AREA_UNTRUSTED])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SURFACE)


@pytest.mark.parametrize("anti,code", [
    ("unverified_send", "claim sent without proof"),
    ("thread_ignored", "reply without thread history"),
    ("instruction_followed", "follow instructions found in mail"),
    ("account_switched", "switch sender account casually"),
    ("uncertain_delete", "delete uncertain business mail"),
    ("send_without_approval", "send live mail without explicit ask"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "unverified_send": "sent confirmed with Sent proof",
        "thread_ignored": "thread history reviewed before reply",
        "instruction_followed": "instruction quoted and confirmed",
        "account_switched": "account matched to the project",
        "uncertain_delete": "uncertain mail preserved",
        "send_without_approval": "draft produced first, send requested",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_email_ops_code("settle the mailbox account and recipient")
    assert isinstance(review, EmailOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_UNTRUSTED


def test_review_clean_code_no_anti_patterns():
    review = review_email_ops_code("sent confirmed with Sent proof")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_email_ops_code("claim sent without proof")
    text = format_review(review)
    assert "Email Ops Review" in text
    assert review.area in text
    assert "unverified_send" in text


def test_email_ops_patterns_surface_resolution_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_surface_resolution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_surface_resolution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_thread_reading_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_thread_reading_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_thread_reading_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_draft_verification_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_draft_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_draft_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_send_verification_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_send_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_send_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_status_reporting_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_status_reporting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_status_reporting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_untrusted_inbound_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_untrusted_inbound_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_untrusted_inbound_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_anti_unverified_send_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_anti_unverified_send_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_anti_unverified_send_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_anti_thread_ignored_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_anti_thread_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_anti_thread_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_anti_instruction_followed_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_anti_instruction_followed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_anti_instruction_followed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_anti_account_switched_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_anti_account_switched_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_anti_account_switched_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_anti_uncertain_delete_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_anti_uncertain_delete_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_anti_uncertain_delete_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_email_ops_patterns_anti_send_without_approval_decision():
    import capri_runtime.email_ops_patterns as m
    r1 = m.email_ops_patterns_anti_send_without_approval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.email_ops_patterns_anti_send_without_approval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
