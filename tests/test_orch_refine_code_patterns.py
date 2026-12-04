"""Tests for capri_runtime.orch_refine_code_patterns (S512)."""

import dataclasses

import pytest

from capri_runtime.orch_refine_code_patterns import (
    AREA_GREEN, AREA_PHASES, AREA_BEHAVIOR, AREA_STEPS, AREA_GATES, AREA_COMMITS,
    ANTI_PATTERNS, PATTERN_AREAS, OrchRefineCodeReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_orch_refine_code_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("green first confirm tests", AREA_GREEN),
    ("phase mask", AREA_PHASES),
    ("behavior preserved", AREA_BEHAVIOR),
    ("small steps", AREA_STEPS),
    ("human gates gate 1", AREA_GATES),
    ("refactor commits refactor:", AREA_COMMITS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_green():
    assert classify_pattern_area("unrelated") == AREA_GREEN


@pytest.mark.parametrize("area", [AREA_GREEN, AREA_PHASES, AREA_BEHAVIOR, AREA_STEPS, AREA_GATES, AREA_COMMITS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_GREEN)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("confirm green first, small steps, refactor commit") == []


def test_detect_behavior_change():
    assert "behavior_change" in detect_anti_pattern("refactor with a behavior change")


def test_detect_red_before_start():
    assert "red_before_start" in detect_anti_pattern("refactor started with tests red before")


def test_detect_no_characterization():
    assert "no_characterization" in detect_anti_pattern("refactor with no characterization tests")


def test_detect_one_big_step():
    assert "one_big_step" in detect_anti_pattern("refactor in one big step all at once")


def test_detect_behavior_adding():
    assert "behavior_adding" in detect_anti_pattern("refactor adds new behavior during")


def test_detect_non_refactor_commit():
    assert "non_refactor_commit" in detect_anti_pattern("committed as feat commit instead")


def test_detect_skipped_gates():
    assert "skipped_gates" in detect_anti_pattern("skip gate on the refactor")


def test_review_is_frozen_dataclass():
    review = review_orch_refine_code_code("green first")
    assert isinstance(review, OrchRefineCodeReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_GREEN
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_orch_refine_code_code("refactor with behavior change and one big step")
    assert "behavior_change" in review.anti_patterns
    assert "one_big_step" in review.anti_patterns


def test_format_review_renders():
    review = review_orch_refine_code_code("green first")
    text = format_review(review)
    assert "Orchestrate Refine Code" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_orch_refine_code_code("refactor started with tests red")
    text = format_review(review)
    assert "red_before_start" in text


def test_orch_refine_code_patterns_green_first_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_green_first_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_green_first_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_phase_mask_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_phase_mask_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_phase_mask_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_behavior_preserved_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_behavior_preserved_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_behavior_preserved_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_small_steps_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_small_steps_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_small_steps_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_human_gates_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_human_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_human_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_refactor_commits_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_refactor_commits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_refactor_commits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_behavior_change_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_behavior_change_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_behavior_change_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_red_before_start_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_red_before_start_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_red_before_start_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_no_characterization_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_no_characterization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_no_characterization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_one_big_step_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_one_big_step_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_one_big_step_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_behavior_adding_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_behavior_adding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_behavior_adding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_non_refactor_commit_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_non_refactor_commit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_non_refactor_commit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_refine_code_patterns_anti_skipped_gates_decision():
    import capri_runtime.orch_refine_code_patterns as m
    r1 = m.orch_refine_code_patterns_anti_skipped_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_refine_code_patterns_anti_skipped_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
