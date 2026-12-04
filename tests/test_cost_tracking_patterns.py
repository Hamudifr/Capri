"""Tests for capri_runtime.cost_tracking_patterns (S525)."""

import dataclasses

import pytest

from capri_runtime.cost_tracking_patterns import (
    AREA_LOG, AREA_DETECT, AREA_SUMMARY, AREA_DAY, AREA_PERIOD, AREA_UNCERTAINTY,
    ANTI_PATTERNS, PATTERN_AREAS, CostTrackingReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_cost_tracking_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("append only log costs.jsonl", AREA_LOG),
    ("session detection session identifier", AREA_DETECT),
    ("latest row per session summary", AREA_SUMMARY),
    ("per day grouping group by day", AREA_DAY),
    ("period time period week", AREA_PERIOD),
    ("uncertainty estimate heuristic", AREA_UNCERTAINTY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_log():
    assert classify_pattern_area("unrelated") == AREA_LOG


@pytest.mark.parametrize("area", [AREA_LOG, AREA_DETECT, AREA_SUMMARY, AREA_DAY, AREA_PERIOD, AREA_UNCERTAINTY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_LOG)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("costs.jsonl append only, latest row per session, per day grouping") == []


def test_detect_sum_all_rows():
    assert "sum_all_rows" in detect_anti_pattern("sum all rows per session and add all snapshots")


def test_detect_missing_reset():
    assert "missing_reset" in detect_anti_pattern("session rows with no reset and ignore the reset")


def test_detect_all_zero():
    assert "all_zero" in detect_anti_pattern("cost total forced all zero and assume zero")


def test_detect_no_day_grouping():
    assert "no_day_grouping" in detect_anti_pattern("cost summary with no day group and skip day group")


def test_detect_wrong_period():
    assert "wrong_period" in detect_anti_pattern("period reporting that misreports the period and ignores it")


def test_detect_raw_parsing():
    assert "raw_parsing" in detect_anti_pattern("jsonl cost with raw parsing and no schema handling")


def test_detect_estimate_only():
    assert "estimate_only" in detect_anti_pattern("total as estimate only, presented as actual cost")


def test_detect_no_uncertainty():
    assert "no_uncertainty" in detect_anti_pattern("estimate with no uncertainty and ignore the uncertainty")


def test_review_is_frozen_dataclass():
    review = review_cost_tracking_code("append only log")
    assert isinstance(review, CostTrackingReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_LOG
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_cost_tracking_code("sum all rows per session and assume zero")
    assert "sum_all_rows" in review.anti_patterns
    assert "all_zero" in review.anti_patterns


def test_format_review_renders():
    review = review_cost_tracking_code("append only log")
    text = format_review(review)
    assert "Cost Tracking" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_cost_tracking_code("cost summary with no day group")
    text = format_review(review)
    assert "no_day_grouping" in text


def test_cost_tracking_patterns_append_only_log_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_append_only_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_append_only_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_session_detection_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_session_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_session_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_latest_row_per_session_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_latest_row_per_session_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_latest_row_per_session_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_per_day_grouping_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_per_day_grouping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_per_day_grouping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_time_period_correct_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_time_period_correct_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_time_period_correct_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_uncertainty_notes_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_uncertainty_notes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_uncertainty_notes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_sum_all_rows_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_sum_all_rows_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_sum_all_rows_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_missing_reset_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_missing_reset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_missing_reset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_all_zero_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_all_zero_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_all_zero_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_no_day_grouping_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_no_day_grouping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_no_day_grouping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_wrong_period_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_wrong_period_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_wrong_period_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_raw_parsing_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_raw_parsing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_raw_parsing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_estimate_only_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_estimate_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_estimate_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cost_tracking_patterns_anti_no_uncertainty_decision():
    import capri_runtime.cost_tracking_patterns as m
    r1 = m.cost_tracking_patterns_anti_no_uncertainty_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cost_tracking_patterns_anti_no_uncertainty_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
