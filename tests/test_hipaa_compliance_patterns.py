"""Tests for capri_runtime.hipaa_compliance_patterns (S461)."""

import dataclasses

import pytest

from capri_runtime.hipaa_compliance_patterns import (
    AREA_AUDIT, AREA_BAA, AREA_ENTITY, AREA_GUARDRAILS, AREA_IDENTIFY,
    AREA_MINIMUM, ANTI_PATTERNS, PATTERN_AREAS, HipaaComplianceReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_hipaa_compliance_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("is this data phi", AREA_IDENTIFY),
    ("business associate agreement BAA", AREA_BAA),
    ("covered entity", AREA_ENTITY),
    ("minimum necessary", AREA_MINIMUM),
    ("auditable read write export", AREA_AUDIT),
    ("hipaa guardrails", AREA_GUARDRAILS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_identify():
    assert classify_pattern_area("unrelated") == AREA_IDENTIFY


@pytest.mark.parametrize("area", [AREA_IDENTIFY, AREA_ENTITY, AREA_BAA, AREA_MINIMUM, AREA_AUDIT, AREA_GUARDRAILS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_missing_baa():
    code = "send patient data to analytics vendor\n"
    assert "missing_baa" in detect_anti_pattern(code)


def test_detect_no_minimum():
    code = "const rows = db.query('select * from patients'); return all records;\n"
    assert "no_minimum_necessary" in detect_anti_pattern(code)


def test_detect_third_party():
    code = "send transcripts into analytics stack\n"
    assert "third_party_without_baa" in detect_anti_pattern(code)


def test_detect_clean():
    code = "if (isPhi) { requireBAA(vendor); audit.log('access'); }\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_hipaa_compliance_code("send patient data to analytics vendor")
    assert isinstance(review, HipaaComplianceReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# HIPAA Compliance Review" in out


def test_review_dataclass_is_frozen():
    review = review_hipaa_compliance_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_hipaa_compliance_patterns_phi_identification_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_phi_identification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_phi_identification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_covered_entity_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_covered_entity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_covered_entity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_business_associate_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_business_associate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_business_associate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_minimum_necessary_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_minimum_necessary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_minimum_necessary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_auditability_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_auditability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_auditability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_guardrails_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_anti_phi_in_logs_analytics_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_anti_phi_in_logs_analytics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_anti_phi_in_logs_analytics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_anti_phi_in_urls_storage_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_anti_phi_in_urls_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_anti_phi_in_urls_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_anti_missing_baa_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_anti_missing_baa_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_anti_missing_baa_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_anti_no_minimum_necessary_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_anti_no_minimum_necessary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_anti_no_minimum_necessary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_anti_no_audit_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_anti_no_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_anti_no_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_hipaa_compliance_patterns_anti_third_party_without_baa_decision():
    import capri_runtime.hipaa_compliance_patterns as m
    r1 = m.hipaa_compliance_patterns_anti_third_party_without_baa_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.hipaa_compliance_patterns_anti_third_party_without_baa_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
