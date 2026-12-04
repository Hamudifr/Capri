"""Tests for capri_runtime.docs_governance_patterns (S486)."""

import dataclasses

import pytest

from capri_runtime.docs_governance_patterns import (
    AREA_ROUTE, AREA_AUDIT, AREA_ROLE, AREA_INTENT, AREA_SCOPE, AREA_BOUNDARY,
    ANTI_PATTERNS, PATTERN_AREAS, DocsGovernanceReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_docs_governance_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("intent routing", AREA_ROUTE),
    ("read-only audit", AREA_AUDIT),
    ("artifact role contract", AREA_ROLE),
    ("routing table intent", AREA_INTENT),
    ("audit scope", AREA_SCOPE),
    ("governance boundary", AREA_BOUNDARY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_route():
    assert classify_pattern_area("unrelated") == AREA_ROUTE


@pytest.mark.parametrize("area", [AREA_ROUTE, AREA_AUDIT, AREA_ROLE, AREA_INTENT, AREA_SCOPE, AREA_BOUNDARY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_speculative_routing():
    code = "we combine several docs governance workflows speculatively\n"
    assert "speculative_routing" in detect_anti_pattern(code)


def test_detect_doc_authoritative():
    code = "documentation is authoritative over code and tests\n"
    assert "doc_authoritative" in detect_anti_pattern(code)


def test_detect_mutating_audit():
    code = "audit governance docs then commit the rewritten files\n"
    assert "mutating_audit" in detect_anti_pattern(code)


def test_detect_missing_role_contract():
    code = "governance roles assigned with no contract\n"
    assert "missing_role_contract" in detect_anti_pattern(code)


def test_detect_scope_misuse():
    code = "audit scope silently skips the requested module flag\n"
    assert "scope_misuse" in detect_anti_pattern(code)


def test_detect_duplicate_docs():
    code = "create a second documentation file for the same fact\n"
    assert "duplicate_docs" in detect_anti_pattern(code)


def test_detect_clean():
    code = "route to the smallest matching capability; run a read-only audit\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_docs_governance_code("read-only audit")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_AUDIT
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_docs_governance_code("audit scope")
    text = format_review(review)
    assert "# Docs Governance Review" in text
    assert f"area: {AREA_SCOPE}" in text
    assert "idiom:" in text


def test_docs_governance_patterns_intent_routing_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_intent_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_intent_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_read_only_audit_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_read_only_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_read_only_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_role_contract_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_role_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_role_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_intent_match_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_intent_match_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_intent_match_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_audit_scope_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_audit_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_audit_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_governance_boundary_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_governance_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_governance_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_anti_speculative_routing_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_anti_speculative_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_anti_speculative_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_anti_doc_authoritative_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_anti_doc_authoritative_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_anti_doc_authoritative_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_anti_mutating_audit_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_anti_mutating_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_anti_mutating_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_anti_missing_role_contract_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_anti_missing_role_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_anti_missing_role_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_anti_scope_misuse_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_anti_scope_misuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_anti_scope_misuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_docs_governance_patterns_anti_duplicate_docs_decision():
    import capri_runtime.docs_governance_patterns as m
    r1 = m.docs_governance_patterns_anti_duplicate_docs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.docs_governance_patterns_anti_duplicate_docs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
