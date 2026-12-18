"""Tests for capri_runtime.healthcare_cdss_patterns (S458)."""

import dataclasses

import pytest

from capri_runtime.healthcare_cdss_patterns import (
    AREA_ALERTS, AREA_DOSE, AREA_EMR, AREA_INTERACTIONS, AREA_SAFETY,
    AREA_SCORING, ANTI_PATTERNS, PATTERN_AREAS, HealthcareCdssReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_healthcare_cdss_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("drug interaction checking", AREA_INTERACTIONS),
    ("dose validation", AREA_DOSE),
    ("clinical scoring NEWS2 qSOFA", AREA_SCORING),
    ("alert severity classification", AREA_ALERTS),
    ("emr integration", AREA_EMR),
    ("patient safety gates", AREA_SAFETY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_safety():
    assert classify_pattern_area("unrelated") == AREA_SAFETY


@pytest.mark.parametrize("area", [AREA_INTERACTIONS, AREA_DOSE, AREA_SCORING, AREA_ALERTS, AREA_EMR, AREA_SAFETY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_side_effects():
    code = "function check(d) { fetch('/api'); db.save(d); return []; }\n"
    assert "side_effects_in_cdss" in detect_anti_pattern(code)


def test_detect_silent_failures():
    code = "try { checkInteractions(d); } catch (e) { }\n"
    assert "silent_failures" in detect_anti_pattern(code)


def test_detect_missing_allergy():
    code = "function checkInteractions(newDrug, meds) { return meds.map(m => find(m)); }\n"
    assert "missing_allergy_check" in detect_anti_pattern(code)


def test_detect_missing_dose_factors():
    code = "function validateDose(drug, dose) { return { valid: dose > 0 }; }\n"
    assert "missing_dose_factors" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "function checkInteractions(newDrug, meds, allergies) {\n"
        "  for (const a of allergies) { if (cross(newDrug, a)) return alert('critical'); }\n"
        "  return [];\n}\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_healthcare_cdss_code("fetch('/api');")
    assert isinstance(review, HealthcareCdssReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Healthcare CDSS Review" in out


def test_review_dataclass_is_frozen():
    review = review_healthcare_cdss_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_healthcare_cdss_patterns_drug_interactions_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_drug_interactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_drug_interactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_dose_validation_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_dose_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_dose_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_clinical_scoring_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_clinical_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_clinical_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_alert_severity_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_alert_severity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_alert_severity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_emr_integration_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_emr_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_emr_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_safety_gates_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_safety_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_safety_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_anti_side_effects_in_cdss_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_anti_side_effects_in_cdss_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_anti_side_effects_in_cdss_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_anti_silent_failures_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_anti_silent_failures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_anti_silent_failures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_anti_missing_allergy_check_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_anti_missing_allergy_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_anti_missing_allergy_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_anti_unidirectional_interactions_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_anti_unidirectional_interactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_anti_unidirectional_interactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_anti_blocking_on_noncritical_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_anti_blocking_on_noncritical_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_anti_blocking_on_noncritical_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_anti_missing_dose_factors_decision():
    import capri_runtime.healthcare_cdss_patterns as m
    r1 = m.healthcare_cdss_patterns_anti_missing_dose_factors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_anti_missing_dose_factors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
