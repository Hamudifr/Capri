"""Tests for capri_runtime.orch_build_mvp_patterns (S508)."""

import dataclasses

import pytest

from capri_runtime.orch_build_mvp_patterns import (
    AREA_SPEC, AREA_SLICES, AREA_GAN, AREA_GATES, AREA_COMMITS, AREA_EVAL_MODE,
    ANTI_PATTERNS, PATTERN_AREAS, OrchBuildMvpReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_orch_build_mvp_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("spec intake sdd", AREA_SPEC),
    ("vertical slices", AREA_SLICES),
    ("gan harness generator evaluator", AREA_GAN),
    ("human gates slice plan", AREA_GATES),
    ("feat commits", AREA_COMMITS),
    ("eval mode playwright", AREA_EVAL_MODE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_spec():
    assert classify_pattern_area("unrelated") == AREA_SPEC


@pytest.mark.parametrize("area", [AREA_SPEC, AREA_SLICES, AREA_GAN, AREA_GATES, AREA_COMMITS, AREA_EVAL_MODE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_SPEC)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("spec read, vertical slices, gan harness, gated commits") == []


def test_detect_breadth_first_slices():
    assert "breadth_first_slices" in detect_anti_pattern("slices planned all models then all views")


def test_detect_skipped_spec_read():
    assert "skipped_spec_read" in detect_anti_pattern("skip spec read and not read spec")


def test_detect_missing_gan_harness():
    assert "missing_gan_harness" in detect_anti_pattern("hand-roll the build loop with no gan")


def test_detect_skipped_gate1():
    assert "skipped_gate1" in detect_anti_pattern("skip gate 1 slice plan approval")


def test_detect_bad_eval_mode():
    assert "bad_eval_mode" in detect_anti_pattern("eval mode mismatch, playwright on non-ui")


def test_detect_commit_before_gate2():
    assert "commit_before_gate2" in detect_anti_pattern("commit before gate 2 confirm")


def test_review_is_frozen_dataclass():
    review = review_orch_build_mvp_code("spec intake")
    assert isinstance(review, OrchBuildMvpReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_SPEC
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_orch_build_mvp_code("skip spec read and hand-roll no gan")
    assert "skipped_spec_read" in review.anti_patterns
    assert "missing_gan_harness" in review.anti_patterns


def test_format_review_renders():
    review = review_orch_build_mvp_code("spec intake")
    text = format_review(review)
    assert "Orchestrate Build MVP" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_orch_build_mvp_code("slices planned all views breadth first")
    text = format_review(review)
    assert "breadth_first_slices" in text


def test_orch_build_mvp_patterns_spec_intake_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_spec_intake_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_spec_intake_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_vertical_slices_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_vertical_slices_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_vertical_slices_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_gan_harness_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_gan_harness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_gan_harness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_human_gates_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_human_gates_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_human_gates_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_feat_commits_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_feat_commits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_feat_commits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_eval_mode_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_eval_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_eval_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_anti_breadth_first_slices_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_anti_breadth_first_slices_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_anti_breadth_first_slices_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_anti_skipped_spec_read_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_anti_skipped_spec_read_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_anti_skipped_spec_read_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_anti_missing_gan_harness_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_anti_missing_gan_harness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_anti_missing_gan_harness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_anti_skipped_gate1_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_anti_skipped_gate1_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_anti_skipped_gate1_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_anti_bad_eval_mode_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_anti_bad_eval_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_anti_bad_eval_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_orch_build_mvp_patterns_anti_commit_before_gate2_decision():
    import capri_runtime.orch_build_mvp_patterns as m
    r1 = m.orch_build_mvp_patterns_anti_commit_before_gate2_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.orch_build_mvp_patterns_anti_commit_before_gate2_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
