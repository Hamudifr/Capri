"""Tests for capri_runtime.orch_change_feature_patterns (S509)."""

import dataclasses

import pytest

from capri_runtime.orch_change_feature_patterns import (
    AREA_FIRST_MOVE, AREA_PHASES, AREA_SIZE, AREA_DISTINCT, AREA_GATES, AREA_SECURITY,
    ANTI_PATTERNS, PATTERN_AREAS, OrchChangeFeatureReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_orch_change_feature_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("first move test first", AREA_FIRST_MOVE),
    ("phase mask", AREA_PHASES),
    ("size floor small", AREA_SIZE),
    ("distinct not fix not add", AREA_DISTINCT),
    ("human gates gate 1", AREA_GATES),
    ("security review security-reviewer", AREA_SECURITY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_move():
    assert classify_pattern_area("unrelated") == AREA_FIRST_MOVE


@pytest.mark.parametrize("area", [AREA_FIRST_MOVE, AREA_PHASES, AREA_SIZE, AREA_DISTINCT, AREA_GATES, AREA_SECURITY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_FIRST_MOVE)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("update tests first, light plan, gated commit") == []


def test_detect_test_after_change():
    assert "test_after_change" in detect_anti_pattern("test after implementation instead")


def test_detect_treated_as_fix():
    assert "treated_as_fix" in detect_anti_pattern("treat as fix, behavior different not broken")


def test_detect_treated_as_add():
    assert "treated_as_add" in detect_anti_pattern("treat as add, new capability instead")


def test_detect_heavy_plan():
    assert "heavy_plan" in detect_anti_pattern("full planner pass overkill for a small tweak")


def test_detect_skipped_security():
    assert "skipped_security" in detect_anti_pattern("skip security review on a trigger")


def test_detect_unscoped_change():
    assert "unscoped_change" in detect_anti_pattern("change left unscoped unbounded")


def test_detect_broken_claim():
    assert "broken_claim" in detect_anti_pattern("claim the feature is broken, works but broken")


def test_review_is_frozen_dataclass():
    review = review_orch_change_feature_code("first move")
    assert isinstance(review, OrchChangeFeatureReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_FIRST_MOVE
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_orch_change_feature_code("test after change and treat as fix")
    assert "test_after_change" in review.anti_patterns
    assert "treated_as_fix" in review.anti_patterns


def test_format_review_renders():
    review = review_orch_change_feature_code("first move")
    text = format_review(review)
    assert "Orchestrate Change Feature" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_orch_change_feature_code("skip security review on a trigger")
    text = format_review(review)
    assert "skipped_security" in text
