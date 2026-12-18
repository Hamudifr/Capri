"""Tests for capri_runtime.benchmark_optimization_loop_patterns (S483)."""

import dataclasses

import pytest

from capri_runtime.benchmark_optimization_loop_patterns import (
    AREA_GOAL, AREA_BASELINE, AREA_VARIANTS, AREA_LEDGER, AREA_CONSTRAINTS, AREA_RECURSION, AREA_PROMOTE,
    ANTI_PATTERNS, PATTERN_AREAS, BenchmarkOptimizationLoopReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_benchmark_optimization_loop_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 7
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("goal and metric", AREA_GOAL),
    ("required baseline", AREA_BASELINE),
    ("variant testing", AREA_VARIANTS),
    ("run ledger", AREA_LEDGER),
    ("hard constraints", AREA_CONSTRAINTS),
    ("recursive search", AREA_RECURSION),
    ("promotion gate", AREA_PROMOTE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_goal():
    assert classify_pattern_area("unrelated") == AREA_GOAL


@pytest.mark.parametrize("area", [AREA_GOAL, AREA_BASELINE, AREA_VARIANTS, AREA_LEDGER, AREA_CONSTRAINTS, AREA_RECURSION, AREA_PROMOTE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_baseline():
    code = "optimize the goal with variants and search\n"
    assert "no_baseline" in detect_anti_pattern(code)


def test_detect_no_hard_constraints():
    code = "optimize variants for the metric and success goal\n"
    assert "no_hard_constraints" in detect_anti_pattern(code)


def test_detect_no_search_budget():
    code = "run recursive search and variants for the loop\n"
    assert "no_search_budget" in detect_anti_pattern(code)


def test_detect_no_ledger():
    code = "run variants and search to optimize the benchmark loop\n"
    assert "no_ledger" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "define goal metric and constraints; measure baseline; one-hypothesis variants; "
        "ledger per run; reject constraint failures; bounded recursion; promotion gate with rollback\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_benchmark_optimization_loop_code("optimize the goal with variants and search")
    assert isinstance(review, BenchmarkOptimizationLoopReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Benchmark Optimization Loop Review" in out


def test_review_dataclass_is_frozen():
    review = review_benchmark_optimization_loop_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_benchmark_optimization_loop_patterns_goal_and_metric_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_goal_and_metric_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_goal_and_metric_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_required_baseline_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_required_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_required_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_variant_testing_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_variant_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_variant_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_run_ledger_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_run_ledger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_run_ledger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_hard_constraints_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_hard_constraints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_hard_constraints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_recursive_search_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_recursive_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_recursive_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_promotion_gate_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_promotion_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_promotion_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_no_baseline_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_no_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_no_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_no_hard_constraints_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_no_hard_constraints_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_no_hard_constraints_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_no_search_budget_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_no_search_budget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_no_search_budget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_no_ledger_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_no_ledger_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_no_ledger_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_lowered_standard_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_lowered_standard_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_lowered_standard_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_single_attempt_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_single_attempt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_single_attempt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_unbounded_recursion_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_unbounded_recursion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_unbounded_recursion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_optimization_loop_patterns_anti_no_promotion_gate_decision():
    import capri_runtime.benchmark_optimization_loop_patterns as m
    r1 = m.benchmark_optimization_loop_patterns_anti_no_promotion_gate_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_optimization_loop_patterns_anti_no_promotion_gate_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
