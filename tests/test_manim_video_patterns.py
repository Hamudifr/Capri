"""Tests for capri_runtime.manim_video_patterns (S619)."""

import dataclasses

import pytest

from capri_runtime.manim_video_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    ManimVideoReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_manim_video_code,
    select_idiom,
    AREA_THESIS,
    AREA_PLANNING,
    AREA_OUTLINE,
    AREA_RENDER,
    AREA_CONVENTIONS,
    AREA_HANDOFF
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("thesis definition of the concept", AREA_THESIS),
        ("scene planning for the explainer", AREA_PLANNING),
        ("storyboard outline before any code", AREA_OUTLINE),
        ("smoke render at low quality", AREA_RENDER),
        ("aspect ratio, quality tiers, and thumbnail export", AREA_CONVENTIONS),
        ("handoff to the video stack", AREA_HANDOFF),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_THESIS


@pytest.mark.parametrize("area", [AREA_THESIS, AREA_PLANNING, AREA_OUTLINE, AREA_RENDER, AREA_CONVENTIONS, AREA_HANDOFF])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_THESIS)


@pytest.mark.parametrize("anti,code", [
    ("diagram_overstuffed", "overstuffed diagram with too much content per scene"),
        ("motion_without_meaning", "motion without meaning and movement to keep screen busy"),
        ("quality_first", "full quality first with high quality before composition"),
        ("vertical_default", "vertical by default with the aspect default vertical"),
        ("thumbnail_skipped", "thumbnail skipped with no poster frame and thumbnail missing"),
        ("code_before_outline", "manim code first without the scene plan"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "diagram_overstuffed": "limit the scene and trim the content",
                "motion_without_meaning": "motion explains the state with purposeful motion",
                "quality_first": "run a smoke test first at low quality",
                "vertical_default": "use 16:9 as the default with a landscape default",
                "thumbnail_skipped": "export the thumbnail and capture a poster frame",
                "code_before_outline": "write the outline first before code",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_manim_video_code("thesis definition of the concept")
    assert isinstance(review, ManimVideoReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_THESIS


def test_format_review_contains_area_and_anti_patterns():
    review = review_manim_video_code("overstuffed diagram with too much content per scene")
    out = format_review(review)
    assert "Manim Video Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_manim_video_patterns_thesis_definition_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_thesis_definition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_thesis_definition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_scene_planning_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_scene_planning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_scene_planning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_outline_first_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_outline_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_outline_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_smoke_render_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_smoke_render_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_smoke_render_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_render_conventions_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_render_conventions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_render_conventions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_handoff_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_anti_diagram_overstuffed_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_anti_diagram_overstuffed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_anti_diagram_overstuffed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_anti_motion_without_meaning_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_anti_motion_without_meaning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_anti_motion_without_meaning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_anti_quality_first_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_anti_quality_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_anti_quality_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_anti_vertical_default_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_anti_vertical_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_anti_vertical_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_anti_thumbnail_skipped_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_anti_thumbnail_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_anti_thumbnail_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manim_video_patterns_anti_code_before_outline_decision():
    import capri_runtime.manim_video_patterns as m
    r1 = m.manim_video_patterns_anti_code_before_outline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manim_video_patterns_anti_code_before_outline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
