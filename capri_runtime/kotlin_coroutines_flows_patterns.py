"""Kotlin Coroutines & Flow patterns core (S419).

Deterministic, stdlib-only model of ECC's `kotlin-coroutines-flows`
skill: Kotlin Coroutines and Flow patterns for Android and KMP —
structured concurrency, Flow operators, StateFlow, error handling, and
testing. The skill ships Kotlin examples; the adoptable deterministic
core is the **classification, idiom selection, anti-pattern detection,
and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (GlobalScope usage, collecting Flows in init without a
  scope, MutableStateFlow with mutable collections, catching
  CancellationException, flowOn(Main) to collect, Flow in @Composable
  without remember);
* ``CoroutineReview`` / ``review_coroutine_code(code)`` -> a
  deterministic review combining area classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Kotlin coroutines runtime is external; classification and detection
are fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_CONCURRENCY", "AREA_FLOW", "AREA_DISPATCHERS", "AREA_CANCELLATION", "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CoroutineReview", "review_coroutine_code", "format_review",
"kotlin_coroutines_flows_patterns_structured_concurrency_decision", "kotlin_coroutines_flows_patterns_flow_patterns_decision", "kotlin_coroutines_flows_patterns_dispatchers_decision", "kotlin_coroutines_flows_patterns_cancellation_decision", "kotlin_coroutines_flows_patterns_testing_decision", "kotlin_coroutines_flows_patterns_anti_globalscope_usage_decision", "kotlin_coroutines_flows_patterns_anti_collect_in_init_without_scope_decision", "kotlin_coroutines_flows_patterns_anti_mutable_stateflow_mutable_collections_decision", "kotlin_coroutines_flows_patterns_anti_catching_cancellation_exception_decision", "kotlin_coroutines_flows_patterns_anti_flowon_main_collect_decision", "kotlin_coroutines_flows_patterns_anti_flow_in_composable_without_remember_decision", "kotlin_coroutines_flows_patterns_area_classify_decision", ]

AREA_CONCURRENCY = "structured_concurrency"
AREA_FLOW = "flow_patterns"
AREA_DISPATCHERS = "dispatchers"
AREA_CANCELLATION = "cancellation"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONCURRENCY: "scope hierarchy, coroutineScope/async, supervisorScope",
    AREA_FLOW: "Flow, StateFlow, SharedFlow, operators, combine, stateIn",
    AREA_DISPATCHERS: "Dispatchers.Default/IO/Main, withContext",
    AREA_CANCELLATION: "ensureActive, try/finally cleanup, cooperative cancellation",
    AREA_TESTING: "runTest, Turbine, TestDispatcher, faking Flows",
}

IDIOMS: Dict[str, str] = {
    AREA_CONCURRENCY: "Use structured concurrency with scoped launch/async instead of GlobalScope",
    AREA_FLOW: "Model reactive streams with Flow, StateFlow, and SharedFlow and use operators",
    AREA_DISPATCHERS: "Select the dispatcher with withContext for CPU/IO/Main work",
    AREA_CANCELLATION: "Check ensureActive() in loops and clean up in try/finally",
    AREA_TESTING: "Test coroutines and Flows with runTest, Turbine, and TestDispatcher",
}


def _globalscope_usage(code: str) -> bool:
    return bool(re.search(r"\bGlobalScope\s*\.\s*launch", code))


def _collect_in_init_without_scope(code: str) -> bool:
    return bool(re.search(r"\binit\s*\{", code)) and bool(
        re.search(r"\.collect\s*\{", code)
    ) and not bool(re.search(r"viewModelScope|lifecycleScope|coroutineScope|supervisorScope", code))


def _mutable_stateflow_mutable_collections(code: str) -> bool:
    return bool(re.search(r"\bMutableStateFlow\b", code)) and bool(
        re.search(r"\.add\s*\(|\.addAll\s*\(|\.remove\s*\(|\.clear\s*\(|\.add\w*\s*\(.*\)\s*$", code, re.MULTILINE)
    ) and not bool(re.search(r"\.update\s*\{|copy\s*\(", code))


def _catching_cancellation_exception(code: str) -> bool:
    return bool(re.search(r"catch\s*\([^)]*CancellationException", code))


def _flowon_main_collect(code: str) -> bool:
    return bool(re.search(r"\bflowOn\s*\(\s*Dispatchers\.Main", code, re.IGNORECASE))


def _flow_in_composable_without_remember(code: str) -> bool:
    return bool(re.search(r"@Composable", code, re.IGNORECASE)) and bool(
        re.search(r"\bflow\s*\{|=\s*flow\s*\(|\.flow\s*\(", code)
    ) and not bool(re.search(r"\bremember\s*[({]", code))


ANTI_PATTERNS: Dict[str, str] = {
    "globalscope_usage": "using GlobalScope.launch, leaking coroutines without structured cancellation",
    "collect_in_init_without_scope": "collecting a Flow in init {} without a coroutine scope",
    "mutable_stateflow_mutable_collections": "MutableStateFlow holding a mutable collection instead of immutable copies",
    "catching_cancellation_exception": "catching CancellationException instead of letting it propagate",
    "flowon_main_collect": "using flowOn(Dispatchers.Main) to set the collection dispatcher",
    "flow_in_composable_without_remember": "creating a Flow in a @Composable without remember",
}
_ANTI_CHECKS = {
    "globalscope_usage": _globalscope_usage,
    "collect_in_init_without_scope": _collect_in_init_without_scope,
    "mutable_stateflow_mutable_collections": _mutable_stateflow_mutable_collections,
    "catching_cancellation_exception": _catching_cancellation_exception,
    "flowon_main_collect": _flowon_main_collect,
    "flow_in_composable_without_remember": _flow_in_composable_without_remember,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a coroutines/Flow area.

    Matches keyword signals; defaults to flow_patterns for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_CONCURRENCY: ("structured concurrency", "scope hierarchy", "coroutinescope", "viewmodelscope", "lifecyclescope", "async", "supervisorscope", "scoped launch"),
        AREA_FLOW: ("stateflow", "sharedflow", "flow operator", "combine", "statein", "reactive stream"),
        AREA_DISPATCHERS: ("dispatchers.default", "dispatchers.io", "dispatchers.main", "withcontext"),
        AREA_CANCELLATION: ("cancellation", "ensureactive", "cooperative cancellation", "try/finally", "cleanup"),
        AREA_TESTING: ("testing", "runtest", "turbine", "testdispatcher", "faking flow", "test coroutine"),
    }
    for area in (AREA_CONCURRENCY, AREA_FLOW, AREA_DISPATCHERS,
                 AREA_CANCELLATION, AREA_TESTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FLOW


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_FLOW])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented coroutines/Flow anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def kotlin_coroutines_flows_patterns_structured_concurrency_decision(ok: bool) -> dict:
    """Decide the structured_concurrency decision.

    Grounded in the kotlin_coroutines_flows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"structured_concurrency": bool, "reason": str}``.
    """
    if ok:
        return {"structured_concurrency": True, "reason": "Use structured concurrency with scoped launch/async instead of GlobalScope"}
    return {"structured_concurrency": False, "reason": "the structured_concurrency idiom is not satisfied"}
def kotlin_coroutines_flows_patterns_flow_patterns_decision(ok: bool) -> dict:
    """Decide the flow_patterns decision.

    Grounded in the kotlin_coroutines_flows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"flow_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"flow_patterns": True, "reason": "Model reactive streams with Flow, StateFlow, and SharedFlow and use operators"}
    return {"flow_patterns": False, "reason": "the flow_patterns idiom is not satisfied"}
def kotlin_coroutines_flows_patterns_dispatchers_decision(ok: bool) -> dict:
    """Decide the dispatchers decision.

    Grounded in the kotlin_coroutines_flows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dispatchers": bool, "reason": str}``.
    """
    if ok:
        return {"dispatchers": True, "reason": "Select the dispatcher with withContext for CPU/IO/Main work"}
    return {"dispatchers": False, "reason": "the dispatchers idiom is not satisfied"}
def kotlin_coroutines_flows_patterns_cancellation_decision(ok: bool) -> dict:
    """Decide the cancellation decision.

    Grounded in the kotlin_coroutines_flows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cancellation": bool, "reason": str}``.
    """
    if ok:
        return {"cancellation": True, "reason": "Check ensureActive() in loops and clean up in try/finally"}
    return {"cancellation": False, "reason": "the cancellation idiom is not satisfied"}
def kotlin_coroutines_flows_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the kotlin_coroutines_flows_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Test coroutines and Flows with runTest, Turbine, and TestDispatcher"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def kotlin_coroutines_flows_patterns_anti_globalscope_usage_decision(clean: bool) -> dict:
    """Decide the kotlin_coroutines_flows_patterns anti-globalscope_usage decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using GlobalScope.launch, leaking coroutines without structured cancellation"}
    return {"clean": False, "reason": "anti-pattern present: using GlobalScope.launch, leaking coroutines without structured cancellation"}
def kotlin_coroutines_flows_patterns_anti_collect_in_init_without_scope_decision(clean: bool) -> dict:
    """Decide the kotlin_coroutines_flows_patterns anti-collect_in_init_without_scope decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: collecting a Flow in init {} without a coroutine scope"}
    return {"clean": False, "reason": "anti-pattern present: collecting a Flow in init {} without a coroutine scope"}
def kotlin_coroutines_flows_patterns_anti_mutable_stateflow_mutable_collections_decision(clean: bool) -> dict:
    """Decide the kotlin_coroutines_flows_patterns anti-mutable_stateflow_mutable_collections decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: MutableStateFlow holding a mutable collection instead of immutable copies"}
    return {"clean": False, "reason": "anti-pattern present: MutableStateFlow holding a mutable collection instead of immutable copies"}
def kotlin_coroutines_flows_patterns_anti_catching_cancellation_exception_decision(clean: bool) -> dict:
    """Decide the kotlin_coroutines_flows_patterns anti-catching_cancellation_exception decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: catching CancellationException instead of letting it propagate"}
    return {"clean": False, "reason": "anti-pattern present: catching CancellationException instead of letting it propagate"}
def kotlin_coroutines_flows_patterns_anti_flowon_main_collect_decision(clean: bool) -> dict:
    """Decide the kotlin_coroutines_flows_patterns anti-flowon_main_collect decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using flowOn(Dispatchers.Main) to set the collection dispatcher"}
    return {"clean": False, "reason": "anti-pattern present: using flowOn(Dispatchers.Main) to set the collection dispatcher"}
def kotlin_coroutines_flows_patterns_anti_flow_in_composable_without_remember_decision(clean: bool) -> dict:
    """Decide the kotlin_coroutines_flows_patterns anti-flow_in_composable_without_remember decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: creating a Flow in a @Composable without remember"}
    return {"clean": False, "reason": "anti-pattern present: creating a Flow in a @Composable without remember"}
def kotlin_coroutines_flows_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the kotlin_coroutines_flows_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


@dataclass(frozen=True)
class CoroutineReview:
    """A deterministic coroutines/Flow code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_coroutine_code(code: str) -> CoroutineReview:
    """Review coroutines/Flow code: classify the area, detect
    anti-patterns, recommend a technique."""
    area = classify_pattern_area(code)
    return CoroutineReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: CoroutineReview) -> str:
    """Render the coroutines/Flow code review report."""
    lines = ["# Coroutines & Flow Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
