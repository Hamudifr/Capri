"""Tests for capri_runtime.orch_pipeline_patterns (S511)."""

import dataclasses

import pytest

from capri_runtime.orch_pipeline_patterns import (
    AREA_PHASES, AREA_SIZE, AREA_GATES, AREA_AGENTS, AREA_SECURITY, AREA_HANDOFF, AREA_COMMITS,
    ANTI_PATTERNS, PATTERN_AREAS, OrchPipelineReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_orch_pipeline_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("phase flow research plan tdd", AREA_PHASES),
    ("size classifier tier", AREA_SIZE),
    ("human gates gate 1", AREA_GATES),
    ("agent map planner", AREA_AGENTS),
    ("security trigger", AREA_SECURITY),
    ("handoff artifacts task_list", AREA_HANDOFF),
    ("conventional commits", AREA_COMMITS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_phases():
    assert classify_pattern_area("unrelated") == AREA_PHASES


@pytest.mark.parametrize("area", [AREA_PHASES, AREA_SIZE, AREA_GATES, AREA_AGENTS, AREA_SECURITY, AREA_HANDOFF, AREA_COMMITS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_PHASES)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("phases delegated, sized, gated, conventional commits") == []


def test_detect_skipped_gate():
    assert "skipped_gate" in detect_anti_pattern("skip gate in the pipeline")


def test_detect_no_size_classifier():
    assert "no_size_classifier" in detect_anti_pattern("skip size classifier and ignore tier")


def test_detect_unbounded_scope():
    assert "unbounded_scope" in detect_anti_pattern("phases left unbounded and unscoped")


def test_detect_skipped_security():
    assert "skipped_security" in detect_anti_pattern("skip security review on a trigger")


def test_detect_hand_rolled_phases():
    assert "hand_rolled_phases" in detect_anti_pattern("phase work done inline hand-rolled")


def test_detect_missing_handoff():
    assert "missing_handoff" in detect_anti_pattern("no handoff, hidden pipeline state")


def test_detect_bad_commits():
    assert "bad_commits" in detect_anti_pattern("commit with non-conventional free-form message")


def test_review_is_frozen_dataclass():
    review = review_orch_pipeline_code("phase flow")
    assert isinstance(review, OrchPipelineReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_PHASES
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_orch_pipeline_code("skip gate and skip security review")
    assert "skipped_gate" in review.anti_patterns
    assert "skipped_security" in review.anti_patterns


def test_format_review_renders():
    review = review_orch_pipeline_code("phase flow")
    text = format_review(review)
    assert "Orchestrate Pipeline" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_orch_pipeline_code("commit non-conventional misc")
    text = format_review(review)
    assert "bad_commits" in text
