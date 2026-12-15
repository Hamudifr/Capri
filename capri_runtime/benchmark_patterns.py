"""Benchmark patterns core (S481).

Deterministic, stdlib-only model of ECC's `benchmark` skill: measuring
performance baselines and detecting regressions across browser Core Web
Vitals (LCP, INP, CLS, page weight), API endpoint latency percentiles,
and build/test feedback times, with before/after comparison stored in
git-tracked .ecc/benchmarks JSON. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> benchmark mode;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no baseline stored, no before/after, no percentiles,
  no CI gate, no target thresholds, untracked baseline);
* ``BenchmarkReview`` / ``review_benchmark_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PAGE", "AREA_API", "AREA_BUILD", "AREA_COMPARE", "AREA_TARGETS",
    "AREA_CI", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BenchmarkReview", "review_benchmark_code", "format_review",
"benchmark_patterns_page_performance_decision", "benchmark_patterns_api_performance_decision", "benchmark_patterns_build_performance_decision", "benchmark_patterns_before_after_decision", "benchmark_patterns_target_thresholds_decision", "benchmark_patterns_ci_integration_decision", "benchmark_patterns_anti_no_baseline_stored_decision", "benchmark_patterns_anti_no_before_after_decision", "benchmark_patterns_anti_no_percentiles_decision", "benchmark_patterns_anti_no_ci_gate_decision", "benchmark_patterns_anti_no_target_thresholds_decision", "benchmark_patterns_anti_untracked_baseline_decision", ]

AREA_PAGE = "page_performance"
AREA_API = "api_performance"
AREA_BUILD = "build_performance"
AREA_COMPARE = "before_after"
AREA_TARGETS = "target_thresholds"
AREA_CI = "ci_integration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PAGE: "Browser Core Web Vitals and resource sizes",
    AREA_API: "API endpoint latency percentiles and response sizes",
    AREA_BUILD: "Build, HMR, test, typecheck, lint, docker times",
    AREA_COMPARE: "Before/after comparison stored as git-tracked JSON",
    AREA_TARGETS: "Target thresholds for each metric",
    AREA_CI: "CI integration running compare on every PR",
}

IDIOMS: Dict[str, str] = {
    AREA_PAGE: "Measure LCP/CLS/INP/FCP/TTFB and page weight against targets",
    AREA_API: "Hit endpoints 100x and record p50/p95/p99 latency",
    AREA_BUILD: "Measure cold build, HMR, test, typecheck, lint, docker",
    AREA_COMPARE: "Save baseline, compare against it, store JSON in .ecc/benchmarks",
    AREA_TARGETS: "Define target thresholds (LCP < 2.5s, CLS < 0.1, INP < 200ms)",
    AREA_CI: "Run /benchmark compare on every PR",
}


def _no_baseline_stored(code: str) -> bool:
    return bool(re.search(r"(?i)(benchmark|baseline|metric)", code)) and bool(
        re.search(r"(?i)(measure|run|collect)", code)
    ) and not bool(re.search(r"(?i)(baseline|save|\.ecc/benchmarks|store)", code))


def _no_before_after(code: str) -> bool:
    return bool(re.search(r"(?i)(benchmark|compare|performance)", code)) and bool(
        re.search(r"(?i)(before|after|delta|impact)", code)
    ) and not bool(re.search(r"(?i)(compare|baseline|before.?after|delta)", code))


def _no_percentiles(code: str) -> bool:
    return bool(re.search(r"(?i)(api|latency|endpoint|percentile)", code)) and bool(
        re.search(r"(?i)(p50|p95|p99|percentile|latency)", code)
    ) and not bool(re.search(r"(?i)(p50|p95|p99|percentile)", code))


def _no_ci_gate(code: str) -> bool:
    return bool(re.search(r"(?i)(benchmark|compare|regression)", code)) and bool(
        re.search(r"(?i)(pr|pull.?request|ci|gate)", code)
    ) and not bool(re.search(r"(?i)(ci.?gate|on.?every.?pr|compare.*ci|run.*ci)", code))


def _no_target_thresholds(code: str) -> bool:
    return bool(re.search(r"(?i)(metric|vital|latency|target)", code)) and bool(
        re.search(r"(?i)(measure|benchmark|track)", code)
    ) and not bool(re.search(r"(?i)(target|threshold|<\s*[0-9]|limit)", code))


def _untracked_baseline(code: str) -> bool:
    return bool(re.search(r"(?i)(baseline|\.ecc/benchmarks|json)", code)) and bool(
        re.search(r"(?i)(store|save|write)", code)
    ) and not bool(re.search(r"(?i)(git.?tracked|tracked|commit|version)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_baseline_stored": "No baseline saved before measuring",
    "no_before_after": "Performance measured without before/after comparison",
    "no_percentiles": "API latency tracked without percentiles",
    "no_ci_gate": "No CI gate running the benchmark compare",
    "no_target_thresholds": "Metrics measured without target thresholds",
    "untracked_baseline": "Baseline not git-tracked for the team",
}
_ANTI_CHECKS = {
    "no_baseline_stored": _no_baseline_stored,
    "no_before_after": _no_before_after,
    "no_percentiles": _no_percentiles,
    "no_ci_gate": _no_ci_gate,
    "no_target_thresholds": _no_target_thresholds,
    "untracked_baseline": _untracked_baseline,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PAGE: ("page performance", "core web vitals", "lcp", "cls", "inp"),
        AREA_API: ("api performance", "latency", "endpoint", "percentile"),
        AREA_BUILD: ("build performance", "hmr", "build time", "typecheck"),
        AREA_COMPARE: ("before/after", "before after", "comparison", "delta", "baseline"),
        AREA_TARGETS: ("target", "threshold", "limit"),
        AREA_CI: ("ci", "pr", "gate", "integration"),
    }
    for area in (AREA_PAGE, AREA_API, AREA_BUILD, AREA_COMPARE, AREA_TARGETS, AREA_CI):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PAGE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PAGE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def benchmark_patterns_page_performance_decision(ok: bool) -> dict:
    """Decide the page_performance decision.

    Grounded in the benchmark_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"page_performance": bool, "reason": str}``.
    """
    if ok:
        return {"page_performance": True, "reason": "Measure LCP/CLS/INP/FCP/TTFB and page weight against targets"}
    return {"page_performance": False, "reason": "the page_performance idiom is not satisfied"}
def benchmark_patterns_api_performance_decision(ok: bool) -> dict:
    """Decide the api_performance decision.

    Grounded in the benchmark_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"api_performance": bool, "reason": str}``.
    """
    if ok:
        return {"api_performance": True, "reason": "Hit endpoints 100x and record p50/p95/p99 latency"}
    return {"api_performance": False, "reason": "the api_performance idiom is not satisfied"}
def benchmark_patterns_build_performance_decision(ok: bool) -> dict:
    """Decide the build_performance decision.

    Grounded in the benchmark_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"build_performance": bool, "reason": str}``.
    """
    if ok:
        return {"build_performance": True, "reason": "Measure cold build, HMR, test, typecheck, lint, docker"}
    return {"build_performance": False, "reason": "the build_performance idiom is not satisfied"}
def benchmark_patterns_before_after_decision(ok: bool) -> dict:
    """Decide the before_after decision.

    Grounded in the benchmark_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"before_after": bool, "reason": str}``.
    """
    if ok:
        return {"before_after": True, "reason": "Save baseline, compare against it, store JSON in .ecc/benchmarks"}
    return {"before_after": False, "reason": "the before_after idiom is not satisfied"}
def benchmark_patterns_target_thresholds_decision(ok: bool) -> dict:
    """Decide the target_thresholds decision.

    Grounded in the benchmark_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"target_thresholds": bool, "reason": str}``.
    """
    if ok:
        return {"target_thresholds": True, "reason": "Define target thresholds (LCP < 2.5s, CLS < 0.1, INP < 200ms)"}
    return {"target_thresholds": False, "reason": "the target_thresholds idiom is not satisfied"}
def benchmark_patterns_ci_integration_decision(ok: bool) -> dict:
    """Decide the ci_integration decision.

    Grounded in the benchmark_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ci_integration": bool, "reason": str}``.
    """
    if ok:
        return {"ci_integration": True, "reason": "Run /benchmark compare on every PR"}
    return {"ci_integration": False, "reason": "the ci_integration idiom is not satisfied"}
def benchmark_patterns_anti_no_baseline_stored_decision(clean: bool) -> dict:
    """Decide the benchmark_patterns anti-no_baseline_stored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No baseline saved before measuring"}
    return {"clean": False, "reason": "anti-pattern present: No baseline saved before measuring"}
def benchmark_patterns_anti_no_before_after_decision(clean: bool) -> dict:
    """Decide the benchmark_patterns anti-no_before_after decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Performance measured without before/after comparison"}
    return {"clean": False, "reason": "anti-pattern present: Performance measured without before/after comparison"}
def benchmark_patterns_anti_no_percentiles_decision(clean: bool) -> dict:
    """Decide the benchmark_patterns anti-no_percentiles decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: API latency tracked without percentiles"}
    return {"clean": False, "reason": "anti-pattern present: API latency tracked without percentiles"}
def benchmark_patterns_anti_no_ci_gate_decision(clean: bool) -> dict:
    """Decide the benchmark_patterns anti-no_ci_gate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No CI gate running the benchmark compare"}
    return {"clean": False, "reason": "anti-pattern present: No CI gate running the benchmark compare"}
def benchmark_patterns_anti_no_target_thresholds_decision(clean: bool) -> dict:
    """Decide the benchmark_patterns anti-no_target_thresholds decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Metrics measured without target thresholds"}
    return {"clean": False, "reason": "anti-pattern present: Metrics measured without target thresholds"}
def benchmark_patterns_anti_untracked_baseline_decision(clean: bool) -> dict:
    """Decide the benchmark_patterns anti-untracked_baseline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Baseline not git-tracked for the team"}
    return {"clean": False, "reason": "anti-pattern present: Baseline not git-tracked for the team"}


@dataclass(frozen=True)
class BenchmarkReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_benchmark_code(code: str) -> BenchmarkReview:
    area = classify_pattern_area(code)
    return BenchmarkReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BenchmarkReview) -> str:
    lines = ["# Benchmark Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
