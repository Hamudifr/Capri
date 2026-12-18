"""Tests for capri_runtime.continuous_learning_patterns (S503)."""

import dataclasses

import pytest

from capri_runtime.continuous_learning_patterns import (
    AREA_EVAL, AREA_DETECTION, AREA_EXTRACTION, AREA_HOOK, AREA_CONFIG, AREA_DELIVERY,
    ANTI_PATTERNS, PATTERN_AREAS, ContinuousLearningReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_continuous_learning_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("session evaluation threshold", AREA_EVAL),
    ("pattern detection error resolution", AREA_DETECTION),
    ("skill extraction to learned path", AREA_EXTRACTION),
    ("hook setup stop hook", AREA_HOOK),
    ("threshold config min session length", AREA_CONFIG),
    ("delivery gate nudge opt-in", AREA_DELIVERY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_evaluation():
    assert classify_pattern_area("unrelated") == AREA_EVAL


@pytest.mark.parametrize("area", [AREA_EVAL, AREA_DETECTION, AREA_EXTRACTION, AREA_HOOK, AREA_CONFIG, AREA_DELIVERY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_EVAL)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("a normal stop hook with thresholds and consent") == []


def test_detect_deprecated_v1():
    assert "deprecated_v1" in detect_anti_pattern("continuous-learning v1 stop hook session evaluator legacy")


def test_detect_missing_threshold():
    assert "missing_threshold" in detect_anti_pattern("extract with no threshold and missing threshold gate")


def test_detect_auto_approve():
    assert "auto_approve" in detect_anti_pattern("extract and save with auto-approve without consent")


def test_detect_unbounded_extraction():
    assert "unbounded_extraction" in detect_anti_pattern("extract every session with no filtering")


def test_detect_hook_loop():
    assert "hook_loop" in detect_anti_pattern("stop hook that re-fires in a loop")


def test_detect_stale_learned():
    assert "stale_learned" in detect_anti_pattern("learned skills are stale and old")


def test_review_is_frozen_dataclass():
    review = review_continuous_learning_code("session evaluation")
    assert isinstance(review, ContinuousLearningReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_EVAL
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_continuous_learning_code("extract every session with auto-approve")
    assert "auto_approve" in review.anti_patterns


def test_format_review_renders():
    review = review_continuous_learning_code("session evaluation")
    text = format_review(review)
    assert "Continuous Learning" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_continuous_learning_code("extract every session with no threshold")
    text = format_review(review)
    assert "missing_threshold" in text


def test_continuous_learning_patterns_session_evaluation_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_session_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_session_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_pattern_detection_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_pattern_detection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_pattern_detection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_skill_extraction_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_skill_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_skill_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_hook_setup_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_hook_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_hook_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_threshold_config_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_threshold_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_threshold_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_delivery_gate_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_delivery_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_delivery_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_anti_deprecated_v1_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_anti_deprecated_v1_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_anti_deprecated_v1_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_anti_missing_threshold_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_anti_missing_threshold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_anti_missing_threshold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_anti_auto_approve_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_anti_auto_approve_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_anti_auto_approve_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_anti_unbounded_extraction_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_anti_unbounded_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_anti_unbounded_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_anti_hook_loop_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_anti_hook_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_anti_hook_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_patterns_anti_stale_learned_decision():
    import capri_runtime.continuous_learning_patterns as m
    r1 = m.continuous_learning_patterns_anti_stale_learned_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_patterns_anti_stale_learned_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
