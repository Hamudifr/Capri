"""Tests for capri_runtime.agent_security_hardening_patterns (S476)."""

import dataclasses

import pytest

from capri_runtime.agent_security_hardening_patterns import (
    AREA_TRUST, AREA_VALIDATE, AREA_PATH, AREA_CREDS, AREA_FAIL, AREA_EVIDENCE,
    ANTI_PATTERNS, PATTERN_AREAS, AgentSecurityHardeningReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_security_hardening_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("trust boundary", AREA_TRUST),
    ("identifier validation", AREA_VALIDATE),
    ("filesystem containment", AREA_PATH),
    ("credential protection", AREA_CREDS),
    ("fail closed", AREA_FAIL),
    ("enforcement evidence", AREA_EVIDENCE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_trust():
    assert classify_pattern_area("unrelated") == AREA_TRUST


@pytest.mark.parametrize("area", [AREA_TRUST, AREA_VALIDATE, AREA_PATH, AREA_CREDS, AREA_FAIL, AREA_EVIDENCE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_untrusted_trusted():
    code = "treat model output as trusted input for the action\n"
    assert "untrusted_input_trusted" in detect_anti_pattern(code)


def test_detect_default_write():
    code = "grant write access by default to the integration\n"
    assert "default_write_access" in detect_anti_pattern(code)


def test_detect_path_traversal():
    code = "path = workspace + user_input; open(path)\n"
    assert "path_traversal" in detect_anti_pattern(code)


def test_detect_secrets_in_logs():
    code = "console.log(api_secret)\n"
    assert "secrets_in_logs" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "treat model output as untrusted; allowlist identifiers; "
        "prove workspace containment; 0o600 secrets; fail closed before delete\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_security_hardening_code("treat model output as trusted input for the action")
    assert isinstance(review, AgentSecurityHardeningReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Security Hardening Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_security_hardening_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_security_hardening_patterns_trust_boundaries_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_trust_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_trust_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_identifier_validation_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_identifier_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_identifier_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_filesystem_containment_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_filesystem_containment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_filesystem_containment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_credential_protection_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_credential_protection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_credential_protection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_fail_closed_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_fail_closed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_fail_closed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_enforcement_evidence_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_enforcement_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_enforcement_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_untrusted_input_trusted_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_untrusted_input_trusted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_untrusted_input_trusted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_default_write_access_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_default_write_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_default_write_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_no_action_boundary_validation_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_no_action_boundary_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_no_action_boundary_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_unbounded_identifier_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_unbounded_identifier_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_unbounded_identifier_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_path_traversal_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_path_traversal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_path_traversal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_secrets_in_logs_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_secrets_in_logs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_secrets_in_logs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_security_hardening_patterns_anti_no_fail_closed_decision():
    import capri_runtime.agent_security_hardening_patterns as m
    r1 = m.agent_security_hardening_patterns_anti_no_fail_closed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_security_hardening_patterns_anti_no_fail_closed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
