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
