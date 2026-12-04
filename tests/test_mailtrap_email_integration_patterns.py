"""Tests for capri_runtime.mailtrap_email_integration_patterns (S617)."""

import dataclasses

import pytest

from capri_runtime.mailtrap_email_integration_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    MailtrapEmailIntegrationReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_mailtrap_email_integration_code,
    select_idiom,
    AREA_SEPARATION,
    AREA_AUTH,
    AREA_VERIFICATION,
    AREA_SEND,
    AREA_ERRORS,
    AREA_DEBUG
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("environment separation for sandbox", AREA_SEPARATION),
        ("authentication with bearer token", AREA_AUTH),
        ("domain verification for dkim", AREA_VERIFICATION),
        ("send implementation of the api", AREA_SEND),
        ("error handling for the retry", AREA_ERRORS),
        ("delivery debugging for the log", AREA_DEBUG),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_SEPARATION


@pytest.mark.parametrize("area", [AREA_SEPARATION, AREA_AUTH, AREA_VERIFICATION, AREA_SEND, AREA_ERRORS, AREA_DEBUG])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SEPARATION)


@pytest.mark.parametrize("anti,code", [
    ("prod_endpoint_in_dev", "production endpoint in dev and dev pointed at production send"),
        ("token_hardcoded", "token hardcoded and the api key in source"),
        ("send_before_verification", "send before domain verification with dkim not verified"),
        ("no_retry_handling", "no retry handling so error handling missing"),
        ("shared_token", "shared token across env with one token for both"),
        ("no_failure_logging", "no failure logging for the delivery retries"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "prod_endpoint_in_dev": "route dev to the sandbox endpoint in dev",
                "token_hardcoded": "load the token from env or from secrets",
                "send_before_verification": "verify dkim and check before send",
                "no_retry_handling": "implement retry and handle the errors",
                "shared_token": "keep tokens separate with separate env tokens",
                "no_failure_logging": "log the failures and log the delivery",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_mailtrap_email_integration_code("environment separation for sandbox")
    assert isinstance(review, MailtrapEmailIntegrationReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SEPARATION


def test_format_review_contains_area_and_anti_patterns():
    review = review_mailtrap_email_integration_code("production endpoint in dev and dev pointed at production send")
    out = format_review(review)
    assert "Mailtrap Email Integration Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_mailtrap_email_integration_patterns_environment_separation_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_environment_separation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_environment_separation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_authentication_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_domain_verification_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_domain_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_domain_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_send_implementation_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_send_implementation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_send_implementation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_error_handling_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_delivery_debugging_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_delivery_debugging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_delivery_debugging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_anti_prod_endpoint_in_dev_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_anti_prod_endpoint_in_dev_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_anti_prod_endpoint_in_dev_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_anti_token_hardcoded_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_anti_token_hardcoded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_anti_token_hardcoded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_anti_send_before_verification_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_anti_send_before_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_anti_send_before_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_anti_no_retry_handling_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_anti_no_retry_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_anti_no_retry_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_anti_shared_token_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_anti_shared_token_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_anti_shared_token_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mailtrap_email_integration_patterns_anti_no_failure_logging_decision():
    import capri_runtime.mailtrap_email_integration_patterns as m
    r1 = m.mailtrap_email_integration_patterns_anti_no_failure_logging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mailtrap_email_integration_patterns_anti_no_failure_logging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
