"""Tests for capri_runtime.project_flow_ops_patterns (S519)."""

import dataclasses

import pytest

from capri_runtime.project_flow_ops_patterns import (
    AREA_PUBLIC, AREA_INTERNAL, AREA_CLASSIFY, AREA_LINEAR, AREA_CONSISTENCY, AREA_REVIEW, AREA_OUTPUT,
    ANTI_PATTERNS, PATTERN_AREAS, ProjectFlowOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_project_flow_ops_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("public surface github", AREA_PUBLIC),
    ("internal lane linear", AREA_INTERNAL),
    ("classification merge port", AREA_CLASSIFY),
    ("linear decision warranted", AREA_LINEAR),
    ("consistency github and linear", AREA_CONSISTENCY),
    ("review rules ci red", AREA_REVIEW),
    ("output format", AREA_OUTPUT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_public():
    assert classify_pattern_area("unrelated") == AREA_PUBLIC


@pytest.mark.parametrize("area", [AREA_PUBLIC, AREA_INTERNAL, AREA_CLASSIFY, AREA_LINEAR, AREA_CONSISTENCY, AREA_REVIEW, AREA_OUTPUT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_falls_back():
    assert select_idiom("bogus") == select_idiom(AREA_PUBLIC)


@pytest.mark.parametrize("name", sorted(ANTI_PATTERNS))
def test_anti_patterns_have_descriptions(name):
    assert isinstance(ANTI_PATTERNS[name], str) and ANTI_PATTERNS[name]


def test_detect_no_anti_pattern():
    assert detect_anti_pattern("github public, linear internal, classified, consistent") == []


def test_detect_merge_from_title():
    assert "merge_from_title" in detect_anti_pattern("merge from title only, trust alone")


def test_detect_ci_red_ignored():
    assert "ci_red_ignored" in detect_anti_pattern("ci red ignored, pretend it is fine")


def test_detect_mechanical_mirror():
    assert "mechanical_mirror" in detect_anti_pattern("mirror everything to linear mechanically")


def test_detect_external_not_rebuilt():
    assert "external_not_rebuilt" in detect_anti_pattern("external source valuable but not rebuilt")


def test_detect_blocker_hidden():
    assert "blocker_hidden" in detect_anti_pattern("blocker hidden behind tooling")


def test_detect_unclassified():
    assert "unclassified" in detect_anti_pattern("work item with no classification, unclassified")


def test_detect_inconsistent():
    assert "inconsistent" in detect_anti_pattern("github and linear states inconsistent")


def test_review_is_frozen_dataclass():
    review = review_project_flow_ops_code("public surface")
    assert isinstance(review, ProjectFlowOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "x"
    assert review.area == AREA_PUBLIC
    assert isinstance(review.anti_patterns, tuple)


def test_review_anti_patterns_detected():
    review = review_project_flow_ops_code("merge from title and ci red ignored")
    assert "merge_from_title" in review.anti_patterns
    assert "ci_red_ignored" in review.anti_patterns


def test_format_review_renders():
    review = review_project_flow_ops_code("public surface")
    text = format_review(review)
    assert "Project Flow Ops" in text
    assert review.area in text
    assert review.idiom in text


def test_format_review_with_anti_patterns():
    review = review_project_flow_ops_code("item unclassified with no state")
    text = format_review(review)
    assert "unclassified" in text


def test_project_flow_ops_patterns_public_surface_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_public_surface_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_public_surface_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_internal_lane_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_internal_lane_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_internal_lane_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_classification_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_classification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_classification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_linear_decision_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_linear_decision_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_linear_decision_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_consistency_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_consistency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_consistency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_review_rules_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_review_rules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_review_rules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_output_format_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_output_format_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_output_format_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_merge_from_title_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_merge_from_title_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_merge_from_title_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_ci_red_ignored_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_ci_red_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_ci_red_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_mechanical_mirror_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_mechanical_mirror_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_mechanical_mirror_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_external_not_rebuilt_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_external_not_rebuilt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_external_not_rebuilt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_blocker_hidden_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_blocker_hidden_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_blocker_hidden_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_unclassified_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_unclassified_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_unclassified_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_project_flow_ops_patterns_anti_inconsistent_decision():
    import capri_runtime.project_flow_ops_patterns as m
    r1 = m.project_flow_ops_patterns_anti_inconsistent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.project_flow_ops_patterns_anti_inconsistent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
