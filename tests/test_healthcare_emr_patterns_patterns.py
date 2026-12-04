"""Tests for healthcare_emr_patterns_patterns."""

import pytest

from capri_runtime import healthcare_emr_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_SAFETY, m.AREA_ENCOUNTERS, m.AREA_PRESCRIPTIONS,
        m.AREA_CDSS, m.AREA_UI, m.AREA_AUDIT,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SAFETY", "AREA_ENCOUNTERS", "AREA_PRESCRIPTIONS",
        "AREA_CDSS", "AREA_UI", "AREA_AUDIT",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Clinical safety designs for safety-first with error prevention and clinical guardrails.') == m.AREA_SAFETY
    assert m.classify_pattern_area('Encounter workflows use structured single-page encounter workflows for integrity.') == m.AREA_ENCOUNTERS
    assert m.classify_pattern_area('Prescription generation generates prescriptions with dose validation and safety.') == m.AREA_PRESCRIPTIONS
    assert m.classify_pattern_area('CDSS integration embeds decision support and shows alerts in context.') == m.AREA_CDSS
    assert m.classify_pattern_area('Data entry UI builds accessible keyboard-first clinical data entry.') == m.AREA_UI
    assert m.classify_pattern_area('Audit trail logs every clinical data access and edit in the audit trail.') == m.AREA_AUDIT


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_SAFETY) == m.IDIOMS[m.AREA_SAFETY]
    assert m.select_idiom(m.AREA_ENCOUNTERS) == m.IDIOMS[m.AREA_ENCOUNTERS]
    assert m.select_idiom(m.AREA_PRESCRIPTIONS) == m.IDIOMS[m.AREA_PRESCRIPTIONS]
    assert m.select_idiom(m.AREA_CDSS) == m.IDIOMS[m.AREA_CDSS]
    assert m.select_idiom(m.AREA_UI) == m.IDIOMS[m.AREA_UI]
    assert m.select_idiom(m.AREA_AUDIT) == m.IDIOMS[m.AREA_AUDIT]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('clinical data stored in browser localstorage', ['localstorage_clinical'])),
        (('drug interaction checking failures silently ignored', ['silent_failures'])),
        (('critical clinical alerts shown as dismissable toasts', ['dismissable_critical'])),
        (('tab-based encounter uis fragmenting the clinical workflow', ['tab_fragmentation'])),
        (('edits allowed on signed or locked encounters', ['edit_signed'])),
        (('clinical data displayed without an audit trail', ['no_audit'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Clinical data stays server-side with audit trails, encounters use single-page workflows, critical alerts block until acknowledged, and signed records are locked.') == []


def test_review_is_frozen_dataclass():
    review = m.review_healthcare_emr_patterns_code('Clinical data stays server-side with audit trails, encounters use single-page workflows, critical alerts block until acknowledged, and signed records are locked.')
    assert review.area == m.classify_pattern_area('Clinical data stays server-side with audit trails, encounters use single-page workflows, critical alerts block until acknowledged, and signed records are locked.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_healthcare_emr_patterns_code('Clinical data stays server-side with audit trails, encounters use single-page workflows, critical alerts block until acknowledged, and signed records are locked.')
    out = m.format_review(review)
    assert "# Healthcare EMR Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['clinical data stored in browser localstorage', 'drug interaction checking failures silently ignored', 'critical clinical alerts shown as dismissable toasts', 'tab-based encounter uis fragmenting the clinical workflow', 'edits allowed on signed or locked encounters', 'clinical data displayed without an audit trail'])
    review = m.review_healthcare_emr_patterns_code(code)
    assert set(review.anti_patterns) == {'no_audit', 'edit_signed', 'localstorage_clinical', 'silent_failures', 'tab_fragmentation', 'dismissable_critical'}


def test_healthcare_emr_patterns_patterns_clinical_safety_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_clinical_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_clinical_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_encounter_workflows_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_encounter_workflows_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_encounter_workflows_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_prescription_generation_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_prescription_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_prescription_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_cdss_integration_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_cdss_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_cdss_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_data_entry_ui_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_data_entry_ui_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_data_entry_ui_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_audit_trail_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_audit_trail_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_audit_trail_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_anti_localstorage_clinical_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_anti_localstorage_clinical_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_anti_localstorage_clinical_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_anti_silent_failures_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_anti_silent_failures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_anti_silent_failures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_anti_dismissable_critical_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_anti_dismissable_critical_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_anti_dismissable_critical_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_anti_tab_fragmentation_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_anti_tab_fragmentation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_anti_tab_fragmentation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_anti_edit_signed_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_anti_edit_signed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_anti_edit_signed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_emr_patterns_patterns_anti_no_audit_decision():
    import capri_runtime.healthcare_emr_patterns_patterns as m
    r1 = m.healthcare_emr_patterns_patterns_anti_no_audit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_emr_patterns_patterns_anti_no_audit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
