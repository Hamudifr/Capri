"""Benchmark Optimization Loop patterns core (S483).

Deterministic, stdlib-only model of ECC's `benchmark-optimization-loop`
skill: turning a user's improvement goal into a bounded
benchmark-guided loop — define success and hard constraints, establish
a baseline, test one-hypothesis variants, and promote the best measured
admissible result with reproducible commands. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> loop area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no baseline, no hard constraints, no search budget,
  no ledger, lowered standard, single attempt, unbounded recursion,
  no promotion gate);
* ``BenchmarkOptimizationLoopReview`` /
  ``review_benchmark_optimization_loop_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GOAL", "AREA_BASELINE", "AREA_VARIANTS", "AREA_LEDGER", "AREA_CONSTRAINTS",
    "AREA_RECURSION", "AREA_PROMOTE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BenchmarkOptimizationLoopReview", "review_benchmark_optimization_loop_code",
    "format_review",
"benchmark_optimization_loop_patterns_goal_and_metric_decision", "benchmark_optimization_loop_patterns_required_baseline_decision", "benchmark_optimization_loop_patterns_variant_testing_decision", "benchmark_optimization_loop_patterns_run_ledger_decision", "benchmark_optimization_loop_patterns_hard_constraints_decision", "benchmark_optimization_loop_patterns_recursive_search_decision", "benchmark_optimization_loop_patterns_promotion_gate_decision", "benchmark_optimization_loop_patterns_anti_no_baseline_decision", "benchmark_optimization_loop_patterns_anti_no_hard_constraints_decision", "benchmark_optimization_loop_patterns_anti_no_search_budget_decision", "benchmark_optimization_loop_patterns_anti_no_ledger_decision", "benchmark_optimization_loop_patterns_anti_lowered_standard_decision", "benchmark_optimization_loop_patterns_anti_single_attempt_decision", "benchmark_optimization_loop_patterns_anti_unbounded_recursion_decision", "benchmark_optimization_loop_patterns_anti_no_promotion_gate_decision", ]

AREA_GOAL = "goal_and_metric"
AREA_BASELINE = "required_baseline"
AREA_VARIANTS = "variant_testing"
AREA_LEDGER = "run_ledger"
AREA_CONSTRAINTS = "hard_constraints"
AREA_RECURSION = "recursive_search"
AREA_PROMOTE = "promotion_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GOAL: "User goal, primary metric, direction, and constraints",
    AREA_BASELINE: "Establishing the current baseline before optimizing",
    AREA_VARIANTS: "One-hypothesis variants tested under comparable conditions",
    AREA_LEDGER: "Per-run ledger of hypothesis, command, result, decision",
    AREA_CONSTRAINTS: "Correctness/quality/safety hard constraints kept green",
    AREA_RECURSION: "Bounded recursive search with reserved acceptance cases",
    AREA_PROMOTE: "Promotion gate before a variant becomes the new default",
}

IDIOMS: Dict[str, str] = {
    AREA_GOAL: "Freeze metric, sample set, expected results, and evaluator",
    AREA_BASELINE: "Measure the baseline before optimizing; reuse only comparable evidence",
    AREA_VARIANTS: "Generate one-hypothesis variants; run under comparable conditions",
    AREA_LEDGER: "Record hypothesis, command, versions, results, keep/reject per run",
    AREA_CONSTRAINTS: "Reject variants that fail correctness, safety, or reproducibility",
    AREA_RECURSION: "Persist every run; stop when improvement is within noise or budget",
    AREA_PROMOTE: "Promote only after constraints pass, delta repeats, rollback is clear",
}


def _no_baseline(code: str) -> bool:
    return bool(re.search(r"(?i)(optimize|improve|variant|search)", code)) and bool(
        re.search(r"(?i)(goal|metric|loop)", code)
    ) and not bool(re.search(r"(?i)(baseline|measure.*baseline|establish)", code))


def _no_hard_constraints(code: str) -> bool:
    return bool(re.search(r"(?i)(variant|optimize|improve)", code)) and bool(
        re.search(r"(?i)(metric|success|goal)", code)
    ) and not bool(re.search(r"(?i)(constraint|hard.?constraint|correctness|safety)", code))


def _no_search_budget(code: str) -> bool:
    return bool(re.search(r"(?i)(recursive|search|variant|optimize)", code)) and bool(
        re.search(r"(?i)(loop|search|variant)", code)
    ) and not bool(re.search(r"(?i)(budget|max.?variants|max.?time|max.?spend|bounded)", code))


def _no_ledger(code: str) -> bool:
    return bool(re.search(r"(?i)(variant|run|search)", code)) and bool(
        re.search(r"(?i)(optimize|benchmark|loop)", code)
    ) and not bool(re.search(r"(?i)(ledger|record|hypothesis.*command|keep.?reject)", code))


def _lowered_standard(code: str) -> bool:
    return bool(re.search(r"(?i)(optimize|improve|speed)", code)) and bool(
        re.search(r"(?i)(lower|loosen|reduce.*standard|weaken)", code)
    ) and not bool(re.search(r"(?i)(implementation|rather.?than|keep.*standard)", code))


def _single_attempt(code: str) -> bool:
    return bool(re.search(r"(?i)(result|statistic|success)", code)) and bool(
        re.search(r"(?i)(attempt|run|trial)", code)
    ) and not bool(re.search(r"(?i)(repeated|repeat|repeat.*delta|multiple)", code))


def _unbounded_recursion(code: str) -> bool:
    return bool(re.search(r"(?i)(recursive|recursion|hyperparameter|search)", code)) and bool(
        re.search(r"(?i)(optimize|loop)", code)
    ) and not bool(re.search(r"(?i)(bounded|budget|stop|within.*noise)", code))


def _no_promotion_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(promote|winner|default|candidate)", code)) and bool(
        re.search(r"(?i)(variant|optimize|result)", code)
    ) and not bool(re.search(r"(?i)(promotion|gate|rollback|constraint.*pass|repeated)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_baseline": "Optimizing without establishing a baseline",
    "no_hard_constraints": "Optimizing without correctness/safety hard constraints",
    "no_search_budget": "Search/recursion without a bounded budget",
    "no_ledger": "Runs not recorded in a hypothesis/command ledger",
    "lowered_standard": "Standard quietly lowered instead of implementation optimized",
    "single_attempt": "Result reported from a single attempt without repetition",
    "unbounded_recursion": "Recursive search without a stopping condition",
    "no_promotion_gate": "Variant promoted without a promotion gate",
}
_ANTI_CHECKS = {
    "no_baseline": _no_baseline,
    "no_hard_constraints": _no_hard_constraints,
    "no_search_budget": _no_search_budget,
    "no_ledger": _no_ledger,
    "lowered_standard": _lowered_standard,
    "single_attempt": _single_attempt,
    "unbounded_recursion": _unbounded_recursion,
    "no_promotion_gate": _no_promotion_gate,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GOAL: ("goal", "metric", "success threshold", "primary metric"),
        AREA_BASELINE: ("baseline", "required baseline", "establish baseline"),
        AREA_VARIANTS: ("variant", "one-hypothesis", "variant testing"),
        AREA_LEDGER: ("ledger", "run ledger", "hypothesis"),
        AREA_CONSTRAINTS: ("hard constraint", "constraints", "correctness"),
        AREA_RECURSION: ("recursive", "recursion", "hyperparameter"),
        AREA_PROMOTE: ("promotion", "promote", "winner", "promotion gate"),
    }
    for area in (AREA_GOAL, AREA_BASELINE, AREA_VARIANTS, AREA_LEDGER, AREA_CONSTRAINTS, AREA_RECURSION, AREA_PROMOTE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GOAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GOAL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def benchmark_optimization_loop_patterns_goal_and_metric_decision(ok: bool) -> dict:
    """Decide the goal_and_metric decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"goal_and_metric": bool, "reason": str}``.
    """
    if ok:
        return {"goal_and_metric": True, "reason": "Freeze metric, sample set, expected results, and evaluator"}
    return {"goal_and_metric": False, "reason": "the goal_and_metric idiom is not satisfied"}
def benchmark_optimization_loop_patterns_required_baseline_decision(ok: bool) -> dict:
    """Decide the required_baseline decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"required_baseline": bool, "reason": str}``.
    """
    if ok:
        return {"required_baseline": True, "reason": "Measure the baseline before optimizing; reuse only comparable evidence"}
    return {"required_baseline": False, "reason": "the required_baseline idiom is not satisfied"}
def benchmark_optimization_loop_patterns_variant_testing_decision(ok: bool) -> dict:
    """Decide the variant_testing decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"variant_testing": bool, "reason": str}``.
    """
    if ok:
        return {"variant_testing": True, "reason": "Generate one-hypothesis variants; run under comparable conditions"}
    return {"variant_testing": False, "reason": "the variant_testing idiom is not satisfied"}
def benchmark_optimization_loop_patterns_run_ledger_decision(ok: bool) -> dict:
    """Decide the run_ledger decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"run_ledger": bool, "reason": str}``.
    """
    if ok:
        return {"run_ledger": True, "reason": "Record hypothesis, command, versions, results, keep/reject per run"}
    return {"run_ledger": False, "reason": "the run_ledger idiom is not satisfied"}
def benchmark_optimization_loop_patterns_hard_constraints_decision(ok: bool) -> dict:
    """Decide the hard_constraints decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hard_constraints": bool, "reason": str}``.
    """
    if ok:
        return {"hard_constraints": True, "reason": "Reject variants that fail correctness, safety, or reproducibility"}
    return {"hard_constraints": False, "reason": "the hard_constraints idiom is not satisfied"}
def benchmark_optimization_loop_patterns_recursive_search_decision(ok: bool) -> dict:
    """Decide the recursive_search decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recursive_search": bool, "reason": str}``.
    """
    if ok:
        return {"recursive_search": True, "reason": "Persist every run; stop when improvement is within noise or budget"}
    return {"recursive_search": False, "reason": "the recursive_search idiom is not satisfied"}
def benchmark_optimization_loop_patterns_promotion_gate_decision(ok: bool) -> dict:
    """Decide the promotion_gate decision.

    Grounded in the benchmark_optimization_loop_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"promotion_gate": bool, "reason": str}``.
    """
    if ok:
        return {"promotion_gate": True, "reason": "Promote only after constraints pass, delta repeats, rollback is clear"}
    return {"promotion_gate": False, "reason": "the promotion_gate idiom is not satisfied"}
def benchmark_optimization_loop_patterns_anti_no_baseline_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-no_baseline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Optimizing without establishing a baseline"}
    return {"clean": False, "reason": "anti-pattern present: Optimizing without establishing a baseline"}
def benchmark_optimization_loop_patterns_anti_no_hard_constraints_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-no_hard_constraints decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Optimizing without correctness/safety hard constraints"}
    return {"clean": False, "reason": "anti-pattern present: Optimizing without correctness/safety hard constraints"}
def benchmark_optimization_loop_patterns_anti_no_search_budget_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-no_search_budget decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Search/recursion without a bounded budget"}
    return {"clean": False, "reason": "anti-pattern present: Search/recursion without a bounded budget"}
def benchmark_optimization_loop_patterns_anti_no_ledger_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-no_ledger decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Runs not recorded in a hypothesis/command ledger"}
    return {"clean": False, "reason": "anti-pattern present: Runs not recorded in a hypothesis/command ledger"}
def benchmark_optimization_loop_patterns_anti_lowered_standard_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-lowered_standard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Standard quietly lowered instead of implementation optimized"}
    return {"clean": False, "reason": "anti-pattern present: Standard quietly lowered instead of implementation optimized"}
def benchmark_optimization_loop_patterns_anti_single_attempt_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-single_attempt decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Result reported from a single attempt without repetition"}
    return {"clean": False, "reason": "anti-pattern present: Result reported from a single attempt without repetition"}
def benchmark_optimization_loop_patterns_anti_unbounded_recursion_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-unbounded_recursion decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Recursive search without a stopping condition"}
    return {"clean": False, "reason": "anti-pattern present: Recursive search without a stopping condition"}
def benchmark_optimization_loop_patterns_anti_no_promotion_gate_decision(clean: bool) -> dict:
    """Decide the benchmark_optimization_loop_patterns anti-no_promotion_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Variant promoted without a promotion gate"}
    return {"clean": False, "reason": "anti-pattern present: Variant promoted without a promotion gate"}


@dataclass(frozen=True)
class BenchmarkOptimizationLoopReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_benchmark_optimization_loop_code(code: str) -> BenchmarkOptimizationLoopReview:
    area = classify_pattern_area(code)
    return BenchmarkOptimizationLoopReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BenchmarkOptimizationLoopReview) -> str:
    lines = ["# Benchmark Optimization Loop Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
