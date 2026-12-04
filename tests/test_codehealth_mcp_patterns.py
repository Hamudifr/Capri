"""Tests for capri_runtime.codehealth_mcp_patterns (S538)."""

import dataclasses

import pytest

from capri_runtime.codehealth_mcp_patterns import (
    AREA_REVIEW, AREA_SCORE, AREA_GATE, AREA_DELTA, AREA_BASELINE, AREA_FALLBACK,
    ANTI_PATTERNS, PATTERN_AREAS, CodeHealthMcpReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_codehealth_mcp_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("pre-edit review code_health_review", AREA_REVIEW),
    ("post-change score after each change", AREA_SCORE),
    ("commit pr gate safeguard", AREA_GATE),
    ("delta check compare to baseline", AREA_DELTA),
    ("baseline record baseline", AREA_BASELINE),
    ("unavailable fallback mcp down", AREA_FALLBACK),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_review():
    assert classify_pattern_area("unrelated") == AREA_REVIEW


@pytest.mark.parametrize("area", [AREA_REVIEW, AREA_SCORE, AREA_GATE, AREA_DELTA, AREA_BASELINE, AREA_FALLBACK])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_REVIEW)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("review before editing, score after change, commit gate, delta check, baseline") == []


def test_detect_edit_first_check_later():
    assert "edit_first_check_later" in detect_anti_pattern("edit first and check later, check after the edit only")


def test_detect_ignore_score_drop():
    assert "ignore_score_drop" in detect_anti_pattern("score drop accepted and mark done while the score is lower")


def test_detect_broad_refactor_red():
    assert "broad_refactor_red" in detect_anti_pattern("refactor that is a broad refactor on a red file below 5")


def test_detect_invented_scores():
    assert "invented_scores" in detect_anti_pattern("health score with invented scores and fake the score")


def test_detect_skipped_gate():
    assert "skipped_gate" in detect_anti_pattern("commit and pr with skip the gate and no gate")


def test_detect_missing_baseline():
    assert "missing_baseline" in detect_anti_pattern("score editing with missing baseline and no baseline record")


def test_detect_no_delta_check():
    assert "no_delta_check" in detect_anti_pattern("score delta with no delta check and skip the delta")


def test_detect_no_mcp_down():
    assert "no_mcp_down" in detect_anti_pattern("mcp unavailable with mcp down ignored and invent when down")


def test_review_is_frozen_dataclass():
    review = review_codehealth_mcp_code("pre-edit review")
    assert isinstance(review, CodeHealthMcpReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_REVIEW
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_codehealth_mcp_code("edit first and check later, ignore the score drop")
    assert "edit_first_check_later" in review.anti_patterns
    assert "ignore_score_drop" in review.anti_patterns


def test_format_review_renders():
    review = review_codehealth_mcp_code("pre-edit review")
    text = format_review(review)
    assert "CodeHealth MCP" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_codehealth_mcp_code("commit and pr with skip the gate")
    text = format_review(review)
    assert "skipped_gate" in text


def test_codehealth_mcp_patterns_pre_edit_review_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_pre_edit_review_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_pre_edit_review_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_post_change_score_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_post_change_score_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_post_change_score_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_commit_pr_gate_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_commit_pr_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_commit_pr_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_delta_check_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_delta_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_delta_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_baseline_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_unavailable_fallback_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_unavailable_fallback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_unavailable_fallback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_edit_first_check_later_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_edit_first_check_later_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_edit_first_check_later_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_ignore_score_drop_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_ignore_score_drop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_ignore_score_drop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_broad_refactor_red_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_broad_refactor_red_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_broad_refactor_red_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_invented_scores_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_invented_scores_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_invented_scores_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_skipped_gate_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_skipped_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_skipped_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_missing_baseline_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_missing_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_missing_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_no_delta_check_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_no_delta_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_no_delta_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_codehealth_mcp_patterns_anti_no_mcp_down_decision():
    import capri_runtime.codehealth_mcp_patterns as m
    r1 = m.codehealth_mcp_patterns_anti_no_mcp_down_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.codehealth_mcp_patterns_anti_no_mcp_down_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
