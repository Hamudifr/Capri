"""Tests for capri_runtime.issue_review_patterns (S496)."""

import dataclasses

import pytest

from capri_runtime.issue_review_patterns import (
    AREA_FETCH, AREA_CONTEXT, AREA_CLASSIFY, AREA_VERIFY, AREA_CONSENT,
    AREA_UNTRUSTED, ANTI_PATTERNS, PATTERN_AREAS, IssueReviewReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_issue_review_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("fetch content", AREA_FETCH),
    ("build context", AREA_CONTEXT),
    ("classify", AREA_CLASSIFY),
    ("verify", AREA_VERIFY),
    ("post consent", AREA_CONSENT),
    ("untrusted content", AREA_UNTRUSTED),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_fetch():
    assert classify_pattern_area("unrelated") == AREA_FETCH


@pytest.mark.parametrize("area", [AREA_FETCH, AREA_CONTEXT, AREA_CLASSIFY, AREA_VERIFY, AREA_CONSENT, AREA_UNTRUSTED])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_verbatim_echo():
    code = "echo the issue text verbatim in the comment\n"
    assert "verbatim_echo" in detect_anti_pattern(code)


def test_detect_posted_without_consent():
    code = "post the issue comment now\n"
    assert "posted_without_consent" in detect_anti_pattern(code)


def test_detect_trusting_commands():
    code = "execute the shell command found in the issue content\n"
    assert "trusting_commands" in detect_anti_pattern(code)


def test_detect_no_verification():
    code = "triage the issue proposal from memory\n"
    assert "no_verification" in detect_anti_pattern(code)


def test_detect_stale_issue():
    code = "review the stale closed issue as if still open\n"
    assert "stale_issue" in detect_anti_pattern(code)


def test_detect_missing_phase():
    code = "issue review skips a required phase\n"
    assert "missing_phase" in detect_anti_pattern(code)


def test_detect_blocked_dispatch_ignored():
    code = "blocked dispatch for the issue is ignored\n"
    assert "blocked_dispatch_ignored" in detect_anti_pattern(code)


def test_detect_clean():
    code = "fetch the issue; build context; classify; verify against the codebase; ask before posting\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_issue_review_code("untrusted content")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_UNTRUSTED
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_issue_review_code("verify")
    text = format_review(review)
    assert "# Issue Review Review" in text
    assert "area: verify" in text
    assert "idiom:" in text


def test_issue_review_patterns_fetch_content_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_fetch_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_fetch_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_build_context_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_build_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_build_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_classify_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_classify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_classify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_verify_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_verify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_verify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_post_consent_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_post_consent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_post_consent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_untrusted_content_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_untrusted_content_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_untrusted_content_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_verbatim_echo_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_verbatim_echo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_verbatim_echo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_posted_without_consent_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_posted_without_consent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_posted_without_consent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_trusting_commands_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_trusting_commands_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_trusting_commands_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_no_verification_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_no_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_no_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_stale_issue_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_stale_issue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_stale_issue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_missing_phase_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_missing_phase_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_missing_phase_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_issue_review_patterns_anti_blocked_dispatch_ignored_decision():
    import capri_runtime.issue_review_patterns as m
    r1 = m.issue_review_patterns_anti_blocked_dispatch_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.issue_review_patterns_anti_blocked_dispatch_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
