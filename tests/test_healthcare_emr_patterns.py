"""Tests for capri_runtime.healthcare_emr_patterns (S459)."""

import dataclasses

import pytest

from capri_runtime.healthcare_emr_patterns import (
    AREA_ENCOUNTER, AREA_LOCKED, AREA_MED_SAFETY, AREA_SAFETY, AREA_TEMPLATES,
    AREA_UI, ANTI_PATTERNS, PATTERN_AREAS, HealthcareEmrReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_healthcare_emr_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("patient safety first", AREA_SAFETY),
    ("encounter flow", AREA_ENCOUNTER),
    ("smart clinical template", AREA_TEMPLATES),
    ("medication safety", AREA_MED_SAFETY),
    ("locked encounter", AREA_LOCKED),
    ("clinical ui", AREA_UI),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_safety():
    assert classify_pattern_area("unrelated") == AREA_SAFETY


@pytest.mark.parametrize("area", [AREA_SAFETY, AREA_ENCOUNTER, AREA_TEMPLATES, AREA_MED_SAFETY, AREA_LOCKED, AREA_UI])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_silent_interactions():
    code = "prescribe(drug); // silently pass without alert\n"
    assert "silent_drug_interactions" in detect_anti_pattern(code)


def test_detect_missing_audit():
    code = "function saveEncounter(e) { db.update('encounters', e); }\n"
    assert "missing_audit_trail" in detect_anti_pattern(code)


def test_detect_dismissable_red_flags():
    code = "if (redFlag) { showToast(redFlag); }\n"
    assert "dismissable_red_flags" in detect_anti_pattern(code)


def test_detect_tab_switching():
    code = "encounter flow split across tabs\nswitchTab('vitals');\n"
    assert "tab_switching_encounter" in detect_anti_pattern(code)


def test_detect_clean():
    code = "function saveEncounter(e) { audit.log('save', e); }\n"
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_healthcare_emr_code("prescribe(drug);")
    assert isinstance(review, HealthcareEmrReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Healthcare EMR Review" in out


def test_review_dataclass_is_frozen():
    review = review_healthcare_emr_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_healthcare_emr_patterns_patient_safety_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_patient_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patient_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_encounter_flow_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_encounter_flow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_encounter_flow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_smart_templates_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_smart_templates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_smart_templates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_medication_safety_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_medication_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_medication_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_locked_encounters_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_locked_encounters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_locked_encounters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_clinical_ui_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_clinical_ui_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_clinical_ui_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_anti_silent_drug_interactions_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_anti_silent_drug_interactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_anti_silent_drug_interactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_anti_missing_audit_trail_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_anti_missing_audit_trail_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_anti_missing_audit_trail_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_anti_dismissable_red_flags_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_anti_dismissable_red_flags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_anti_dismissable_red_flags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_anti_tab_switching_encounter_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_anti_tab_switching_encounter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_anti_tab_switching_encounter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_anti_unlocked_encounters_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_anti_unlocked_encounters_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_anti_unlocked_encounters_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_anti_low_contrast_ui_decision():
    import capri_runtime.healthcare_emr_patterns as m
    r1 = m.healthcare_emr_patterns_anti_low_contrast_ui_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_anti_low_contrast_ui_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
