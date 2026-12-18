"""Tests for capri_runtime.competitive_report_structure_patterns (S575)."""

import dataclasses

import pytest

from capri_runtime.competitive_report_structure_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_MATRIX, AREA_METHOD, AREA_SUMMARY,
    AREA_TIERS, AREA_WHITESPACE, AREA_MAP,
    CompetitiveReportStructureReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_competitive_report_structure_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("executive summary takeaways", AREA_SUMMARY),
    ("landscape map 2x2", AREA_MAP),
    ("competitor tiers direct adjacent", AREA_TIERS),
    ("benchmarking matrix heatmap", AREA_MATRIX),
    ("white-space quadrant moat", AREA_WHITESPACE),
    ("methodology appendix auditable", AREA_METHOD),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_summary():
    assert classify_pattern_area("unrelated") == AREA_SUMMARY


@pytest.mark.parametrize("area", [AREA_MATRIX, AREA_METHOD, AREA_SUMMARY, AREA_TIERS, AREA_WHITESPACE, AREA_MAP])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SUMMARY)


@pytest.mark.parametrize("anti,code", [
    ("no_executive_summary", "report with no executive summary"),
    ("blended_total_column", "matrix blended total column"),
    ("single_map_missing", "landscape map omitted"),
    ("balance_unchecked", "recommendation with balance unchecked"),
    ("whitespace_asserted", "white-space asserted without argument"),
    ("no_methodology", "report not auditable"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_executive_summary": "executive summary included in report",
        "blended_total_column": "dimensions separate no blended total",
        "single_map_missing": "multi-axis map included",
        "balance_unchecked": "recommendation balance checked",
        "whitespace_asserted": "white-space argued from matrix",
        "no_methodology": "methodology appendix included",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_competitive_report_structure_code("executive summary takeaways")
    assert isinstance(review, CompetitiveReportStructureReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_METHOD


def test_review_clean_code_no_anti_patterns():
    review = review_competitive_report_structure_code("executive summary included in report")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_competitive_report_structure_code("matrix blended total column")
    text = format_review(review)
    assert "Competitive Report Structure Review" in text
    assert review.area in text
    assert "blended_total_column" in text


def test_competitive_report_structure_patterns_executive_summary_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_executive_summary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_executive_summary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_landscape_map_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_landscape_map_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_landscape_map_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_competitor_tiers_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_competitor_tiers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_competitor_tiers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_benchmarking_matrix_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_benchmarking_matrix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_benchmarking_matrix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_whitespace_threats_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_whitespace_threats_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_whitespace_threats_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_methodology_appendix_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_methodology_appendix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_methodology_appendix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_anti_no_executive_summary_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_anti_no_executive_summary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_anti_no_executive_summary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_anti_blended_total_column_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_anti_blended_total_column_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_anti_blended_total_column_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_anti_single_map_missing_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_anti_single_map_missing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_anti_single_map_missing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_anti_balance_unchecked_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_anti_balance_unchecked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_anti_balance_unchecked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_anti_whitespace_asserted_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_anti_whitespace_asserted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_anti_whitespace_asserted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_competitive_report_structure_patterns_anti_no_methodology_decision():
    import capri_runtime.competitive_report_structure_patterns as m
    r1 = m.competitive_report_structure_patterns_anti_no_methodology_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.competitive_report_structure_patterns_anti_no_methodology_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
