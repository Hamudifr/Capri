"""Tests for capri_runtime.dashboard_builder_patterns (S527)."""

import dataclasses

import pytest

from capri_runtime.dashboard_builder_patterns import (
    AREA_QUESTION, AREA_DATA, AREA_PANEL, AREA_CALC, AREA_DESC, AREA_FRESH,
    ANTI_PATTERNS, PATTERN_AREAS, DashboardBuilderReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_dashboard_builder_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("operator questions derive panels", AREA_QUESTION),
    ("data sources input files refresh", AREA_DATA),
    ("panel layout panels titled", AREA_PANEL),
    ("calculations numerator denominator", AREA_CALC),
    ("self describing dimension", AREA_DESC),
    ("data freshness staleness", AREA_FRESH),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_question():
    assert classify_pattern_area("unrelated") == AREA_QUESTION


@pytest.mark.parametrize("area", [AREA_QUESTION, AREA_DATA, AREA_PANEL, AREA_CALC, AREA_DESC, AREA_FRESH])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_QUESTION)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("dashboard from operator questions, data sources, per day, self describing") == []


def test_detect_hardcoded_numbers():
    assert "hardcoded_numbers" in detect_anti_pattern("dashboard panel with a hardcoded number and literal value")


def test_detect_missing_source():
    assert "missing_source" in detect_anti_pattern("panel with no source and the source omitted")


def test_detect_magic_numbers():
    assert "magic_numbers" in detect_anti_pattern("calc with a magic number and arbitrary threshold")


def test_detect_raw_code_block():
    assert "raw_code_block" in detect_anti_pattern("dashboard panel emitted as raw code block without prose")


def test_detect_generic_title():
    assert "generic_title" in detect_anti_pattern("panel with a generic title and a title without context")


def test_detect_wrong_period():
    assert "wrong_period" in detect_anti_pattern("calc over the wrong period and ignore the period")


def test_detect_stale_data():
    assert "stale_data" in detect_anti_pattern("freshness ignored and stale accepted, no freshness")


def test_detect_no_self_description():
    assert "no_self_description" in detect_anti_pattern("panel with no self desc and no dimension")


def test_review_is_frozen_dataclass():
    review = review_dashboard_builder_code("operator questions")
    assert isinstance(review, DashboardBuilderReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_QUESTION
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_dashboard_builder_code("panel with a hardcoded number and no source")
    assert "hardcoded_numbers" in review.anti_patterns
    assert "missing_source" in review.anti_patterns


def test_format_review_renders():
    review = review_dashboard_builder_code("operator questions")
    text = format_review(review)
    assert "Dashboard Builder" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_dashboard_builder_code("dashboard with a generic title and wrong period")
    text = format_review(review)
    assert "generic_title" in text


def test_dashboard_builder_patterns_operator_questions_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_operator_questions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_operator_questions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_data_sources_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_data_sources_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_data_sources_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_panel_layout_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_panel_layout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_panel_layout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_calculations_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_calculations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_calculations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_self_describing_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_self_describing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_self_describing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_data_freshness_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_data_freshness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_data_freshness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_hardcoded_numbers_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_hardcoded_numbers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_hardcoded_numbers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_missing_source_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_missing_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_missing_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_magic_numbers_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_magic_numbers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_magic_numbers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_raw_code_block_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_raw_code_block_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_raw_code_block_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_generic_title_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_generic_title_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_generic_title_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_wrong_period_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_wrong_period_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_wrong_period_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_stale_data_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_stale_data_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_stale_data_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dashboard_builder_patterns_anti_no_self_description_decision():
    import capri_runtime.dashboard_builder_patterns as m
    r1 = m.dashboard_builder_patterns_anti_no_self_description_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dashboard_builder_patterns_anti_no_self_description_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
