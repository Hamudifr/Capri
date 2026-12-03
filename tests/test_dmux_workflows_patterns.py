"""Tests for capri_runtime.dmux_workflows_patterns (S586)."""

import dataclasses

import pytest

from capri_runtime.dmux_workflows_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_BOUNDARIES, AREA_HARNESS,
    AREA_MERGE, AREA_PANE_PLAN, AREA_RESOURCES, AREA_WORKTREE,
    DmuxWorkflowsReview, classify_pattern_area, detect_anti_pattern,
    format_review, review_dmux_workflows_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("plan independent tasks per pane", AREA_PANE_PLAN),
    ("use git worktrees for isolation", AREA_WORKTREE),
    ("combine the finished work into main", AREA_MERGE),
    ("distinct ownership boundaries for each concern", AREA_BOUNDARIES),
    ("manage resource tokens for the run", AREA_RESOURCES),
    ("mix codex and claude harnesses", AREA_HARNESS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_pane_plan():
    assert classify_pattern_area("unrelated") == AREA_PANE_PLAN


@pytest.mark.parametrize("area", [AREA_BOUNDARIES, AREA_HARNESS, AREA_MERGE, AREA_PANE_PLAN, AREA_RESOURCES, AREA_WORKTREE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PANE_PLAN)


@pytest.mark.parametrize("anti,code", [
    ("dependent_parallel", "parallelize dependent tasks together"),
    ("no_worktree", "overlapping files without worktree"),
    ("blind_merge", "blind merge of pane output"),
    ("too_many_panes", "more than six panes running"),
    ("unclear_boundaries", "overlapping file ownership across panes"),
    ("stale_pane", "act on stale pane output"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "dependent_parallel": "independent tasks only in parallel",
        "no_worktree": "worktree used for conflict prone work",
        "blind_merge": "output reviewed before merge",
        "too_many_panes": "panes reduced under five",
        "unclear_boundaries": "file ownership clear for each pane",
        "stale_pane": "fresh output used from the pane",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_dmux_workflows_code("plan independent tasks per pane")
    assert isinstance(review, DmuxWorkflowsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_HARNESS


def test_review_clean_code_no_anti_patterns():
    review = review_dmux_workflows_code("independent tasks only in parallel")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_dmux_workflows_code("blind merge of pane output")
    text = format_review(review)
    assert "dmux Workflows Review" in text
    assert review.area in text
    assert "blind_merge" in text
