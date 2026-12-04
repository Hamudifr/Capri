"""Tests for capri_runtime.foundation_models_on_device_patterns (S596)."""

import dataclasses

import pytest

from capri_runtime.foundation_models_on_device_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_AVAILABILITY, AREA_CONTEXT,
    AREA_GUIDED, AREA_SESSION, AREA_STREAMING, AREA_TOOLS,
    FoundationModelsOnDeviceReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_foundation_models_on_device_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("check model availability in catalog", AREA_AVAILABILITY),
    ("session management with actor rollback", AREA_SESSION),
    ("guided generation with structured output", AREA_GUIDED),
    ("tool calling with schema enforcement", AREA_TOOLS),
    ("stream the token deltas incrementally", AREA_STREAMING),
    ("context budget and window limits", AREA_CONTEXT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_availability():
    assert classify_pattern_area("unrelated") == AREA_AVAILABILITY


@pytest.mark.parametrize("area", [AREA_AVAILABILITY, AREA_CONTEXT, AREA_GUIDED, AREA_SESSION, AREA_STREAMING, AREA_TOOLS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_AVAILABILITY)


@pytest.mark.parametrize("anti,code", [
    ("no_availability_check", "run without checking model availability"),
    ("context_overflow", "context window exceeded on a giant prompt"),
    ("concurrent_session", "multiple sessions sharing one context"),
    ("wrong_output_access", "access the wrong output stream"),
    ("raw_string_parse", "raw string parse of tool output"),
    ("giant_prompt", "giant prompt shipped whole"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "no_availability_check": "catalog probed before the session",
        "context_overflow": "token budget managed with truncation",
        "concurrent_session": "session state isolated per actor",
        "wrong_output_access": "output read from the session stream",
        "raw_string_parse": "tool output parsed with structured schema",
        "giant_prompt": "prompt kept compact via guided structure",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_foundation_models_on_device_code("check model availability in catalog")
    assert isinstance(review, FoundationModelsOnDeviceReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CONTEXT


def test_review_clean_code_no_anti_patterns():
    review = review_foundation_models_on_device_code("catalog probed before the session")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_foundation_models_on_device_code("raw string parse of tool output")
    text = format_review(review)
    assert "Foundation Models On Device Review" in text
    assert review.area in text
    assert "raw_string_parse" in text


def test_foundation_models_on_device_patterns_availability_check_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_availability_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_availability_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_session_management_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_session_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_session_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_guided_generation_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_guided_generation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_guided_generation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_tool_calling_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_tool_calling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_tool_calling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_snapshot_streaming_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_snapshot_streaming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_snapshot_streaming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_context_budget_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_context_budget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_context_budget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_anti_no_availability_check_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_anti_no_availability_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_anti_no_availability_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_anti_context_overflow_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_anti_context_overflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_anti_context_overflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_anti_concurrent_session_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_anti_concurrent_session_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_anti_concurrent_session_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_anti_wrong_output_access_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_anti_wrong_output_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_anti_wrong_output_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_anti_raw_string_parse_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_anti_raw_string_parse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_anti_raw_string_parse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_foundation_models_on_device_patterns_anti_giant_prompt_decision():
    import capri_runtime.foundation_models_on_device_patterns as m
    r1 = m.foundation_models_on_device_patterns_anti_giant_prompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.foundation_models_on_device_patterns_anti_giant_prompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
