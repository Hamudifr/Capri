"""Tests for capri_runtime.blueprint_patterns (S565)."""

import dataclasses

import pytest

from capri_runtime.blueprint_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_BRIEFS, AREA_DEPS, AREA_MUTATION,
    AREA_REVIEW, AREA_SCOPE, AREA_STEPS,
    BlueprintReview, classify_pattern_area, detect_anti_pattern, format_review,
    review_blueprint_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("scope the multi-pr objective", AREA_SCOPE),
    ("step breakdown with exit criteria", AREA_STEPS),
    ("context brief self-contained", AREA_BRIEFS),
    ("dependency graph parallel", AREA_DEPS),
    ("adversarial review gate", AREA_REVIEW),
    ("plan mutation audit trail", AREA_MUTATION),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_scope():
    assert classify_pattern_area("unrelated") == AREA_SCOPE


@pytest.mark.parametrize("area", [AREA_BRIEFS, AREA_DEPS, AREA_MUTATION, AREA_REVIEW, AREA_SCOPE, AREA_STEPS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SCOPE)


@pytest.mark.parametrize("anti,code", [
    ("single_pr_scope", "blueprint a single pr task"),
    ("no_context_brief", "step without brief"),
    ("no_review_gate", "plan with no review gate"),
    ("no_dependency_graph", "step with no dependency graph"),
    ("no_rollback_plan", "plan with no rollback plan"),
    ("no_mutation_protocol", "plan with no mutation protocol"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "single_pr_scope": "blueprint a multi-pr migration",
        "no_context_brief": "step with context brief included",
        "no_review_gate": "plan with adversarial review run",
        "no_dependency_graph": "dependency graph built for steps",
        "no_rollback_plan": "step with rollback strategy assigned",
        "no_mutation_protocol": "mutation protocol defined for the plan",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_blueprint_code("scope the multi-pr objective")
    assert isinstance(review, BlueprintReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_MUTATION


def test_review_clean_code_no_anti_patterns():
    review = review_blueprint_code("blueprint a multi-pr migration")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_blueprint_code("plan with no review gate")
    text = format_review(review)
    assert "Blueprint Review" in text
    assert review.area in text
    assert "no_review_gate" in text


def test_blueprint_patterns_scope_selection_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_scope_selection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_scope_selection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_step_breakdown_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_step_breakdown_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_step_breakdown_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_context_briefs_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_context_briefs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_context_briefs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_dependency_graph_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_dependency_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_dependency_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_review_gate_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_review_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_review_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_mutation_protocol_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_mutation_protocol_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_mutation_protocol_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_anti_single_pr_scope_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_anti_single_pr_scope_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_anti_single_pr_scope_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_anti_no_context_brief_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_anti_no_context_brief_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_anti_no_context_brief_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_anti_no_review_gate_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_anti_no_review_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_anti_no_review_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_anti_no_dependency_graph_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_anti_no_dependency_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_anti_no_dependency_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_anti_no_rollback_plan_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_anti_no_rollback_plan_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_anti_no_rollback_plan_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_blueprint_patterns_anti_no_mutation_protocol_decision():
    import capri_runtime.blueprint_patterns as m
    r1 = m.blueprint_patterns_anti_no_mutation_protocol_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.blueprint_patterns_anti_no_mutation_protocol_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
