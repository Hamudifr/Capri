"""AI Regression Testing patterns core (S658).

Deterministic, stdlib-only model of ECC's `ai-regression-testing` skill: structured regression testing for AI features that combines output assertions with execution-path coverage and handles model drift The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (golden_only_tests, snapshot_brittleness, flaky_tolerated, no_path_assertions, model_drift_ignored, coverage_overclaim);
* ``AIRegressionTestingReview`` / ``review_ai_regression_testing_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_GOLDEN", "AREA_PATHS", "AREA_FLAKINESS", "AREA_DRIFT", "AREA_SUITE", "AREA_COVERAGE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AIRegressionTestingReview", "review_ai_regression_testing_code", "format_review",
"ai_regression_testing_patterns_golden_outputs_decision", "ai_regression_testing_patterns_execution_paths_decision", "ai_regression_testing_patterns_flakiness_decision", "ai_regression_testing_patterns_model_drift_decision", "ai_regression_testing_patterns_regression_suite_decision", "ai_regression_testing_patterns_coverage_claim_decision", "ai_regression_testing_patterns_anti_golden_only_tests_decision", "ai_regression_testing_patterns_anti_snapshot_brittleness_decision", "ai_regression_testing_patterns_anti_flaky_tolerated_decision", "ai_regression_testing_patterns_anti_no_path_assertions_decision", "ai_regression_testing_patterns_anti_model_drift_ignored_decision", "ai_regression_testing_patterns_anti_coverage_overclaim_decision", ]

AREA_GOLDEN = "golden_outputs"
AREA_PATHS = "execution_paths"
AREA_FLAKINESS = "flakiness"
AREA_DRIFT = "model_drift"
AREA_SUITE = "regression_suite"
AREA_COVERAGE = "coverage_claim"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GOLDEN: 'Golden outputs: pin expected outputs for known inputs as regression fixtures',
    AREA_PATHS: 'Execution paths: assert the route, prompt, or tool calls the model takes',
    AREA_FLAKINESS: 'Flakiness: detect, quarantine, and fix non-deterministic tests',
    AREA_DRIFT: 'Model drift: pin model versions and detect when a fixture depends on a version',
    AREA_SUITE: 'Regression suite: run a bounded, ordered suite before claiming coverage',
    AREA_COVERAGE: 'Coverage claim: only assert coverage after the suite actually ran',
}

IDIOMS: Dict[str, str] = {
    AREA_GOLDEN: 'Pin expected outputs for representative inputs',
    AREA_PATHS: 'Assert both the output and the execution path taken',
    AREA_FLAKINESS: 'Quarantine flaky tests and fix them before release',
    AREA_DRIFT: 'Pin model versions in every regression fixture',
    AREA_SUITE: 'Run the regression suite in a fixed order before delivery',
    AREA_COVERAGE: 'Claim coverage only after the suite ran, not from intent',
}

ANTI_PATTERNS: Dict[str, str] = {
    'golden_only_tests': 'Assert only on golden outputs without path coverage',
    'snapshot_brittleness': 'Update snapshots blindly when behavior changes',
    'flaky_tolerated': 'Tolerate flaky tests instead of fixing or quarantining them',
    'no_path_assertions': 'Assert outcomes without asserting the execution path',
    'model_drift_ignored': 'Ignore model version drift in regression fixtures',
    'coverage_overclaim': 'Claim coverage without running the regression suite',
}

def _check_golden_only_tests(code: str) -> bool:
    if not re.search(r"tests\ assert\ only\ on\ golden\ outputs", code, re.IGNORECASE):
        return False
    return not re.search(r"\btests\ cover\ both\ outputs\ and\ execution\ paths\b", code, re.IGNORECASE)

def _check_snapshot_brittleness(code: str) -> bool:
    if not re.search(r"snapshots\ updated\ blindly\ when\ behavior\ changes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsnapshot\ changes\ reviewed\ against\ intended\ behavior\b", code, re.IGNORECASE)

def _check_flaky_tolerated(code: str) -> bool:
    if not re.search(r"flaky\ tests\ tolerated\ instead\ of\ fixed", code, re.IGNORECASE):
        return False
    return not re.search(r"\bflaky\ tests\ fixed\ or\ quarantined\ before\ release\b", code, re.IGNORECASE)

def _check_no_path_assertions(code: str) -> bool:
    if not re.search(r"tests\ assert\ outcomes\ without\ any\ path\ assertion", code, re.IGNORECASE):
        return False
    return not re.search(r"\btests\ assert\ both\ outcome\ and\ execution\ path\b", code, re.IGNORECASE)

def _check_model_drift_ignored(code: str) -> bool:
    if not re.search(r"model\ version\ drift\ ignored\ in\ regression\ fixtures", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodel\ versions\ pinned\ in\ regression\ fixtures\b", code, re.IGNORECASE)

def _check_coverage_overclaim(code: str) -> bool:
    if not re.search(r"coverage\ claimed\ without\ running\ the\ regression\ suite", code, re.IGNORECASE):
        return False
    return not re.search(r"\bregression\ suite\ run\ before\ claiming\ coverage\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'golden_only_tests': _check_golden_only_tests,
    'snapshot_brittleness': _check_snapshot_brittleness,
    'flaky_tolerated': _check_flaky_tolerated,
    'no_path_assertions': _check_no_path_assertions,
    'model_drift_ignored': _check_model_drift_ignored,
    'coverage_overclaim': _check_coverage_overclaim
}

_CLASSIFY_SIGNALS = {
    AREA_GOLDEN: ['pin expected outputs', 'representative inputs'],
    AREA_PATHS: ['route taken', 'assert both the output'],
    AREA_FLAKINESS: ['quarantine flaky', 'flaky tests before'],
    AREA_DRIFT: ['model version in every', 'pin the model version'],
    AREA_SUITE: ['fixed-order suite', 'suite before delivery'],
    AREA_COVERAGE: ['suite ran', 'coverage only after'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_GOLDEN, AREA_PATHS, AREA_FLAKINESS, AREA_DRIFT, AREA_SUITE, AREA_COVERAGE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_GOLDEN


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GOLDEN])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def ai_regression_testing_patterns_golden_outputs_decision(ok: bool) -> dict:
    """Decide the golden_outputs decision.

    Grounded in the ai_regression_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"golden_outputs": bool, "reason": str}``.
    """
    if ok:
        return {"golden_outputs": True, "reason": "Pin expected outputs for representative inputs"}
    return {"golden_outputs": False, "reason": "the golden_outputs idiom is not satisfied"}
def ai_regression_testing_patterns_execution_paths_decision(ok: bool) -> dict:
    """Decide the execution_paths decision.

    Grounded in the ai_regression_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"execution_paths": bool, "reason": str}``.
    """
    if ok:
        return {"execution_paths": True, "reason": "Assert both the output and the execution path taken"}
    return {"execution_paths": False, "reason": "the execution_paths idiom is not satisfied"}
def ai_regression_testing_patterns_flakiness_decision(ok: bool) -> dict:
    """Decide the flakiness decision.

    Grounded in the ai_regression_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"flakiness": bool, "reason": str}``.
    """
    if ok:
        return {"flakiness": True, "reason": "Quarantine flaky tests and fix them before release"}
    return {"flakiness": False, "reason": "the flakiness idiom is not satisfied"}
def ai_regression_testing_patterns_model_drift_decision(ok: bool) -> dict:
    """Decide the model_drift decision.

    Grounded in the ai_regression_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"model_drift": bool, "reason": str}``.
    """
    if ok:
        return {"model_drift": True, "reason": "Pin model versions in every regression fixture"}
    return {"model_drift": False, "reason": "the model_drift idiom is not satisfied"}
def ai_regression_testing_patterns_regression_suite_decision(ok: bool) -> dict:
    """Decide the regression_suite decision.

    Grounded in the ai_regression_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"regression_suite": bool, "reason": str}``.
    """
    if ok:
        return {"regression_suite": True, "reason": "Run the regression suite in a fixed order before delivery"}
    return {"regression_suite": False, "reason": "the regression_suite idiom is not satisfied"}
def ai_regression_testing_patterns_coverage_claim_decision(ok: bool) -> dict:
    """Decide the coverage_claim decision.

    Grounded in the ai_regression_testing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coverage_claim": bool, "reason": str}``.
    """
    if ok:
        return {"coverage_claim": True, "reason": "Claim coverage only after the suite ran, not from intent"}
    return {"coverage_claim": False, "reason": "the coverage_claim idiom is not satisfied"}
def ai_regression_testing_patterns_anti_golden_only_tests_decision(clean: bool) -> dict:
    """Decide the ai_regression_testing_patterns anti-golden_only_tests decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assert only on golden outputs without path coverage"}
    return {"clean": False, "reason": "anti-pattern present: Assert only on golden outputs without path coverage"}
def ai_regression_testing_patterns_anti_snapshot_brittleness_decision(clean: bool) -> dict:
    """Decide the ai_regression_testing_patterns anti-snapshot_brittleness decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Update snapshots blindly when behavior changes"}
    return {"clean": False, "reason": "anti-pattern present: Update snapshots blindly when behavior changes"}
def ai_regression_testing_patterns_anti_flaky_tolerated_decision(clean: bool) -> dict:
    """Decide the ai_regression_testing_patterns anti-flaky_tolerated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tolerate flaky tests instead of fixing or quarantining them"}
    return {"clean": False, "reason": "anti-pattern present: Tolerate flaky tests instead of fixing or quarantining them"}
def ai_regression_testing_patterns_anti_no_path_assertions_decision(clean: bool) -> dict:
    """Decide the ai_regression_testing_patterns anti-no_path_assertions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Assert outcomes without asserting the execution path"}
    return {"clean": False, "reason": "anti-pattern present: Assert outcomes without asserting the execution path"}
def ai_regression_testing_patterns_anti_model_drift_ignored_decision(clean: bool) -> dict:
    """Decide the ai_regression_testing_patterns anti-model_drift_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore model version drift in regression fixtures"}
    return {"clean": False, "reason": "anti-pattern present: Ignore model version drift in regression fixtures"}
def ai_regression_testing_patterns_anti_coverage_overclaim_decision(clean: bool) -> dict:
    """Decide the ai_regression_testing_patterns anti-coverage_overclaim decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Claim coverage without running the regression suite"}
    return {"clean": False, "reason": "anti-pattern present: Claim coverage without running the regression suite"}


@dataclass(frozen=True)
class AIRegressionTestingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ai_regression_testing_code(code: str) -> AIRegressionTestingReview:
    area = classify_pattern_area(code)
    return AIRegressionTestingReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: AIRegressionTestingReview) -> str:
    lines = ["# AI Regression Testing Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
