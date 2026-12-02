"""Tests for capri_runtime.agentic_os_patterns (S479)."""

import dataclasses

import pytest

from capri_runtime.agentic_os_patterns import (
    AREA_KERNEL, AREA_AGENTS, AREA_COMMANDS, AREA_MEMORY, AREA_SCHEDULE, AREA_STATE,
    ANTI_PATTERNS, PATTERN_AREAS, AgenticOsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agentic_os_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("kernel", AREA_KERNEL),
    ("specialist agent", AREA_AGENTS),
    ("slash command", AREA_COMMANDS),
    ("file-based memory", AREA_MEMORY),
    ("scheduled automation", AREA_SCHEDULE),
    ("state management", AREA_STATE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_kernel():
    assert classify_pattern_area("unrelated") == AREA_KERNEL


@pytest.mark.parametrize("area", [AREA_KERNEL, AREA_AGENTS, AREA_COMMANDS, AREA_MEMORY, AREA_SCHEDULE, AREA_STATE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_non_declarative_kernel():
    code = "kernel implemented as a script with routing logic in code\n"
    assert "non_declarative_kernel" in detect_anti_pattern(code)


def test_detect_db_memory():
    code = "store memory in postgres and a vector db\n"
    assert "db_memory" in detect_anti_pattern(code)


def test_detect_inline_long_docs():
    code = "inline the long guidance document into the prompt\n"
    assert "inline_long_docs" in detect_anti_pattern(code)


def test_detect_no_slash_commands():
    code = "define the daily-sync workflow for the agentic os\n"
    assert "no_slash_commands" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "small declarative kernel with markdown routing tables; agent registry; "
        ".claude/commands/ slash files; file-based memory in data/; external cron; git-tracked state\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agentic_os_code("kernel implemented as a script with routing logic in code")
    assert isinstance(review, AgenticOsReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agentic OS Review" in out


def test_review_dataclass_is_frozen():
    review = review_agentic_os_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS
