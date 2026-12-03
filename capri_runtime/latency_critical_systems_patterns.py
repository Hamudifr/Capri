"""Latency-Critical Systems patterns core (S702).

Deterministic, stdlib-only model of ECC's `latency-critical-systems` skill: Optimizing and verifying latency-sensitive systems by tracking p50/p95/p99 latency, freshness age, queue depth, hot paths, and live readbacks The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (avg_only_metrics, no_hotpath_map, unbounded_queues, stale_cache, no_readback, guess_profiling);
* ``LatencyCriticalSystemsReview`` / ``review_latency_critical_systems_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_METRICS", "AREA_HOTPATH", "AREA_QUEUES", "AREA_CACHES", "AREA_READBACK", "AREA_PROFILING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "LatencyCriticalSystemsReview", "review_latency_critical_systems_code", "format_review",
]

AREA_METRICS = "latency_metrics"
AREA_HOTPATH = "hot_path_mapping"
AREA_QUEUES = "queue_depth"
AREA_CACHES = "cache_strategy"
AREA_READBACK = "live_readbacks"
AREA_PROFILING = "profiling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_METRICS: 'Latency metrics: p50, p95, p99, throughput, and freshness age',
    AREA_HOTPATH: 'Hot path mapping: identifying and optimizing critical code paths',
    AREA_QUEUES: 'Queue depth: monitoring backlog, consumer lag, and throughput',
    AREA_CACHES: 'Cache strategy: cache hit ratios, freshness, and invalidation',
    AREA_READBACK: 'Live readbacks: verifying latency claims with real traffic',
    AREA_PROFILING: 'Profiling: CPU, memory, and I/O bottlenecks in hot paths',
}

IDIOMS: Dict[str, str] = {
    AREA_METRICS: 'Track p50, p95, p99 latency and freshness age',
    AREA_HOTPATH: 'Map and optimize hot paths first',
    AREA_QUEUES: 'Monitor queue depth and consumer lag',
    AREA_CACHES: 'Optimize cache hit ratios and freshness',
    AREA_READBACK: 'Verify latency claims with live readbacks',
    AREA_PROFILING: 'Profile CPU, memory, and I/O bottlenecks',
}

ANTI_PATTERNS: Dict[str, str] = {
    'avg_only_metrics': 'Track only average latency',
    'no_hotpath_map': 'Optimize without hot path mapping',
    'unbounded_queues': 'Unbounded queue growth',
    'stale_cache': 'Serving stale cache data',
    'no_readback': 'Latency claims without live verification',
    'guess_profiling': 'Profiling by guessing instead of measuring',
}

def _check_avg_only_metrics(code: str) -> bool:
    if not re.search(r"latency\ tracked\ using\ only\ average\ metrics", code, re.IGNORECASE):
        return False
    return not re.search(r"\blatency\ tracked\ with\ p50\ p95\ p99\ distributions\b", code, re.IGNORECASE)

def _check_no_hotpath_map(code: str) -> bool:
    if not re.search(r"optimization\ performed\ without\ hot\ path\ mapping", code, re.IGNORECASE):
        return False
    return not re.search(r"\bhot\ paths\ mapped\ and\ prioritized\ for\ optimization\b", code, re.IGNORECASE)

def _check_unbounded_queues(code: str) -> bool:
    if not re.search(r"queues\ growing\ without\ depth\ monitoring\ or\ bounds", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueue\ depth\ monitored\ with\ bounded\ backlogs\b", code, re.IGNORECASE)

def _check_stale_cache(code: str) -> bool:
    if not re.search(r"stale\ cache\ data\ served\ without\ freshness\ checks", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcache\ freshness\ checked\ with\ age\ tracking\b", code, re.IGNORECASE)

def _check_no_readback(code: str) -> bool:
    if not re.search(r"latency\ claims\ made\ without\ live\ readback\ verification", code, re.IGNORECASE):
        return False
    return not re.search(r"\blatency\ verified\ with\ live\ readbacks\ on\ real\ traffic\b", code, re.IGNORECASE)

def _check_guess_profiling(code: str) -> bool:
    if not re.search(r"bottlenecks\ identified\ by\ guessing\ instead\ of\ profiling", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbottlenecks\ identified\ through\ actual\ profiling\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'avg_only_metrics': _check_avg_only_metrics,
    'no_hotpath_map': _check_no_hotpath_map,
    'unbounded_queues': _check_unbounded_queues,
    'stale_cache': _check_stale_cache,
    'no_readback': _check_no_readback,
    'guess_profiling': _check_guess_profiling
}

_CLASSIFY_SIGNALS = {
    AREA_METRICS: ['latency metrics', 'p50 p95 p99', 'freshness age'],
    AREA_HOTPATH: ['hot path mapping', 'critical code paths', 'hot paths'],
    AREA_QUEUES: ['queue depth', 'backlog', 'consumer lag', 'throughput'],
    AREA_CACHES: ['cache strategy', 'hit ratios', 'freshness', 'invalidation'],
    AREA_READBACK: ['live readbacks', 'latency claims', 'real traffic', 'verification'],
    AREA_PROFILING: ['profiling', 'cpu', 'memory', 'io bottlenecks'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_METRICS, AREA_HOTPATH, AREA_QUEUES, AREA_CACHES, AREA_READBACK, AREA_PROFILING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_METRICS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_METRICS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class LatencyCriticalSystemsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_latency_critical_systems_code(code: str) -> LatencyCriticalSystemsReview:
    area = classify_pattern_area(code)
    return LatencyCriticalSystemsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: LatencyCriticalSystemsReview) -> str:
    lines = ["# Latency-Critical Systems Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
