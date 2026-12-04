"""Tests for capri_runtime.gan_style_harness_patterns (S600)."""

import dataclasses

import pytest

from capri_runtime.gan_style_harness_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    GanStyleHarnessReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_gan_style_harness_code,
    select_idiom,
    AREA_PLANNER,
    AREA_GENERATOR,
    AREA_EVALUATOR,
    AREA_SCORING,
    AREA_ITERATION,
    AREA_MODE
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("plan the spec and blueprint", AREA_PLANNER),
        ("generator sprint for the build", AREA_GENERATOR),
        ("evaluator criteria for scoring", AREA_EVALUATOR),
        ("scoring threshold decision", AREA_SCORING),
        ("iteration loop budget", AREA_ITERATION),
        ("mode selection between modes", AREA_MODE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_PLANNER


@pytest.mark.parametrize("area", [AREA_PLANNER, AREA_GENERATOR, AREA_EVALUATOR, AREA_SCORING, AREA_ITERATION, AREA_MODE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PLANNER)


@pytest.mark.parametrize("anti,code", [
    ("lenient_evaluator", "rubric too generous so score always pass everything"),
        ("feedback_ignored", "generator ignores feedback in the loop"),
        ("infinite_loop", "run the loop without budget and no max iterations"),
        ("superficial_evaluation", "superficial evaluation with checks skipped"),
        ("evaluator_fixing", "evaluator suggests fixes to its own critique"),
        ("context_exhaustion", "context exhausted because no context budget was set"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "lenient_evaluator": "make the evaluator strict and raise the evaluation threshold",
                "feedback_ignored": "apply the feedback loop to the generator each sprint",
                "infinite_loop": "set a max iteration budget so the loop is bounded",
                "superficial_evaluation": "run a thorough evaluation with all checks done",
                "evaluator_fixing": "fix the generator instead of weakening the evaluator",
                "context_exhaustion": "set a context budget and manage history well",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_gan_style_harness_code("plan the spec and blueprint")
    assert isinstance(review, GanStyleHarnessReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_PLANNER


def test_format_review_contains_area_and_anti_patterns():
    review = review_gan_style_harness_code("run a lenient evaluator on the feedback")
    out = format_review(review)
    assert "GAN-Style Harness Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_gan_style_harness_patterns_planner_spec_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_planner_spec_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_planner_spec_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_generator_sprint_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_generator_sprint_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_generator_sprint_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_evaluator_criteria_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_evaluator_criteria_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_evaluator_criteria_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_scoring_threshold_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_scoring_threshold_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_scoring_threshold_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_iteration_loop_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_iteration_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_iteration_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_mode_selection_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_mode_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_mode_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_anti_lenient_evaluator_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_anti_lenient_evaluator_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_anti_lenient_evaluator_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_anti_feedback_ignored_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_anti_feedback_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_anti_feedback_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_anti_infinite_loop_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_anti_infinite_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_anti_infinite_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_anti_superficial_evaluation_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_anti_superficial_evaluation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_anti_superficial_evaluation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_anti_evaluator_fixing_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_anti_evaluator_fixing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_anti_evaluator_fixing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_gan_style_harness_patterns_anti_context_exhaustion_decision():
    import capri_runtime.gan_style_harness_patterns as m
    r1 = m.gan_style_harness_patterns_anti_context_exhaustion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.gan_style_harness_patterns_anti_context_exhaustion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
