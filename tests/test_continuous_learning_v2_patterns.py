"""Tests for capri_runtime.continuous_learning_v2_patterns (S504)."""

import dataclasses

import pytest

from capri_runtime.continuous_learning_v2_patterns import (
    AREA_MODEL, AREA_OBSERVATION, AREA_SCOPE, AREA_CONFIDENCE, AREA_EVOLUTION, AREA_PROMOTION,
    ANTI_PATTERNS, PATTERN_AREAS, ContinuousLearningV2Review, classify_pattern_area,
    detect_anti_pattern, format_review, review_continuous_learning_v2_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("instinct model atomic behavior", AREA_MODEL),
    ("observation hooks pretooluse", AREA_OBSERVATION),
    ("project scope project-scoped", AREA_SCOPE),
    ("confidence scoring weighted", AREA_CONFIDENCE),
    ("evolution cluster into skills", AREA_EVOLUTION),
    ("promotion to global", AREA_PROMOTION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_model():
    assert classify_pattern_area("unrelated") == AREA_MODEL


@pytest.mark.parametrize("area", [AREA_MODEL, AREA_OBSERVATION, AREA_SCOPE, AREA_CONFIDENCE, AREA_EVOLUTION, AREA_PROMOTION])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_MODEL)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("atomic instincts with confidence, project scope, and evidence") == []


def test_detect_global_only_storage():
    assert "global_only_storage" in detect_anti_pattern("instincts stored globally only with no per-project")


def test_detect_no_confidence():
    assert "no_confidence" in detect_anti_pattern("learned instincts without confidence weighting")


def test_detect_no_scope_isolation():
    assert "no_scope_isolation" in detect_anti_pattern("cross-project contamination with no isolation")


def test_detect_hook_duplication():
    assert "hook_duplication" in detect_anti_pattern("hook registered twice with duplicate execution")


def test_detect_stale_instincts():
    assert "stale_instincts" in detect_anti_pattern("instincts are stale and contradicted")


def test_detect_over_promotion():
    assert "over_promotion" in detect_anti_pattern("promote every instinct to global too early")


def test_detect_no_evidence():
    assert "no_evidence" in detect_anti_pattern("instinct created with no evidence and a guess")


def test_review_is_frozen_dataclass():
    review = review_continuous_learning_v2_code("instinct model")
    assert isinstance(review, ContinuousLearningV2Review)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_MODEL
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_continuous_learning_v2_code("instincts stored globally only, no confidence")
    assert "global_only_storage" in review.anti_patterns
    assert "no_confidence" in review.anti_patterns


def test_format_review_renders():
    review = review_continuous_learning_v2_code("instinct model")
    text = format_review(review)
    assert "Continuous Learning v2" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_continuous_learning_v2_code("instincts without confidence and no evidence")
    text = format_review(review)
    assert "no_confidence" in text


def test_continuous_learning_v2_patterns_instinct_model_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_instinct_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_instinct_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_observation_hooks_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_observation_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_observation_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_project_scope_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_project_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_project_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_confidence_scoring_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_confidence_scoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_confidence_scoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_evolution_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_evolution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_evolution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_promotion_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_promotion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_promotion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_global_only_storage_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_global_only_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_global_only_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_no_confidence_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_no_confidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_no_confidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_no_scope_isolation_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_no_scope_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_no_scope_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_hook_duplication_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_hook_duplication_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_hook_duplication_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_stale_instincts_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_stale_instincts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_stale_instincts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_over_promotion_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_over_promotion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_over_promotion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_continuous_learning_v2_patterns_anti_no_evidence_decision():
    import capri_runtime.continuous_learning_v2_patterns as m
    r1 = m.continuous_learning_v2_patterns_anti_no_evidence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.continuous_learning_v2_patterns_anti_no_evidence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
