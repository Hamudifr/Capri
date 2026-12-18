"""Tests for healthcare_cdss_patterns_patterns."""

import pytest

from capri_runtime import healthcare_cdss_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INTERACTIONS, m.AREA_DOSE, m.AREA_SCORING,
        m.AREA_ALERT, m.AREA_EMR, m.AREA_FAILURE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INTERACTIONS", "AREA_DOSE", "AREA_SCORING",
        "AREA_ALERT", "AREA_EMR", "AREA_FAILURE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Drug interactions use documented interaction pairs and evidence-based checks in a data structure.') == m.AREA_INTERACTIONS
    assert m.classify_pattern_area('Dose validation applies weight-based dosing and blocks on missing weight.') == m.AREA_DOSE
    assert m.classify_pattern_area('Clinical scoring applies standardized scoring systems like NEWS2 and qSOFA.') == m.AREA_SCORING
    assert m.classify_pattern_area('Alert severity classifies alerts by severity and blocks critical alerts.') == m.AREA_ALERT
    assert m.classify_pattern_area('EMR integration embeds CDSS alerts in the clinical workflow context.') == m.AREA_EMR
    assert m.classify_pattern_area('Failure surfacing surfaces every CDSS failure loudly with no silent catches.') == m.AREA_FAILURE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INTERACTIONS) == m.IDIOMS[m.AREA_INTERACTIONS]
    assert m.select_idiom(m.AREA_DOSE) == m.IDIOMS[m.AREA_DOSE]
    assert m.select_idiom(m.AREA_SCORING) == m.IDIOMS[m.AREA_SCORING]
    assert m.select_idiom(m.AREA_ALERT) == m.IDIOMS[m.AREA_ALERT]
    assert m.select_idiom(m.AREA_EMR) == m.IDIOMS[m.AREA_EMR]
    assert m.select_idiom(m.AREA_FAILURE) == m.IDIOMS[m.AREA_FAILURE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('cdss checks made optional without a documented reason', ['optional_checks'])),
        (('interaction checks implemented as toast notifications', ['toast_alerts'])),
        (('any types used for drug or clinical data structures', ['any_types'])),
        (('interaction pairs hardcoded instead of in a data structure', ['hardcoded_pairs'])),
        (('errors silently caught in the cdss engine', ['silent_catch'])),
        (('weight-based validation skipped when weight is unavailable', ['skip_weight_validation'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('CDSS checks are enforced with documented reasons, interactions use a data structure, doses are validated with weight, and failures surface loudly.') == []


def test_review_is_frozen_dataclass():
    review = m.review_healthcare_cdss_patterns_code('CDSS checks are enforced with documented reasons, interactions use a data structure, doses are validated with weight, and failures surface loudly.')
    assert review.area == m.classify_pattern_area('CDSS checks are enforced with documented reasons, interactions use a data structure, doses are validated with weight, and failures surface loudly.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_healthcare_cdss_patterns_code('CDSS checks are enforced with documented reasons, interactions use a data structure, doses are validated with weight, and failures surface loudly.')
    out = m.format_review(review)
    assert "# Healthcare CDSS Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['cdss checks made optional without a documented reason', 'interaction checks implemented as toast notifications', 'any types used for drug or clinical data structures', 'interaction pairs hardcoded instead of in a data structure', 'errors silently caught in the cdss engine', 'weight-based validation skipped when weight is unavailable'])
    review = m.review_healthcare_cdss_patterns_code(code)
    assert set(review.anti_patterns) == {'optional_checks', 'any_types', 'silent_catch', 'skip_weight_validation', 'toast_alerts', 'hardcoded_pairs'}


def test_healthcare_cdss_patterns_patterns_drug_interactions_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_drug_interactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_drug_interactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_dose_validation_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_dose_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_dose_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_clinical_scoring_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_clinical_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_clinical_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_alert_severity_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_alert_severity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_alert_severity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_emr_integration_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_emr_integration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_emr_integration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_failure_surfacing_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_failure_surfacing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_failure_surfacing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_anti_optional_checks_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_anti_optional_checks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_anti_optional_checks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_anti_toast_alerts_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_anti_toast_alerts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_anti_toast_alerts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_anti_any_types_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_anti_any_types_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_anti_any_types_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_anti_hardcoded_pairs_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_anti_hardcoded_pairs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_anti_hardcoded_pairs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_anti_silent_catch_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_anti_silent_catch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_anti_silent_catch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_healthcare_cdss_patterns_patterns_anti_skip_weight_validation_decision():
    import capri_runtime.healthcare_cdss_patterns_patterns as m
    r1 = m.healthcare_cdss_patterns_patterns_anti_skip_weight_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.healthcare_cdss_patterns_patterns_anti_skip_weight_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
