"""Tests for capri_runtime.security_bounty_hunter_patterns (S552)."""

import dataclasses

import pytest

from capri_runtime.security_bounty_hunter_patterns import (
    AREA_PROGRAM, AREA_SURFACE, AREA_CLASS, AREA_TRIAGE, AREA_REPORT, AREA_DISCLOSURE,
    ANTI_PATTERNS, PATTERN_AREAS, SecurityBountyHunterReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_security_bounty_hunter_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("program scope in-scope", AREA_PROGRAM),
    ("surface discovery unauthenticated", AREA_SURFACE),
    ("attack classes ssrf idor", AREA_CLASS),
    ("triage exploitability", AREA_TRIAGE),
    ("report writing severity", AREA_REPORT),
    ("responsible disclosure public", AREA_DISCLOSURE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_program():
    assert classify_pattern_area("unrelated") == AREA_PROGRAM


@pytest.mark.parametrize("area", [AREA_PROGRAM, AREA_SURFACE, AREA_CLASS, AREA_TRIAGE, AREA_REPORT, AREA_DISCLOSURE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PROGRAM)


@pytest.mark.parametrize("anti,code", [
    ("skip_list_ignored", "ignore the program skip list"),
    ("no_program_scope", "test without program scope"),
    ("semgrep_skipped", "skip semgrep triage where it applies"),
    ("direct_exfiltration_report", "include real exfiltrated data in the report"),
    ("no_severity", "no severity rating"),
    ("no_reproduction", "repro omitted from the report"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "skip_list_ignored": "check the skip list before testing",
        "no_program_scope": "confirm the program scope before testing",
        "semgrep_skipped": "run the semgrep triage scan",
        "direct_exfiltration_report": "redact the evidence in the report",
        "no_severity": "include a severity rating in the report",
        "no_reproduction": "include reproduction steps in the report",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_security_bounty_hunter_code("program scope in-scope")
    assert isinstance(review, SecurityBountyHunterReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_DISCLOSURE


def test_review_clean_code_no_anti_patterns():
    review = review_security_bounty_hunter_code("confirm the program scope before testing")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_security_bounty_hunter_code("ignore the program skip list")
    text = format_review(review)
    assert "Security Bounty Hunter Review" in text
    assert review.area in text
    assert "skip_list_ignored" in text


def test_security_bounty_hunter_patterns_program_scope_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_program_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_program_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_surface_discovery_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_surface_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_surface_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_attack_classes_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_attack_classes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_attack_classes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_triage_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_triage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_triage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_report_writing_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_report_writing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_report_writing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_responsible_disclosure_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_responsible_disclosure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_responsible_disclosure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_anti_skip_list_ignored_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_anti_skip_list_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_anti_skip_list_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_anti_no_program_scope_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_anti_no_program_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_anti_no_program_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_anti_semgrep_skipped_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_anti_semgrep_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_anti_semgrep_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_anti_direct_exfiltration_report_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_anti_direct_exfiltration_report_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_anti_direct_exfiltration_report_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_anti_no_severity_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_anti_no_severity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_anti_no_severity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_security_bounty_hunter_patterns_anti_no_reproduction_decision():
    import capri_runtime.security_bounty_hunter_patterns as m
    r1 = m.security_bounty_hunter_patterns_anti_no_reproduction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.security_bounty_hunter_patterns_anti_no_reproduction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
