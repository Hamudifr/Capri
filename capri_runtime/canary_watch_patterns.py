"""Canary Watch patterns core (S661).

Deterministic, stdlib-only model of ECC's `canary-watch` skill: post-deploy canary monitoring that watches status codes, console errors, network health, performance, and static assets against a pre-deploy baseline The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_baseline_compare, silent_console_errors, asset_status_ignored, sse_heartbeat_ignored, perf_regression_ignored, watch_never_stops);
* ``CanaryWatchReview`` / ``review_canary_watch_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STATUS", "AREA_CONSOLE", "AREA_NETWORK", "AREA_PERFORMANCE", "AREA_ASSETS", "AREA_STREAM",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CanaryWatchReview", "review_canary_watch_code", "format_review",
"canary_watch_patterns_http_status_decision", "canary_watch_patterns_console_errors_decision", "canary_watch_patterns_network_health_decision", "canary_watch_patterns_performance_decision", "canary_watch_patterns_static_assets_decision", "canary_watch_patterns_sse_heartbeat_decision", "canary_watch_patterns_anti_no_baseline_compare_decision", "canary_watch_patterns_anti_silent_console_errors_decision", "canary_watch_patterns_anti_asset_status_ignored_decision", "canary_watch_patterns_anti_sse_heartbeat_ignored_decision", "canary_watch_patterns_anti_perf_regression_ignored_decision", "canary_watch_patterns_anti_watch_never_stops_decision", ]

AREA_STATUS = "http_status"
AREA_CONSOLE = "console_errors"
AREA_NETWORK = "network_health"
AREA_PERFORMANCE = "performance"
AREA_ASSETS = "static_assets"
AREA_STREAM = "sse_heartbeat"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATUS: 'HTTP status: watch status codes and error rates against a baseline',
    AREA_CONSOLE: 'Console errors: count and report JavaScript console errors',
    AREA_NETWORK: 'Network health: check API and network failures during the watch',
    AREA_PERFORMANCE: 'Performance: measure LCP, CLS, and latency against thresholds',
    AREA_ASSETS: 'Static assets: verify content and asset loading',
    AREA_STREAM: 'SSE heartbeat: check stream heartbeat latency and disconnects',
}

IDIOMS: Dict[str, str] = {
    AREA_STATUS: 'Compare status codes to the pre-deploy baseline',
    AREA_CONSOLE: 'Count and surface console errors after deploy',
    AREA_NETWORK: 'Check API and network failures in the watch',
    AREA_PERFORMANCE: 'Measure performance against thresholds and baseline',
    AREA_ASSETS: 'Verify content and static assets load correctly',
    AREA_STREAM: 'Watch SSE heartbeats for latency and disconnects',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_baseline_compare': 'Report deploy results without comparing to a baseline',
    'silent_console_errors': 'Ignore console errors during the post-deploy check',
    'asset_status_ignored': 'Ignore static asset failures during the watch',
    'sse_heartbeat_ignored': 'Ignore SSE stream heartbeats during the watch',
    'perf_regression_ignored': 'Ignore performance regressions during the watch',
    'watch_never_stops': 'Run the watch loop without a duration bound',
}

def _check_no_baseline_compare(code: str) -> bool:
    if not re.search(r"deploy\ results\ reported\ without\ comparing\ to\ a\ baseline", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdeploy\ results\ compared\ against\ the\ pre\-deploy\ baseline\b", code, re.IGNORECASE)

def _check_silent_console_errors(code: str) -> bool:
    if not re.search(r"console\ errors\ ignored\ during\ the\ post\-deploy\ check", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconsole\ errors\ counted\ and\ reported\ after\ deploy\b", code, re.IGNORECASE)

def _check_asset_status_ignored(code: str) -> bool:
    if not re.search(r"static\ asset\ failures\ ignored\ during\ the\ watch", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstatic\ asset\ status\ codes\ checked\ during\ the\ watch\b", code, re.IGNORECASE)

def _check_sse_heartbeat_ignored(code: str) -> bool:
    if not re.search(r"sse\ stream\ heartbeats\ ignored\ during\ the\ watch", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsse\ heartbeat\ latency\ checked\ during\ the\ watch\b", code, re.IGNORECASE)

def _check_perf_regression_ignored(code: str) -> bool:
    if not re.search(r"performance\ regressions\ ignored\ during\ the\ watch", code, re.IGNORECASE):
        return False
    return not re.search(r"\blcp\ and\ cls\ regressions\ checked\ against\ thresholds\b", code, re.IGNORECASE)

def _check_watch_never_stops(code: str) -> bool:
    if not re.search(r"the\ watch\ loop\ runs\ without\ a\ duration\ bound", code, re.IGNORECASE):
        return False
    return not re.search(r"\bthe\ watch\ loop\ bounded\ by\ an\ interval\ and\ duration\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_baseline_compare': _check_no_baseline_compare,
    'silent_console_errors': _check_silent_console_errors,
    'asset_status_ignored': _check_asset_status_ignored,
    'sse_heartbeat_ignored': _check_sse_heartbeat_ignored,
    'perf_regression_ignored': _check_perf_regression_ignored,
    'watch_never_stops': _check_watch_never_stops
}

_CLASSIFY_SIGNALS = {
    AREA_STATUS: ['http status codes', 'status codes against'],
    AREA_CONSOLE: ['console errors after', 'count console errors'],
    AREA_NETWORK: ['api and network', 'network failures'],
    AREA_PERFORMANCE: ['lcp and cls', 'against thresholds'],
    AREA_ASSETS: ['content and asset', 'asset loading'],
    AREA_STREAM: ['sse heartbeat', 'heartbeat latency'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STATUS, AREA_CONSOLE, AREA_NETWORK, AREA_PERFORMANCE, AREA_ASSETS, AREA_STREAM):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STATUS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STATUS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def canary_watch_patterns_http_status_decision(ok: bool) -> dict:
    """Decide the http_status decision.

    Grounded in the canary_watch_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"http_status": bool, "reason": str}``.
    """
    if ok:
        return {"http_status": True, "reason": "Compare status codes to the pre-deploy baseline"}
    return {"http_status": False, "reason": "the http_status idiom is not satisfied"}
def canary_watch_patterns_console_errors_decision(ok: bool) -> dict:
    """Decide the console_errors decision.

    Grounded in the canary_watch_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"console_errors": bool, "reason": str}``.
    """
    if ok:
        return {"console_errors": True, "reason": "Count and surface console errors after deploy"}
    return {"console_errors": False, "reason": "the console_errors idiom is not satisfied"}
def canary_watch_patterns_network_health_decision(ok: bool) -> dict:
    """Decide the network_health decision.

    Grounded in the canary_watch_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"network_health": bool, "reason": str}``.
    """
    if ok:
        return {"network_health": True, "reason": "Check API and network failures in the watch"}
    return {"network_health": False, "reason": "the network_health idiom is not satisfied"}
def canary_watch_patterns_performance_decision(ok: bool) -> dict:
    """Decide the performance decision.

    Grounded in the canary_watch_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance": bool, "reason": str}``.
    """
    if ok:
        return {"performance": True, "reason": "Measure performance against thresholds and baseline"}
    return {"performance": False, "reason": "the performance idiom is not satisfied"}
def canary_watch_patterns_static_assets_decision(ok: bool) -> dict:
    """Decide the static_assets decision.

    Grounded in the canary_watch_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"static_assets": bool, "reason": str}``.
    """
    if ok:
        return {"static_assets": True, "reason": "Verify content and static assets load correctly"}
    return {"static_assets": False, "reason": "the static_assets idiom is not satisfied"}
def canary_watch_patterns_sse_heartbeat_decision(ok: bool) -> dict:
    """Decide the sse_heartbeat decision.

    Grounded in the canary_watch_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sse_heartbeat": bool, "reason": str}``.
    """
    if ok:
        return {"sse_heartbeat": True, "reason": "Watch SSE heartbeats for latency and disconnects"}
    return {"sse_heartbeat": False, "reason": "the sse_heartbeat idiom is not satisfied"}
def canary_watch_patterns_anti_no_baseline_compare_decision(clean: bool) -> dict:
    """Decide the canary_watch_patterns anti-no_baseline_compare decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Report deploy results without comparing to a baseline"}
    return {"clean": False, "reason": "anti-pattern present: Report deploy results without comparing to a baseline"}
def canary_watch_patterns_anti_silent_console_errors_decision(clean: bool) -> dict:
    """Decide the canary_watch_patterns anti-silent_console_errors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore console errors during the post-deploy check"}
    return {"clean": False, "reason": "anti-pattern present: Ignore console errors during the post-deploy check"}
def canary_watch_patterns_anti_asset_status_ignored_decision(clean: bool) -> dict:
    """Decide the canary_watch_patterns anti-asset_status_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore static asset failures during the watch"}
    return {"clean": False, "reason": "anti-pattern present: Ignore static asset failures during the watch"}
def canary_watch_patterns_anti_sse_heartbeat_ignored_decision(clean: bool) -> dict:
    """Decide the canary_watch_patterns anti-sse_heartbeat_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore SSE stream heartbeats during the watch"}
    return {"clean": False, "reason": "anti-pattern present: Ignore SSE stream heartbeats during the watch"}
def canary_watch_patterns_anti_perf_regression_ignored_decision(clean: bool) -> dict:
    """Decide the canary_watch_patterns anti-perf_regression_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignore performance regressions during the watch"}
    return {"clean": False, "reason": "anti-pattern present: Ignore performance regressions during the watch"}
def canary_watch_patterns_anti_watch_never_stops_decision(clean: bool) -> dict:
    """Decide the canary_watch_patterns anti-watch_never_stops decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Run the watch loop without a duration bound"}
    return {"clean": False, "reason": "anti-pattern present: Run the watch loop without a duration bound"}


@dataclass(frozen=True)
class CanaryWatchReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_canary_watch_code(code: str) -> CanaryWatchReview:
    area = classify_pattern_area(code)
    return CanaryWatchReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: CanaryWatchReview) -> str:
    lines = ["# Canary Watch Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
