"""Nuxt4 Patterns patterns core (S713).

Deterministic, stdlib-only model of ECC's `nuxt4-patterns` skill: Nuxt 4 app patterns for hydration safety, performance, route rules, lazy loading, and SSR-safe data fetching with useFetch and useAsyncData The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (hydration_mismatch, missing_lazy, unsafe_fetch, client_only_ssr, missing_route_rules, no_bundle_opt);
* ``Nuxt4PatternsReview`` / ``review_nuxt4_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_HYDRATION", "AREA_PERFORMANCE", "AREA_ROUTES", "AREA_LAZY", "AREA_FETCH", "AREA_SSR",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "Nuxt4PatternsReview", "review_nuxt4_patterns_code", "format_review",
"nuxt4_patterns_patterns_hydration_safety_decision", "nuxt4_patterns_patterns_performance_decision", "nuxt4_patterns_patterns_route_rules_decision", "nuxt4_patterns_patterns_lazy_loading_decision", "nuxt4_patterns_patterns_data_fetching_decision", "nuxt4_patterns_patterns_ssr_safety_decision", "nuxt4_patterns_patterns_anti_hydration_mismatch_decision", "nuxt4_patterns_patterns_anti_missing_lazy_decision", "nuxt4_patterns_patterns_anti_unsafe_fetch_decision", "nuxt4_patterns_patterns_anti_client_only_ssr_decision", "nuxt4_patterns_patterns_anti_missing_route_rules_decision", "nuxt4_patterns_patterns_anti_no_bundle_opt_decision", ]

AREA_HYDRATION = "hydration_safety"
AREA_PERFORMANCE = "performance"
AREA_ROUTES = "route_rules"
AREA_LAZY = "lazy_loading"
AREA_FETCH = "data_fetching"
AREA_SSR = "ssr_safety"

PATTERN_AREAS: Dict[str, str] = {
    AREA_HYDRATION: 'Hydration safety: avoiding hydration mismatches and client-server divergence',
    AREA_PERFORMANCE: 'Performance: bundle optimization, lazy loading, and code splitting',
    AREA_ROUTES: 'Route rules: server route rules, proxy, and redirect configuration',
    AREA_LAZY: 'Lazy loading: component and route lazy loading',
    AREA_FETCH: 'Data fetching: useFetch, useAsyncData, and SSR-safe data fetching',
    AREA_SSR: 'SSR safety: SSR-safe patterns and client-only guards',
}

IDIOMS: Dict[str, str] = {
    AREA_HYDRATION: 'Ensure hydration safety with consistent server and client output',
    AREA_PERFORMANCE: 'Optimize performance with lazy loading and code splitting',
    AREA_ROUTES: 'Configure route rules for proxy and redirects',
    AREA_LAZY: 'Use lazy loading for components and routes',
    AREA_FETCH: 'Fetch data SSR-safely with useFetch and useAsyncData',
    AREA_SSR: 'Use SSR-safe patterns and client-only guards',
}

ANTI_PATTERNS: Dict[str, str] = {
    'hydration_mismatch': 'Hydration mismatches between server and client',
    'missing_lazy': 'Missing lazy loading for heavy components',
    'unsafe_fetch': 'Unsafe data fetching causing SSR issues',
    'client_only_ssr': 'Client-only code running during SSR',
    'missing_route_rules': 'Missing route rule configuration',
    'no_bundle_opt': 'No bundle optimization',
}

def _check_hydration_mismatch(code: str) -> bool:
    if not re.search(r"hydration\ mismatches\ between\ server\ and\ client\ output", code, re.IGNORECASE):
        return False
    return not re.search(r"\bserver\ and\ client\ output\ consistent\ for\ hydration\ safety\b", code, re.IGNORECASE)

def _check_missing_lazy(code: str) -> bool:
    if not re.search(r"heavy\ components\ loaded\ eagerly\ without\ lazy\ loading", code, re.IGNORECASE):
        return False
    return not re.search(r"\bheavy\ components\ loaded\ lazily\b", code, re.IGNORECASE)

def _check_unsafe_fetch(code: str) -> bool:
    if not re.search(r"data\ fetched\ unsafely\ causing\ ssr\ issues", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ fetched\ ssr-safely\ with\ usefetch\ and\ useasyncdata\b", code, re.IGNORECASE)

def _check_client_only_ssr(code: str) -> bool:
    if not re.search(r"client-only\ code\ executed\ during\ server-side\ rendering", code, re.IGNORECASE):
        return False
    return not re.search(r"\bclient-only\ code\ guarded\ during\ server-side\ rendering\b", code, re.IGNORECASE)

def _check_missing_route_rules(code: str) -> bool:
    if not re.search(r"route\ rules\ not\ configured\ for\ proxy\ or\ redirects", code, re.IGNORECASE):
        return False
    return not re.search(r"\broute\ rules\ configured\ for\ proxy\ and\ redirects\b", code, re.IGNORECASE)

def _check_no_bundle_opt(code: str) -> bool:
    if not re.search(r"bundle\ unoptimized\ without\ code\ splitting\ or\ lazy\ loading", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbundle\ optimized\ with\ code\ splitting\ and\ lazy\ loading\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'hydration_mismatch': _check_hydration_mismatch,
    'missing_lazy': _check_missing_lazy,
    'unsafe_fetch': _check_unsafe_fetch,
    'client_only_ssr': _check_client_only_ssr,
    'missing_route_rules': _check_missing_route_rules,
    'no_bundle_opt': _check_no_bundle_opt
}

_CLASSIFY_SIGNALS = {
    AREA_HYDRATION: ['hydration safety', 'hydration mismatches', 'client-server divergence'],
    AREA_PERFORMANCE: ['performance', 'bundle optimization', 'code splitting'],
    AREA_ROUTES: ['route rules', 'server route rules', 'proxy', 'redirect configuration'],
    AREA_LAZY: ['lazy loading', 'component lazy loading', 'route lazy loading'],
    AREA_FETCH: ['data fetching', 'usefetch', 'useasyncdata', 'ssr-safe data fetching'],
    AREA_SSR: ['ssr safety', 'ssr-safe patterns', 'client-only guards'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_HYDRATION, AREA_PERFORMANCE, AREA_ROUTES, AREA_LAZY, AREA_FETCH, AREA_SSR):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_HYDRATION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_HYDRATION])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def nuxt4_patterns_patterns_hydration_safety_decision(ok: bool) -> dict:
    """Decide the hydration_safety decision.

    Grounded in the nuxt4_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hydration_safety": bool, "reason": str}``.
    """
    if ok:
        return {"hydration_safety": True, "reason": "Ensure hydration safety with consistent server and client output"}
    return {"hydration_safety": False, "reason": "the hydration_safety idiom is not satisfied"}
def nuxt4_patterns_patterns_performance_decision(ok: bool) -> dict:
    """Decide the performance decision.

    Grounded in the nuxt4_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance": bool, "reason": str}``.
    """
    if ok:
        return {"performance": True, "reason": "Optimize performance with lazy loading and code splitting"}
    return {"performance": False, "reason": "the performance idiom is not satisfied"}
def nuxt4_patterns_patterns_route_rules_decision(ok: bool) -> dict:
    """Decide the route_rules decision.

    Grounded in the nuxt4_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"route_rules": bool, "reason": str}``.
    """
    if ok:
        return {"route_rules": True, "reason": "Configure route rules for proxy and redirects"}
    return {"route_rules": False, "reason": "the route_rules idiom is not satisfied"}
def nuxt4_patterns_patterns_lazy_loading_decision(ok: bool) -> dict:
    """Decide the lazy_loading decision.

    Grounded in the nuxt4_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lazy_loading": bool, "reason": str}``.
    """
    if ok:
        return {"lazy_loading": True, "reason": "Use lazy loading for components and routes"}
    return {"lazy_loading": False, "reason": "the lazy_loading idiom is not satisfied"}
def nuxt4_patterns_patterns_data_fetching_decision(ok: bool) -> dict:
    """Decide the data_fetching decision.

    Grounded in the nuxt4_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_fetching": bool, "reason": str}``.
    """
    if ok:
        return {"data_fetching": True, "reason": "Fetch data SSR-safely with useFetch and useAsyncData"}
    return {"data_fetching": False, "reason": "the data_fetching idiom is not satisfied"}
def nuxt4_patterns_patterns_ssr_safety_decision(ok: bool) -> dict:
    """Decide the ssr_safety decision.

    Grounded in the nuxt4_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ssr_safety": bool, "reason": str}``.
    """
    if ok:
        return {"ssr_safety": True, "reason": "Use SSR-safe patterns and client-only guards"}
    return {"ssr_safety": False, "reason": "the ssr_safety idiom is not satisfied"}
def nuxt4_patterns_patterns_anti_hydration_mismatch_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns_patterns anti-hydration_mismatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hydration mismatches between server and client"}
    return {"clean": False, "reason": "anti-pattern present: Hydration mismatches between server and client"}
def nuxt4_patterns_patterns_anti_missing_lazy_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns_patterns anti-missing_lazy decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing lazy loading for heavy components"}
    return {"clean": False, "reason": "anti-pattern present: Missing lazy loading for heavy components"}
def nuxt4_patterns_patterns_anti_unsafe_fetch_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns_patterns anti-unsafe_fetch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Unsafe data fetching causing SSR issues"}
    return {"clean": False, "reason": "anti-pattern present: Unsafe data fetching causing SSR issues"}
def nuxt4_patterns_patterns_anti_client_only_ssr_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns_patterns anti-client_only_ssr decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Client-only code running during SSR"}
    return {"clean": False, "reason": "anti-pattern present: Client-only code running during SSR"}
def nuxt4_patterns_patterns_anti_missing_route_rules_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns_patterns anti-missing_route_rules decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing route rule configuration"}
    return {"clean": False, "reason": "anti-pattern present: Missing route rule configuration"}
def nuxt4_patterns_patterns_anti_no_bundle_opt_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns_patterns anti-no_bundle_opt decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No bundle optimization"}
    return {"clean": False, "reason": "anti-pattern present: No bundle optimization"}


@dataclass(frozen=True)
class Nuxt4PatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nuxt4_patterns_code(code: str) -> Nuxt4PatternsReview:
    area = classify_pattern_area(code)
    return Nuxt4PatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: Nuxt4PatternsReview) -> str:
    lines = ["# Nuxt4 Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
