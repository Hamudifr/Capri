"""Tests for quality_nonconformance_patterns."""

import pytest

from capri_runtime import quality_nonconformance_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_NCR, m.AREA_RCA, m.AREA_CAPA,
        m.AREA_SPC, m.AREA_INSPECTION, m.AREA_SUPPLIER,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_NCR", "AREA_RCA", "AREA_CAPA",
        "AREA_SPC", "AREA_INSPECTION", "AREA_SUPPLIER",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('NCR lifecycle quarantines material and documents the full nonconformance lifecycle.') == m.AREA_NCR
    assert m.classify_pattern_area('Root cause analysis applies five whys and fishbone diagram methods.') == m.AREA_RCA
    assert m.classify_pattern_area('CAPA system writes corrective actions and checks CAPA effectiveness.') == m.AREA_CAPA
    assert m.classify_pattern_area('SPC interpretation reads control charts and capability indices.') == m.AREA_SPC
    assert m.classify_pattern_area('Inspection plans apply AQL sampling and skip lot levels.') == m.AREA_INSPECTION
    assert m.classify_pattern_area('Supplier quality runs supplier audits and tracks supplier scorecards.') == m.AREA_SUPPLIER


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_NCR) == m.IDIOMS[m.AREA_NCR]
    assert m.select_idiom(m.AREA_RCA) == m.IDIOMS[m.AREA_RCA]
    assert m.select_idiom(m.AREA_CAPA) == m.IDIOMS[m.AREA_CAPA]
    assert m.select_idiom(m.AREA_SPC) == m.IDIOMS[m.AREA_SPC]
    assert m.select_idiom(m.AREA_INSPECTION) == m.IDIOMS[m.AREA_INSPECTION]
    assert m.select_idiom(m.AREA_SUPPLIER) == m.IDIOMS[m.AREA_SUPPLIER]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('root cause analysis stopping at symptoms like operator error', ['symptom_rca'])),
        (('corrective action limited to retraining the operator alone', ['retrain_only'])),
        (('capa closed at verification without validation of effectiveness', ['capa_verification_only'])),
        (('process adjusted for common cause variation causing tampering', ['common_cause_adjustment'])),
        (('certificates of conformance relied on without audit verification', ['coc_reliance'])),
        (('skip lot inspection applied without formal qualification criteria', ['skip_lot_unqualified'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Quarantine nonconforming material immediately and document the full NCR lifecycle; Match the RCA method to complexity and verify each why with data; Write specific measurable CAPAs and verify effectiveness before closure; Select the right control chart and act only on special cause signals; Apply AQL sampling levels and adjust inspection frequency by performance; Issue SCARs for significant nonconformances and maintain the approved supplier list') == []


def test_review_is_frozen_dataclass():
    review = m.review_quality_nonconformance_code('Quarantine nonconforming material immediately and document the full NCR lifecycle; Match the RCA method to complexity and verify each why with data; Write specific measurable CAPAs and verify effectiveness before closure; Select the right control chart and act only on special cause signals; Apply AQL sampling levels and adjust inspection frequency by performance; Issue SCARs for significant nonconformances and maintain the approved supplier list')
    assert review.area == m.classify_pattern_area('Quarantine nonconforming material immediately and document the full NCR lifecycle; Match the RCA method to complexity and verify each why with data; Write specific measurable CAPAs and verify effectiveness before closure; Select the right control chart and act only on special cause signals; Apply AQL sampling levels and adjust inspection frequency by performance; Issue SCARs for significant nonconformances and maintain the approved supplier list')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_quality_nonconformance_code('Quarantine nonconforming material immediately and document the full NCR lifecycle; Match the RCA method to complexity and verify each why with data; Write specific measurable CAPAs and verify effectiveness before closure; Select the right control chart and act only on special cause signals; Apply AQL sampling levels and adjust inspection frequency by performance; Issue SCARs for significant nonconformances and maintain the approved supplier list')
    out = m.format_review(review)
    assert "# Quality Nonconformance Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['root cause analysis stopping at symptoms like operator error', 'corrective action limited to retraining the operator alone', 'capa closed at verification without validation of effectiveness', 'process adjusted for common cause variation causing tampering', 'certificates of conformance relied on without audit verification', 'skip lot inspection applied without formal qualification criteria'])
    review = m.review_quality_nonconformance_code(code)
    assert set(review.anti_patterns) == {'retrain_only', 'capa_verification_only', 'coc_reliance', 'common_cause_adjustment', 'symptom_rca', 'skip_lot_unqualified'}


def test_quality_nonconformance_patterns_ncr_lifecycle_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_ncr_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_ncr_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_root_cause_analysis_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_root_cause_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_root_cause_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_capa_system_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_capa_system_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_capa_system_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_spc_interpretation_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_spc_interpretation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_spc_interpretation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_inspection_plans_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_inspection_plans_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_inspection_plans_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_supplier_quality_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_supplier_quality_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_supplier_quality_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_anti_symptom_rca_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_anti_symptom_rca_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_anti_symptom_rca_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_anti_retrain_only_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_anti_retrain_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_anti_retrain_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_anti_capa_verification_only_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_anti_capa_verification_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_anti_capa_verification_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_anti_common_cause_adjustment_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_anti_common_cause_adjustment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_anti_common_cause_adjustment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_anti_coc_reliance_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_anti_coc_reliance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_anti_coc_reliance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_quality_nonconformance_patterns_anti_skip_lot_unqualified_decision():
    import capri_runtime.quality_nonconformance_patterns as m
    r1 = m.quality_nonconformance_patterns_anti_skip_lot_unqualified_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.quality_nonconformance_patterns_anti_skip_lot_unqualified_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
