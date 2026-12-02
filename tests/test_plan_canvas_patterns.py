"""Tests for capri_runtime.plan_canvas_patterns (S492)."""

import dataclasses

import pytest

from capri_runtime.plan_canvas_patterns import (
    AREA_OPEN, AREA_AWAIT, AREA_END, AREA_RENDER, AREA_FEEDBACK, AREA_BOUND,
    ANTI_PATTERNS, PATTERN_AREAS, PlanCanvasReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_plan_canvas_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("open canvas", AREA_OPEN),
    ("await feedback", AREA_AWAIT),
    ("end loop", AREA_END),
    ("render", AREA_RENDER),
    ("feedback contract", AREA_FEEDBACK),
    ("loopback bound", AREA_BOUND),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_open():
    assert classify_pattern_area("unrelated") == AREA_OPEN


@pytest.mark.parametrize("area", [AREA_OPEN, AREA_AWAIT, AREA_END, AREA_RENDER, AREA_FEEDBACK, AREA_BOUND])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_renderer_only():
    code = "render the plan on the canvas display\n"
    assert "renderer_only" in detect_anti_pattern(code)


def test_detect_blocked_client():
    code = "plan canvas awaits feedback with no render client\n"
    assert "blocked_client" in detect_anti_pattern(code)


def test_detect_remote_host():
    code = "serve the plan canvas on 0.0.0.0 remote host\n"
    assert "remote_host" in detect_anti_pattern(code)


def test_detect_merged_feedback():
    code = "merge the annotation and verdict into one payload\n"
    assert "merged_feedback" in detect_anti_pattern(code)


def test_detect_missing_loop():
    code = "open the plan canvas once\n"
    assert "missing_loop" in detect_anti_pattern(code)


def test_detect_stale_plan():
    code = "the plan is stale and unchanged\n"
    assert "stale_plan" in detect_anti_pattern(code)


def test_detect_unsandboxed_diagrams():
    code = "render the mermaid diagram raw and unsafe\n"
    assert "unsandboxed_diagrams" in detect_anti_pattern(code)


def test_detect_no_resolution_loop():
    code = "plan canvas feedback loop stalls\n"
    assert "no_resolution_loop" in detect_anti_pattern(code)


def test_detect_clean():
    code = "open the canvas loop, await annotated feedback, resolve issues, end\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_plan_canvas_code("loopback bound")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_BOUND
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_plan_canvas_code("open canvas")
    text = format_review(review)
    assert "# Plan Canvas Review" in text
    assert f"area: {AREA_OPEN}" in text
    assert "idiom:" in text
