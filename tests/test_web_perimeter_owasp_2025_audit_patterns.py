"""Tests for capri_runtime.web_perimeter_owasp_2025_audit_patterns (S551)."""

import dataclasses

import pytest

from capri_runtime.web_perimeter_owasp_2025_audit_patterns import (
    AREA_CONFIG, AREA_ENUM, AREA_ANON, AREA_RESPONSE, AREA_OUTPUT, AREA_PROBES,
    ANTI_PATTERNS, PATTERN_AREAS, WebPerimeterOwasp2025AuditReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_web_perimeter_owasp_2025_audit_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("configuration verification cors", AREA_CONFIG),
    ("endpoint enumeration robots sitemap", AREA_ENUM),
    ("anonymous access unauthenticated", AREA_ANON),
    ("response analysis status redirect", AREA_RESPONSE),
    ("audit output findings", AREA_OUTPUT),
    ("probe safety bounded", AREA_PROBES),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_config():
    assert classify_pattern_area("unrelated") == AREA_CONFIG


@pytest.mark.parametrize("area", [AREA_CONFIG, AREA_ENUM, AREA_ANON, AREA_RESPONSE, AREA_OUTPUT, AREA_PROBES])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_CONFIG)


@pytest.mark.parametrize("anti,code", [
    ("no_auth_claim_no_verify", "no-auth claim without verification"),
    ("config_check_no_method", "cors check without request"),
    ("cache_probe_no_boundary", "run cache probes without a bounded limit"),
    ("unbounded_crawl", "crawl without limit"),
    ("destructive_probes", "use destructive probes outside an authorized scope"),
    ("exploit_no_authz", "run exploit outside scope"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_auth_claim_no_verify": "verify the unauthenticated request before reporting",
        "config_check_no_method": "send the request with the correct http method",
        "cache_probe_no_boundary": "run the cache probe with a bounded limit",
        "unbounded_crawl": "crawl the target within a bounded depth and time limit",
        "destructive_probes": "avoid destructive actions within the authorized scope",
        "exploit_no_authz": "run exploits only with explicit authorization",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_web_perimeter_owasp_2025_audit_code("configuration verification cors")
    assert isinstance(review, WebPerimeterOwasp2025AuditReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PROBES


def test_review_clean_code_no_anti_patterns():
    review = review_web_perimeter_owasp_2025_audit_code("verify the unauthenticated request before reporting")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_web_perimeter_owasp_2025_audit_code("crawl without limit")
    text = format_review(review)
    assert "Web Perimeter OWASP 2025 Audit Review" in text
    assert review.area in text
    assert "unbounded_crawl" in text


def test_web_perimeter_owasp_2025_audit_patterns_configuration_verification_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_configuration_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_configuration_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_endpoint_enumeration_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_endpoint_enumeration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_endpoint_enumeration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anonymous_access_findings_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anonymous_access_findings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anonymous_access_findings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_response_analysis_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_response_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_response_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_audit_output_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_audit_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_audit_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_probe_safety_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_probe_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_probe_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anti_no_auth_claim_no_verify_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anti_no_auth_claim_no_verify_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anti_no_auth_claim_no_verify_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anti_config_check_no_method_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anti_config_check_no_method_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anti_config_check_no_method_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anti_cache_probe_no_boundary_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anti_cache_probe_no_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anti_cache_probe_no_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anti_unbounded_crawl_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anti_unbounded_crawl_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anti_unbounded_crawl_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anti_destructive_probes_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anti_destructive_probes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anti_destructive_probes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_web_perimeter_owasp_2025_audit_patterns_anti_exploit_no_authz_decision():
    import capri_runtime.web_perimeter_owasp_2025_audit_patterns as m
    r1 = m.web_perimeter_owasp_2025_audit_patterns_anti_exploit_no_authz_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.web_perimeter_owasp_2025_audit_patterns_anti_exploit_no_authz_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
