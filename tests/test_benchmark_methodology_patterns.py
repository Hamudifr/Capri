"""Tests for capri_runtime.benchmark_methodology_patterns (S482)."""

import dataclasses

import pytest

from capri_runtime.benchmark_methodology_patterns import (
    AREA_DIMENSIONS, AREA_RUBRIC, AREA_TENSION, AREA_DATA, AREA_BIAS, AREA_CARD,
    ANTI_PATTERNS, PATTERN_AREAS, BenchmarkMethodologyReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_benchmark_methodology_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("nine dimensions", AREA_DIMENSIONS),
    ("scoring rubric", AREA_RUBRIC),
    ("tension axes", AREA_TENSION),
    ("data collection", AREA_DATA),
    ("bias controls", AREA_BIAS),
    ("profile card", AREA_CARD),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_dimensions():
    assert classify_pattern_area("unrelated") == AREA_DIMENSIONS


@pytest.mark.parametrize("area", [AREA_DIMENSIONS, AREA_RUBRIC, AREA_TENSION, AREA_DATA, AREA_BIAS, AREA_CARD])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_composite_score():
    code = "compute a single weighted composite overall score\n"
    assert "composite_score" in detect_anti_pattern(code)


def test_detect_asserted_not_proven():
    code = "credibility scored from asserted claims with no corroboration\n"
    assert "asserted_not_proven" in detect_anti_pattern(code)


def test_detect_aesthetic_bias():
    code = "aesthetic affinity bias over-scores the craft\n"
    assert "aesthetic_bias" in detect_anti_pattern(code)


def test_detect_no_calibration():
    code = "score competitors without calibrating side by side\n"
    assert "no_calibration" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "score nine dimensions with evidence anchors; score tension poles separately; "
        "plot 2x2; collect cheapest signal first; bias controls; profile card with source\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_benchmark_methodology_code("compute a single weighted composite overall score")
    assert isinstance(review, BenchmarkMethodologyReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Benchmark Methodology Review" in out


def test_review_dataclass_is_frozen():
    review = review_benchmark_methodology_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_benchmark_methodology_patterns_nine_dimensions_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_nine_dimensions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_nine_dimensions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_scoring_rubric_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_scoring_rubric_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_scoring_rubric_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_tension_axes_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_tension_axes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_tension_axes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_data_collection_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_data_collection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_data_collection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_bias_controls_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_bias_controls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_bias_controls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_profile_card_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_profile_card_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_profile_card_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_composite_score_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_composite_score_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_composite_score_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_asserted_not_proven_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_asserted_not_proven_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_asserted_not_proven_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_aesthetic_bias_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_aesthetic_bias_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_aesthetic_bias_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_recency_bias_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_recency_bias_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_recency_bias_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_no_calibration_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_no_calibration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_no_calibration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_no_tension_plot_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_no_tension_plot_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_no_tension_plot_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_methodology_patterns_anti_missing_evidence_decision():
    import capri_runtime.benchmark_methodology_patterns as m
    r1 = m.benchmark_methodology_patterns_anti_missing_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_methodology_patterns_anti_missing_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
