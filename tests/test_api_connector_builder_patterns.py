"""Tests for capri_runtime.api_connector_builder_patterns (S556)."""

import dataclasses

import pytest

from capri_runtime.api_connector_builder_patterns import (
    AREA_PATTERN, AREA_STYLE, AREA_PARITY, AREA_AUTH, AREA_MAP, AREA_QUALITY,
    ANTI_PATTERNS, PATTERN_AREAS, ApiConnectorBuilderReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_api_connector_builder_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("pattern analysis host repo", AREA_PATTERN),
    ("house style naming", AREA_STYLE),
    ("capability parity sdk", AREA_PARITY),
    ("authentication auth", AREA_AUTH),
    ("parameter mapping schema", AREA_MAP),
    ("quality gates tests", AREA_QUALITY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_pattern():
    assert classify_pattern_area("unrelated") == AREA_PATTERN


@pytest.mark.parametrize("area", [AREA_PATTERN, AREA_STYLE, AREA_PARITY, AREA_AUTH, AREA_MAP, AREA_QUALITY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PATTERN)


@pytest.mark.parametrize("anti,code", [
    ("no_pattern_study", "no pattern study"),
    ("no_house_style", "skip house-style derivation from reference connectors"),
    ("parity_gaps", "accept undocumented capability-parity gaps"),
    ("no_guardrails", "no guardrail"),
    ("error_mapping_skipped", "skip error mapping"),
    ("no_tests", "no tests"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_pattern_study": "study the host repo's existing connector pattern",
        "no_house_style": "derive the house style from reference connectors",
        "parity_gaps": "match and document parity with the official sdk",
        "no_guardrails": "add tool guardrails",
        "error_mapping_skipped": "implement error mapping",
        "no_tests": "pass the test and quality gates",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_api_connector_builder_code("pattern analysis host repo")
    assert isinstance(review, ApiConnectorBuilderReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_QUALITY


def test_review_clean_code_no_anti_patterns():
    review = review_api_connector_builder_code("study the host repo's existing connector pattern")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_api_connector_builder_code("skip error mapping")
    text = format_review(review)
    assert "API Connector Builder Review" in text
    assert review.area in text
    assert "error_mapping_skipped" in text


def test_api_connector_builder_patterns_pattern_analysis_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_pattern_analysis_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_pattern_analysis_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_house_style_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_house_style_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_house_style_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_capability_parity_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_capability_parity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_capability_parity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_authentication_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_authentication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_authentication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_parameter_mapping_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_parameter_mapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_parameter_mapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_quality_gates_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_quality_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_quality_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_anti_no_pattern_study_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_anti_no_pattern_study_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_anti_no_pattern_study_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_anti_no_house_style_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_anti_no_house_style_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_anti_no_house_style_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_anti_parity_gaps_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_anti_parity_gaps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_anti_parity_gaps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_anti_no_guardrails_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_anti_no_guardrails_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_anti_no_guardrails_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_anti_error_mapping_skipped_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_anti_error_mapping_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_anti_error_mapping_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_api_connector_builder_patterns_anti_no_tests_decision():
    import capri_runtime.api_connector_builder_patterns as m
    r1 = m.api_connector_builder_patterns_anti_no_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.api_connector_builder_patterns_anti_no_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
