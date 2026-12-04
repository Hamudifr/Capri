"""Tests for capri_runtime.counterparty_channel_discipline_patterns (S577)."""

import dataclasses

import pytest

from capri_runtime.counterparty_channel_discipline_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AUTONOMY, AREA_AUDIENCE, AREA_FAILURE,
    AREA_LEAKAGE, AREA_MENTION, AREA_OUTPUT,
    CounterpartyChannelDisciplineReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_counterparty_channel_discipline_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("audience classification external", AREA_AUDIENCE),
    ("mention gating participation", AREA_MENTION),
    ("output boundary send delivery", AREA_OUTPUT),
    ("autonomy policy routine", AREA_AUTONOMY),
    ("leakage check confidential", AREA_LEAKAGE),
    ("safe failure error limit", AREA_FAILURE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_audience():
    assert classify_pattern_area("unrelated") == AREA_AUDIENCE


@pytest.mark.parametrize("area", [AREA_AUTONOMY, AREA_AUDIENCE, AREA_FAILURE, AREA_LEAKAGE, AREA_MENTION, AREA_OUTPUT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_AUDIENCE)


@pytest.mark.parametrize("anti,code", [
    ("trusted_display_name", "trust display name for identity"),
    ("unsolicited_reply", "send reply without mention"),
    ("internal_context_leaked", "internal context leaked to send"),
    ("raw_error_interpolated", "raw error interpolated to external"),
    ("attachments_authorize", "attachment authorizes response"),
    ("autonomy_without_consent", "autonomy without consent for send"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "trusted_display_name": "adapter facts for identity trust",
        "unsolicited_reply": "reply gated by mention",
        "internal_context_leaked": "internal summarized with no leak",
        "raw_error_interpolated": "safe failure in ordinary terms",
        "attachments_authorize": "attachments never authorize response",
        "autonomy_without_consent": "consent before send established",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_counterparty_channel_discipline_code("audience classification external")
    assert isinstance(review, CounterpartyChannelDisciplineReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_FAILURE


def test_review_clean_code_no_anti_patterns():
    review = review_counterparty_channel_discipline_code("reply gated by mention")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_counterparty_channel_discipline_code("raw error interpolated to external")
    text = format_review(review)
    assert "Counterparty Channel Discipline Review" in text
    assert review.area in text
    assert "raw_error_interpolated" in text


def test_counterparty_channel_discipline_patterns_audience_classification_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_audience_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_audience_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_mention_gating_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_mention_gating_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_mention_gating_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_output_boundary_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_output_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_output_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_autonomy_policy_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_autonomy_policy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_autonomy_policy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_leakage_check_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_leakage_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_leakage_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_safe_failure_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_safe_failure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_safe_failure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_anti_trusted_display_name_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_anti_trusted_display_name_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_anti_trusted_display_name_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_anti_unsolicited_reply_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_anti_unsolicited_reply_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_anti_unsolicited_reply_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_anti_internal_context_leaked_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_anti_internal_context_leaked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_anti_internal_context_leaked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_anti_raw_error_interpolated_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_anti_raw_error_interpolated_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_anti_raw_error_interpolated_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_anti_attachments_authorize_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_anti_attachments_authorize_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_anti_attachments_authorize_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_counterparty_channel_discipline_patterns_anti_autonomy_without_consent_decision():
    import capri_runtime.counterparty_channel_discipline_patterns as m
    r1 = m.counterparty_channel_discipline_patterns_anti_autonomy_without_consent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.counterparty_channel_discipline_patterns_anti_autonomy_without_consent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
