"""Tests for capri_runtime.agentic_engineering_patterns (S478)."""

import dataclasses

import pytest

from capri_runtime.agentic_engineering_patterns import (
    AREA_COMPLETION, AREA_EVAL, AREA_DECOMPOSE, AREA_ROUTING, AREA_REVIEW, AREA_TOOLS, AREA_COST,
    ANTI_PATTERNS, PATTERN_AREAS, AgenticEngineeringReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agentic_engineering_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("completion criteria", AREA_COMPLETION),
    ("eval-first loop", AREA_EVAL),
    ("task decomposition", AREA_DECOMPOSE),
    ("model routing", AREA_ROUTING),
    ("review focus", AREA_REVIEW),
    ("tool result interpretation", AREA_TOOLS),
    ("cost discipline", AREA_COST),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_completion():
    assert classify_pattern_area("unrelated") == AREA_COMPLETION


@pytest.mark.parametrize("area", [AREA_COMPLETION, AREA_EVAL, AREA_DECOMPOSE, AREA_ROUTING, AREA_REVIEW, AREA_TOOLS, AREA_COST])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_completion_criteria():
    code = "execute the agent implementation now\n"
    assert "no_completion_criteria" in detect_anti_pattern(code)


def test_detect_no_eval_first():
    code = "build the feature with the agent\n"
    assert "no_eval_first_loop" in detect_anti_pattern(code)


def test_detect_style_only_review():
    code = "review the ai-generated code for style and format\n"
    assert "style_only_review" in detect_anti_pattern(code)


def test_detect_misread_tool():
    code = "read the tool result and compare the document fields\n"
    assert "misread_tool_result" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "define completion criteria and evals; decompose into verifiable units; "
        "route haiku/sonnet/opus; review invariants and security; decode envelope then compare; track cost\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agentic_engineering_code("execute the agent implementation now")
    assert isinstance(review, AgenticEngineeringReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agentic Engineering Review" in out


def test_review_dataclass_is_frozen():
    review = review_agentic_engineering_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS
