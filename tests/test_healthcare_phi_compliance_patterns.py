"""Tests for capri_runtime.healthcare_phi_compliance_patterns (S460)."""

import dataclasses

import pytest

from capri_runtime.healthcare_phi_compliance_patterns import (
    AREA_ACCESS, AREA_AUDIT, AREA_CLASSIFICATION, AREA_DEPLOY, AREA_LEAKS,
    AREA_SCHEMA, ANTI_PATTERNS, PATTERN_AREAS, HealthcarePhiReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_healthcare_phi_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("data classification phi vs pii", AREA_CLASSIFICATION),
    ("access control rls", AREA_ACCESS),
    ("audit trail", AREA_AUDIT),
    ("leak vector prevention", AREA_LEAKS),
    ("schema tagging", AREA_SCHEMA),
    ("deployment checklist", AREA_DEPLOY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_classification():
    assert classify_pattern_area("unrelated") == AREA_CLASSIFICATION


@pytest.mark.parametrize("area", [AREA_CLASSIFICATION, AREA_ACCESS, AREA_AUDIT, AREA_LEAKS, AREA_SCHEMA, AREA_DEPLOY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_phi_in_logs():
    code = "console.log(patient.mrn);\n"
    assert "phi_in_logs" in detect_anti_pattern(code)


def test_detect_phi_in_urls():
    code = "const id = req.query.patient_name;\n"
    assert "phi_in_urls" in detect_anti_pattern(code)


def test_detect_phi_in_storage():
    code = "localStorage.setItem('token', patient.ssn);\n"
    assert "phi_in_browser_storage" in detect_anti_pattern(code)


def test_detect_missing_rls():
    code = "CREATE TABLE patients (name text, mrn text);\nSELECT * FROM patients;\n"
    assert "missing_rls" in detect_anti_pattern(code)


def test_detect_clean():
    code = "ENABLE ROW LEVEL SECURITY;\naudit_log INSERT;\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_healthcare_phi_code("console.log(patient.mrn);")
    assert isinstance(review, HealthcarePhiReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Healthcare PHI Compliance Review" in out


def test_review_dataclass_is_frozen():
    review = review_healthcare_phi_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_healthcare_phi_compliance_patterns_data_classification_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_data_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_data_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_access_control_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_access_control_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_access_control_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_audit_trail_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_audit_trail_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_audit_trail_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_leak_vectors_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_leak_vectors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_leak_vectors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_schema_tagging_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_schema_tagging_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_schema_tagging_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_deployment_checklist_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_deployment_checklist_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_deployment_checklist_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_phi_in_logs_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_phi_in_logs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_phi_in_logs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_phi_in_urls_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_phi_in_urls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_phi_in_urls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_phi_in_browser_storage_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_phi_in_browser_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_phi_in_browser_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_service_role_in_client_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_service_role_in_client_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_service_role_in_client_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_missing_rls_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_missing_rls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_missing_rls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_missing_audit_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_missing_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_missing_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_phi_compliance_patterns_anti_unsanitized_errors_decision():
    import capri_runtime.healthcare_phi_compliance_patterns as m
    r1 = m.healthcare_phi_compliance_patterns_anti_unsanitized_errors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_phi_compliance_patterns_anti_unsanitized_errors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
