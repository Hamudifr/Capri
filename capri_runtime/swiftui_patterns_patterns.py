"""SwiftUI Patterns patterns core (S742).

Deterministic, stdlib-only model of ECC's `swiftui-patterns` skill: SwiftUI patterns for @Observable view models, type-safe navigation, view composition, performance, previews, and environment injection The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (old_wrappers, async_in_body, any_view, index_keys, expensive_body, state_in_child);
* ``SwiftUIPatternsReview`` / ``review_swiftui_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STATE", "AREA_NAVIGATION", "AREA_COMPOSITION", "AREA_PERFORMANCE", "AREA_PREVIEWS", "AREA_ENVIRONMENT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SwiftUIPatternsReview", "review_swiftui_patterns_code", "format_review",
"swiftui_patterns_patterns_state_management_decision", "swiftui_patterns_patterns_navigation_design_decision", "swiftui_patterns_patterns_view_composition_decision", "swiftui_patterns_patterns_performance_optimization_decision", "swiftui_patterns_patterns_preview_patterns_decision", "swiftui_patterns_patterns_environment_injection_decision", "swiftui_patterns_patterns_anti_old_wrappers_decision", "swiftui_patterns_patterns_anti_async_in_body_decision", "swiftui_patterns_patterns_anti_any_view_decision", "swiftui_patterns_patterns_anti_index_keys_decision", "swiftui_patterns_patterns_anti_expensive_body_decision", "swiftui_patterns_patterns_anti_state_in_child_decision", ]

AREA_STATE = "state_management"
AREA_NAVIGATION = "navigation_design"
AREA_COMPOSITION = "view_composition"
AREA_PERFORMANCE = "performance_optimization"
AREA_PREVIEWS = "preview_patterns"
AREA_ENVIRONMENT = "environment_injection"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATE: 'State management: @Observable view models and property wrapper selection',
    AREA_NAVIGATION: 'Navigation design: type-safe NavigationStack paths and deep-link navigation',
    AREA_COMPOSITION: 'View composition: extracting subviews, ViewModifier, and Equatable conformance',
    AREA_PERFORMANCE: 'Performance optimization: lazy containers, stable identifiers, and body efficiency',
    AREA_PREVIEWS: 'Preview patterns: preview providers and fast iteration with previews',
    AREA_ENVIRONMENT: 'Environment injection: @Environment values and dependency propagation',
}

IDIOMS: Dict[str, str] = {
    AREA_STATE: 'Adopt @Observable for new view models and migrate away from ObservableObject',
    AREA_NAVIGATION: 'Use a type-safe NavigationStack with explicit navigation paths',
    AREA_COMPOSITION: 'Extract subviews to limit invalidation and reuse styling with a ViewModifier',
    AREA_PERFORMANCE: 'Use lazy containers for large collections and keep expensive work out of body',
    AREA_PREVIEWS: 'Build fast previews so view changes are iterated without a running app',
    AREA_ENVIRONMENT: 'Propagate dependencies through @Environment instead of passing them down',
}

ANTI_PATTERNS: Dict[str, str] = {
    'old_wrappers': 'ObservableObject used in new code',
    'async_in_body': 'Async work in body or init',
    'any_view': 'AnyView type erasure',
    'index_keys': 'Index used as list key',
    'expensive_body': 'Expensive work in body',
    'state_in_child': 'State owned in a child view',
}

def _check_old_wrappers(code: str) -> bool:
    if not re.search(r"new code using ObservableObject with @Published", code, re.IGNORECASE):
        return False
    return not re.search(r"new code using @Observable view models", code, re.IGNORECASE)

def _check_async_in_body(code: str) -> bool:
    if not re.search(r"async work placed directly in body or init", code, re.IGNORECASE):
        return False
    return not re.search(r"async work placed in a task modifier or load method", code, re.IGNORECASE)

def _check_any_view(code: str) -> bool:
    if not re.search(r"AnyView used to erase view types", code, re.IGNORECASE):
        return False
    return not re.search(r"conditional views built with ViewBuilder or Group", code, re.IGNORECASE)

def _check_index_keys(code: str) -> bool:
    if not re.search(r"list keyed by index instead of a stable identifier", code, re.IGNORECASE):
        return False
    return not re.search(r"list keyed by a stable identifier", code, re.IGNORECASE)

def _check_expensive_body(code: str) -> bool:
    if not re.search(r"expensive computation performed directly inside body", code, re.IGNORECASE):
        return False
    return not re.search(r"expensive computation deferred out of body", code, re.IGNORECASE)

def _check_state_in_child(code: str) -> bool:
    if not re.search(r"view model held as state inside a child view that does not own the data", code, re.IGNORECASE):
        return False
    return not re.search(r"view model passed from the parent that owns the data", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'old_wrappers': _check_old_wrappers,
    'async_in_body': _check_async_in_body,
    'any_view': _check_any_view,
    'index_keys': _check_index_keys,
    'expensive_body': _check_expensive_body,
    'state_in_child': _check_state_in_child
}

_CLASSIFY_SIGNALS = {
    AREA_STATE: ['state management', 'observable view model', 'property wrapper'],
    AREA_NAVIGATION: ['navigation design', 'navigationstack', 'navigation paths'],
    AREA_COMPOSITION: ['view composition', 'viewmodifier', 'equatable conformance'],
    AREA_PERFORMANCE: ['performance optimization', 'lazy containers', 'body efficiency'],
    AREA_PREVIEWS: ['preview patterns', 'preview providers', 'fast iteration'],
    AREA_ENVIRONMENT: ['environment injection', 'environment values', 'dependency propagation'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STATE, AREA_NAVIGATION, AREA_COMPOSITION, AREA_PERFORMANCE, AREA_PREVIEWS, AREA_ENVIRONMENT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STATE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def swiftui_patterns_patterns_state_management_decision(ok: bool) -> dict:
    """Decide the state_management decision.

    Grounded in the swiftui_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_management": bool, "reason": str}``.
    """
    if ok:
        return {"state_management": True, "reason": "Adopt @Observable for new view models and migrate away from ObservableObject"}
    return {"state_management": False, "reason": "the state_management idiom is not satisfied"}
def swiftui_patterns_patterns_navigation_design_decision(ok: bool) -> dict:
    """Decide the navigation_design decision.

    Grounded in the swiftui_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"navigation_design": bool, "reason": str}``.
    """
    if ok:
        return {"navigation_design": True, "reason": "Use a type-safe NavigationStack with explicit navigation paths"}
    return {"navigation_design": False, "reason": "the navigation_design idiom is not satisfied"}
def swiftui_patterns_patterns_view_composition_decision(ok: bool) -> dict:
    """Decide the view_composition decision.

    Grounded in the swiftui_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"view_composition": bool, "reason": str}``.
    """
    if ok:
        return {"view_composition": True, "reason": "Extract subviews to limit invalidation and reuse styling with a ViewModifier"}
    return {"view_composition": False, "reason": "the view_composition idiom is not satisfied"}
def swiftui_patterns_patterns_performance_optimization_decision(ok: bool) -> dict:
    """Decide the performance_optimization decision.

    Grounded in the swiftui_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"performance_optimization": True, "reason": "Use lazy containers for large collections and keep expensive work out of body"}
    return {"performance_optimization": False, "reason": "the performance_optimization idiom is not satisfied"}
def swiftui_patterns_patterns_preview_patterns_decision(ok: bool) -> dict:
    """Decide the preview_patterns decision.

    Grounded in the swiftui_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"preview_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"preview_patterns": True, "reason": "Build fast previews so view changes are iterated without a running app"}
    return {"preview_patterns": False, "reason": "the preview_patterns idiom is not satisfied"}
def swiftui_patterns_patterns_environment_injection_decision(ok: bool) -> dict:
    """Decide the environment_injection decision.

    Grounded in the swiftui_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"environment_injection": bool, "reason": str}``.
    """
    if ok:
        return {"environment_injection": True, "reason": "Propagate dependencies through @Environment instead of passing them down"}
    return {"environment_injection": False, "reason": "the environment_injection idiom is not satisfied"}
def swiftui_patterns_patterns_anti_old_wrappers_decision(clean: bool) -> dict:
    """Decide the swiftui_patterns_patterns anti-old_wrappers decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ObservableObject used in new code"}
    return {"clean": False, "reason": "anti-pattern present: ObservableObject used in new code"}
def swiftui_patterns_patterns_anti_async_in_body_decision(clean: bool) -> dict:
    """Decide the swiftui_patterns_patterns anti-async_in_body decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Async work in body or init"}
    return {"clean": False, "reason": "anti-pattern present: Async work in body or init"}
def swiftui_patterns_patterns_anti_any_view_decision(clean: bool) -> dict:
    """Decide the swiftui_patterns_patterns anti-any_view decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: AnyView type erasure"}
    return {"clean": False, "reason": "anti-pattern present: AnyView type erasure"}
def swiftui_patterns_patterns_anti_index_keys_decision(clean: bool) -> dict:
    """Decide the swiftui_patterns_patterns anti-index_keys decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Index used as list key"}
    return {"clean": False, "reason": "anti-pattern present: Index used as list key"}
def swiftui_patterns_patterns_anti_expensive_body_decision(clean: bool) -> dict:
    """Decide the swiftui_patterns_patterns anti-expensive_body decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Expensive work in body"}
    return {"clean": False, "reason": "anti-pattern present: Expensive work in body"}
def swiftui_patterns_patterns_anti_state_in_child_decision(clean: bool) -> dict:
    """Decide the swiftui_patterns_patterns anti-state_in_child decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: State owned in a child view"}
    return {"clean": False, "reason": "anti-pattern present: State owned in a child view"}


@dataclass(frozen=True)
class SwiftUIPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_swiftui_patterns_code(code: str) -> SwiftUIPatternsReview:
    area = classify_pattern_area(code)
    return SwiftUIPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SwiftUIPatternsReview) -> str:
    lines = ["# SwiftUI Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
