"""Nuxt 4 app patterns core (S423).

Deterministic, stdlib-only model of ECC's `nuxt4-patterns` skill: Nuxt 4
patterns for hydration safety, performance, route rules, lazy loading,
and SSR-safe data fetching with useFetch and useAsyncData. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern belongs to (hydration safety, data fetching, route
  rules, lazy loading/performance, review checklist);
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for
  an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (non-deterministic SSR render, route.fullPath driving
  SSR markup, ssr:false as a default mismatch fix, top-level $fetch
  instead of useFetch/useAsyncData, missing stable key on
  useAsyncData, side effects in useAsyncData handlers);
* ``Nuxt4Review`` / ``review_nuxt4_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Nuxt runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_HYDRATION", "AREA_DATA_FETCHING", "AREA_ROUTE_RULES",
    "AREA_LAZY_LOADING", "AREA_REVIEW", "PATTERN_AREAS", "IDIOMS",
    "ANTI_PATTERNS", "classify_pattern_area", "select_idiom",
    "detect_anti_pattern", "Nuxt4Review", "review_nuxt4_code",
    "format_review",
"nuxt4_patterns_hydration_safety_decision", "nuxt4_patterns_data_fetching_decision", "nuxt4_patterns_route_rules_decision", "nuxt4_patterns_lazy_loading_decision", "nuxt4_patterns_review_checklist_decision", "nuxt4_patterns_anti_non_deterministic_ssr_decision", "nuxt4_patterns_anti_browser_api_in_ssr_decision", "nuxt4_patterns_anti_fullpath_drives_ssr_markup_decision", "nuxt4_patterns_anti_ssr_false_default_fix_decision", "nuxt4_patterns_anti_top_level_fetch_instead_of_usefetch_decision", "nuxt4_patterns_anti_missing_stable_key_decision", "nuxt4_patterns_anti_side_effects_in_handler_decision", ]

AREA_HYDRATION = "hydration_safety"
AREA_DATA_FETCHING = "data_fetching"
AREA_ROUTE_RULES = "route_rules"
AREA_LAZY_LOADING = "lazy_loading"
AREA_REVIEW = "review_checklist"

PATTERN_AREAS: Dict[str, str] = {
    AREA_HYDRATION: "keep the first SSR render and hydrated client render identical",
    AREA_DATA_FETCHING: "useFetch/useAsyncData/$fetch for SSR-safe data fetching",
    AREA_ROUTE_RULES: "routeRules for rendering and caching strategy per route group",
    AREA_LAZY_LOADING: "lazy-load and lazy-hydrate non-critical UI",
    AREA_REVIEW: "review checklist for SSR/hydration correctness",
}

IDIOMS: Dict[str, str] = {
    AREA_HYDRATION: "Keep the first render deterministic; move browser-only logic behind onMounted or ClientOnly",
    AREA_DATA_FETCHING: "Prefer await useFetch() for SSR-safe reads; use useAsyncData for custom keys or composed sources",
    AREA_ROUTE_RULES: "Pick per-route-group rendering and caching strategies in nuxt.config routeRules",
    AREA_LAZY_LOADING: "Use the Lazy prefix and lazy hydration for non-critical components",
    AREA_REVIEW: "Check first SSR render, page data fetching, lazy loading, and route rules",
}


def _non_deterministic_ssr(code: str) -> bool:
    if not re.search(r"(?i)ssr|hydrat|server|template", code):
        return False
    return bool(re.search(r"\bDate\.now\s*\(", code)) or bool(
        re.search(r"\bMath\.random\s*\(", code)
    )


def _browser_api_in_ssr(code: str) -> bool:
    return bool(re.search(r"\b(localStorage|window\.|document\.|navigator\.)\b", code)) and bool(
        re.search(r"(?i)ssr|hydrat|server|template", code)
    )


def _fullpath_drives_ssr_markup(code: str) -> bool:
    return bool(re.search(r"\broute\.fullPath\b", code)) and bool(
        re.search(r"(?i)ssr|hydrat|server|render", code)
    ) and not bool(re.search(r"(?i)(onMounted|client-only|import\.meta\.client)", code))


def _ssr_false_default_fix(code: str) -> bool:
    return bool(re.search(r"(?i)ssr\s*:\s*false", code)) and bool(
        re.search(r"(?i)(mismatch|fix|default|hydration)", code)
    )


def _top_level_fetch_instead_of_usefetch(code: str) -> bool:
    return bool(re.search(r"(?<!await\s)(?<!use)\$fetch\s*\(", code)) and bool(
        re.search(r"(?i)(page|top-level|data)", code)
    ) and not bool(re.search(r"(?i)useFetch|useAsyncData", code))


def _missing_stable_key(code: str) -> bool:
    # useAsyncData present but its first argument is not a string key.
    if not re.search(r"(?i)\buseAsyncData\s*\(", code):
        return False
    return not bool(re.search(r"useAsyncData\s*\(\s*[\"']", code))


def _side_effects_in_handler(code: str) -> bool:
    if not re.search(r"(?i)\buseAsyncData\s*\(", code):
        return False
    for m in re.finditer(r"useAsyncData\s*\(", code):
        rest = code[m.end():]
        block = re.search(r"=>\s*\{([^{}]*)\}", rest)
        if block and re.search(r"console\.|localStorage|window\.|\.mutate\b", block.group(1)):
            return True
    return False


ANTI_PATTERNS: Dict[str, str] = {
    "non_deterministic_ssr": "Date.now()/Math.random() or browser-only state in SSR-rendered markup",
    "browser_api_in_ssr": "browser-only APIs (localStorage/window/document) driving SSR render",
    "fullpath_drives_ssr_markup": "route.fullPath driving SSR-rendered markup",
    "ssr_false_default_fix": "ssr: false used as a default fix for hydration mismatches",
    "top_level_fetch_instead_of_usefetch": "top-level $fetch used instead of useFetch/useAsyncData",
    "missing_stable_key": "useAsyncData without a stable key for cache reuse",
    "side_effects_in_handler": "side effects in a useAsyncData/useFetch handler",
}
_ANTI_CHECKS = {
    "non_deterministic_ssr": _non_deterministic_ssr,
    "browser_api_in_ssr": _browser_api_in_ssr,
    "fullpath_drives_ssr_markup": _fullpath_drives_ssr_markup,
    "ssr_false_default_fix": _ssr_false_default_fix,
    "top_level_fetch_instead_of_usefetch": _top_level_fetch_instead_of_usefetch,
    "missing_stable_key": _missing_stable_key,
    "side_effects_in_handler": _side_effects_in_handler,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Nuxt 4 pattern area.

    Matches keyword signals; defaults to hydration_safety for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_HYDRATION: ("hydration mismatch", "hydration safety", "first render", "deterministic render", "client-only"),
        AREA_DATA_FETCHING: ("data fetching", "usefetch", "useasyncdata", "$fetch", "ssr-safe data", "payload"),
        AREA_ROUTE_RULES: ("route rules", "routerules", "prerender", "swr", "isr", "nuxt.config"),
        AREA_LAZY_LOADING: ("lazy loading", "lazy hydration", "lazy-load", "lazyload", "code-split", "lazy-hydrate"),
        AREA_REVIEW: ("review checklist", "review", "audit", "checklist"),
    }
    for area in (AREA_HYDRATION, AREA_DATA_FETCHING, AREA_ROUTE_RULES,
                 AREA_LAZY_LOADING, AREA_REVIEW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_HYDRATION


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_HYDRATION])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Nuxt 4 anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def nuxt4_patterns_hydration_safety_decision(ok: bool) -> dict:
    """Decide the hydration_safety decision.

    Grounded in the nuxt4_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hydration_safety": bool, "reason": str}``.
    """
    if ok:
        return {"hydration_safety": True, "reason": "Keep the first render deterministic; move browser-only logic behind onMounted or ClientOnly"}
    return {"hydration_safety": False, "reason": "the hydration_safety idiom is not satisfied"}
def nuxt4_patterns_data_fetching_decision(ok: bool) -> dict:
    """Decide the data_fetching decision.

    Grounded in the nuxt4_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"data_fetching": bool, "reason": str}``.
    """
    if ok:
        return {"data_fetching": True, "reason": "Prefer await useFetch() for SSR-safe reads; use useAsyncData for custom keys or composed sources"}
    return {"data_fetching": False, "reason": "the data_fetching idiom is not satisfied"}
def nuxt4_patterns_route_rules_decision(ok: bool) -> dict:
    """Decide the route_rules decision.

    Grounded in the nuxt4_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"route_rules": bool, "reason": str}``.
    """
    if ok:
        return {"route_rules": True, "reason": "Pick per-route-group rendering and caching strategies in nuxt.config routeRules"}
    return {"route_rules": False, "reason": "the route_rules idiom is not satisfied"}
def nuxt4_patterns_lazy_loading_decision(ok: bool) -> dict:
    """Decide the lazy_loading decision.

    Grounded in the nuxt4_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lazy_loading": bool, "reason": str}``.
    """
    if ok:
        return {"lazy_loading": True, "reason": "Use the Lazy prefix and lazy hydration for non-critical components"}
    return {"lazy_loading": False, "reason": "the lazy_loading idiom is not satisfied"}
def nuxt4_patterns_review_checklist_decision(ok: bool) -> dict:
    """Decide the review_checklist decision.

    Grounded in the nuxt4_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"review_checklist": bool, "reason": str}``.
    """
    if ok:
        return {"review_checklist": True, "reason": "Check first SSR render, page data fetching, lazy loading, and route rules"}
    return {"review_checklist": False, "reason": "the review_checklist idiom is not satisfied"}
def nuxt4_patterns_anti_non_deterministic_ssr_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-non_deterministic_ssr decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Date.now()/Math.random() or browser-only state in SSR-rendered markup"}
    return {"clean": False, "reason": "anti-pattern present: Date.now()/Math.random() or browser-only state in SSR-rendered markup"}
def nuxt4_patterns_anti_browser_api_in_ssr_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-browser_api_in_ssr decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: browser-only APIs (localStorage/window/document) driving SSR render"}
    return {"clean": False, "reason": "anti-pattern present: browser-only APIs (localStorage/window/document) driving SSR render"}
def nuxt4_patterns_anti_fullpath_drives_ssr_markup_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-fullpath_drives_ssr_markup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: route.fullPath driving SSR-rendered markup"}
    return {"clean": False, "reason": "anti-pattern present: route.fullPath driving SSR-rendered markup"}
def nuxt4_patterns_anti_ssr_false_default_fix_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-ssr_false_default_fix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ssr: false used as a default fix for hydration mismatches"}
    return {"clean": False, "reason": "anti-pattern present: ssr: false used as a default fix for hydration mismatches"}
def nuxt4_patterns_anti_top_level_fetch_instead_of_usefetch_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-top_level_fetch_instead_of_usefetch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: top-level $fetch used instead of useFetch/useAsyncData"}
    return {"clean": False, "reason": "anti-pattern present: top-level $fetch used instead of useFetch/useAsyncData"}
def nuxt4_patterns_anti_missing_stable_key_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-missing_stable_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: useAsyncData without a stable key for cache reuse"}
    return {"clean": False, "reason": "anti-pattern present: useAsyncData without a stable key for cache reuse"}
def nuxt4_patterns_anti_side_effects_in_handler_decision(clean: bool) -> dict:
    """Decide the nuxt4_patterns anti-side_effects_in_handler decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: side effects in a useAsyncData/useFetch handler"}
    return {"clean": False, "reason": "anti-pattern present: side effects in a useAsyncData/useFetch handler"}


@dataclass(frozen=True)
class Nuxt4Review:
    """A deterministic Nuxt 4 code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nuxt4_code(code: str) -> Nuxt4Review:
    """Review Nuxt 4 code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return Nuxt4Review(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: Nuxt4Review) -> str:
    """Render the Nuxt 4 code review report."""
    lines = ["# Nuxt 4 Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
