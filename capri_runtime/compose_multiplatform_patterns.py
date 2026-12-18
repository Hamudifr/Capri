"""Compose Multiplatform / Jetpack Compose patterns core (S415).

Deterministic, stdlib-only model of ECC's `compose-multiplatform-patterns`
skill: Compose Multiplatform and Jetpack Compose patterns for KMP
projects covering state management, navigation, composable design,
platform-specific UI, performance, and theming. The skill ships Kotlin
examples; the adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (mutableStateOf in a ViewModel, NavController passed
  into a composable, heavy computation inside a composable,
  LaunchedEffect(Unit) as a ViewModel-init substitute, unstable object
  instances in composable parameters);
* ``ComposeReview`` / ``review_compose_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Compose runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STATE", "AREA_NAVIGATION", "AREA_COMPOSABLE_DESIGN",
    "AREA_PLATFORM", "AREA_PERFORMANCE", "AREA_THEMING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ComposeReview", "review_compose_code", "format_review",
"compose_multiplatform_patterns_state_management_decision", "compose_multiplatform_patterns_navigation_decision", "compose_multiplatform_patterns_composable_design_decision", "compose_multiplatform_patterns_platform_specific_ui_decision", "compose_multiplatform_patterns_performance_decision", "compose_multiplatform_patterns_theming_decision", "compose_multiplatform_patterns_anti_mutable_state_in_viewmodel_decision", "compose_multiplatform_patterns_anti_navcontroller_passed_into_composable_decision", "compose_multiplatform_patterns_anti_heavy_computation_in_composable_decision", "compose_multiplatform_patterns_anti_launchedeffect_unit_substitute_decision", "compose_multiplatform_patterns_anti_unstable_objects_in_parameters_decision", "compose_multiplatform_patterns_area_classify_decision", ]

AREA_STATE = "state_management"
AREA_NAVIGATION = "navigation"
AREA_COMPOSABLE_DESIGN = "composable_design"
AREA_PLATFORM = "platform_specific_ui"
AREA_PERFORMANCE = "performance"
AREA_THEMING = "theming"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATE: "ViewModel + single state object, StateFlow, event sinks",
    AREA_NAVIGATION: "type-safe navigation, NavHost, routes, dialogs/bottom sheets",
    AREA_COMPOSABLE_DESIGN: "slot-based APIs, modifier ordering, reusable composables",
    AREA_PLATFORM: "expect/actual platform composables, platform-specific UI",
    AREA_PERFORMANCE: "stable types, key() and lazy lists, derivedStateOf, allocation avoidance",
    AREA_THEMING: "Material 3 dynamic theming, color schemes",
}

IDIOMS: Dict[str, str] = {
    AREA_STATE: "Expose a single data-class state as StateFlow and collect with collectAsStateWithLifecycle",
    AREA_NAVIGATION: "Define @Serializable routes and drive navigation via NavHost and callbacks",
    AREA_COMPOSABLE_DESIGN: "Design composables with slot parameters and order modifiers layout-first",
    AREA_PLATFORM: "Use expect/actual composables for platform-specific UI",
    AREA_PERFORMANCE: "Mark stable types, key lazy items, and defer reads with derivedStateOf",
    AREA_THEMING: "Provide a MaterialTheme with dynamic or static color schemes",
}


def _mutable_state_in_viewmodel(code: str) -> bool:
    return bool(re.search(r"\bclass\s+\w+\s*:\s*ViewModel", code)) and bool(
        re.search(r"\bmutableStateOf\s*\(", code)
    ) and not bool(re.search(r"\bMutableStateFlow\b|\bStateFlow\b|asStateFlow", code))


def _navcontroller_in_composable(code: str) -> bool:
    # Anti-pattern: a composable declares a NavController parameter instead of
    # receiving navigation through callback lambdas.
    return bool(re.search(r"@Composable\s+fun\s+\w+\s*\([^)]*\bNavController\b", code, re.IGNORECASE))


def _heavy_computation_in_composable(code: str) -> bool:
    return bool(re.search(r"@Composable", code, re.IGNORECASE)) and bool(
        re.search(r"\.(filter|map|forEach|fold|reduce)\b\s*[({]", code)
    ) and not bool(re.search(r"\bremember\s*[({]|viewModel|ViewModel|derivedStateOf", code))


def _launchedeffect_unit_substitute(code: str) -> bool:
    return bool(re.search(r"LaunchedEffect\s*\(\s*Unit\s*\)", code)) and not bool(
        re.search(r"\bViewModel\b|viewModelScope|init\s*\{", code)
    )


def _unstable_objects_in_parameters(code: str) -> bool:
    if not re.search(r"@Composable", code, re.IGNORECASE):
        return False
    if re.search(r"@Immutable|@Stable|remember\s*\(|key\s*\(", code):
        return False
    return bool(re.search(r"=\s*(listOf|mutableListOf|arrayOf|setOf|mapOf|object)\b", code))


ANTI_PATTERNS: Dict[str, str] = {
    "mutable_state_in_viewmodel": "mutableStateOf used in a ViewModel instead of StateFlow with collectAsStateWithLifecycle",
    "navcontroller_passed_into_composable": "NavController passed deep into a composable instead of callback lambdas",
    "heavy_computation_in_composable": "heavy computation inside a @Composable function",
    "launchedeffect_unit_substitute": "LaunchedEffect(Unit) used as a substitute for ViewModel init",
    "unstable_objects_in_parameters": "new object instances passed to composable parameters, causing recomposition",
}
_ANTI_CHECKS = {
    "mutable_state_in_viewmodel": _mutable_state_in_viewmodel,
    "navcontroller_passed_into_composable": _navcontroller_in_composable,
    "heavy_computation_in_composable": _heavy_computation_in_composable,
    "launchedeffect_unit_substitute": _launchedeffect_unit_substitute,
    "unstable_objects_in_parameters": _unstable_objects_in_parameters,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Compose pattern area.

    Matches keyword signals; defaults to state_management for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STATE: ("state management", "stateflow", "single state object", "viewmodel", "event sink", "mutablestateflow", "collectasstatewithlifecycle"),
        AREA_NAVIGATION: ("navigation", "navhost", "route", "composable route", "navcontroller", "dialog route", "bottom sheet"),
        AREA_COMPOSABLE_DESIGN: ("composable design", "slot-based", "slot api", "modifier ordering", "modifier", "reusable composable"),
        AREA_PLATFORM: ("platform-specific ui", "platform ui", "expect/actual", "expect actual", "platform composable", "platformstatusbar"),
        AREA_PERFORMANCE: ("performance", "recomposition", "stable types", "stable type", "key()", "lazy list", "derivedstateof", "skippable recomposition"),
        AREA_THEMING: ("theming", "dynamic theming", "dynamic color", "color scheme", "material 3", "materialtheme"),
    }
    for area in (AREA_STATE, AREA_NAVIGATION, AREA_COMPOSABLE_DESIGN,
                 AREA_PLATFORM, AREA_PERFORMANCE, AREA_THEMING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_STATE


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_STATE])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Compose anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def compose_multiplatform_patterns_state_management_decision(ok: bool) -> dict:
    """Decide the state_management decision.

    Grounded in the compose_multiplatform_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_management": bool, "reason": str}``.
    """
    if ok:
        return {"state_management": True, "reason": "Expose a single data-class state as StateFlow and collect with collectAsStateWithLifecycle"}
    return {"state_management": False, "reason": "the state_management idiom is not satisfied"}
def compose_multiplatform_patterns_navigation_decision(ok: bool) -> dict:
    """Decide the navigation decision.

    Grounded in the compose_multiplatform_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"navigation": bool, "reason": str}``.
    """
    if ok:
        return {"navigation": True, "reason": "Define @Serializable routes and drive navigation via NavHost and callbacks"}
    return {"navigation": False, "reason": "the navigation idiom is not satisfied"}
def compose_multiplatform_patterns_composable_design_decision(ok: bool) -> dict:
    """Decide the composable_design decision.

    Grounded in the compose_multiplatform_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"composable_design": bool, "reason": str}``.
    """
    if ok:
        return {"composable_design": True, "reason": "Design composables with slot parameters and order modifiers layout-first"}
    return {"composable_design": False, "reason": "the composable_design idiom is not satisfied"}
def compose_multiplatform_patterns_platform_specific_ui_decision(ok: bool) -> dict:
    """Decide the platform_specific_ui decision.

    Grounded in the compose_multiplatform_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"platform_specific_ui": bool, "reason": str}``.
    """
    if ok:
        return {"platform_specific_ui": True, "reason": "Use expect/actual composables for platform-specific UI"}
    return {"platform_specific_ui": False, "reason": "the platform_specific_ui idiom is not satisfied"}
def compose_multiplatform_patterns_performance_decision(ok: bool) -> dict:
    """Decide the performance decision.

    Grounded in the compose_multiplatform_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"performance": bool, "reason": str}``.
    """
    if ok:
        return {"performance": True, "reason": "Mark stable types, key lazy items, and defer reads with derivedStateOf"}
    return {"performance": False, "reason": "the performance idiom is not satisfied"}
def compose_multiplatform_patterns_theming_decision(ok: bool) -> dict:
    """Decide the theming decision.

    Grounded in the compose_multiplatform_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"theming": bool, "reason": str}``.
    """
    if ok:
        return {"theming": True, "reason": "Provide a MaterialTheme with dynamic or static color schemes"}
    return {"theming": False, "reason": "the theming idiom is not satisfied"}
def compose_multiplatform_patterns_anti_mutable_state_in_viewmodel_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns anti-mutable_state_in_viewmodel decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mutableStateOf used in a ViewModel instead of StateFlow with collectAsStateWithLifecycle"}
    return {"clean": False, "reason": "anti-pattern present: mutableStateOf used in a ViewModel instead of StateFlow with collectAsStateWithLifecycle"}
def compose_multiplatform_patterns_anti_navcontroller_passed_into_composable_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns anti-navcontroller_passed_into_composable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: NavController passed deep into a composable instead of callback lambdas"}
    return {"clean": False, "reason": "anti-pattern present: NavController passed deep into a composable instead of callback lambdas"}
def compose_multiplatform_patterns_anti_heavy_computation_in_composable_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns anti-heavy_computation_in_composable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: heavy computation inside a @Composable function"}
    return {"clean": False, "reason": "anti-pattern present: heavy computation inside a @Composable function"}
def compose_multiplatform_patterns_anti_launchedeffect_unit_substitute_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns anti-launchedeffect_unit_substitute decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: LaunchedEffect(Unit) used as a substitute for ViewModel init"}
    return {"clean": False, "reason": "anti-pattern present: LaunchedEffect(Unit) used as a substitute for ViewModel init"}
def compose_multiplatform_patterns_anti_unstable_objects_in_parameters_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns anti-unstable_objects_in_parameters decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: new object instances passed to composable parameters, causing recomposition"}
    return {"clean": False, "reason": "anti-pattern present: new object instances passed to composable parameters, causing recomposition"}
def compose_multiplatform_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the compose_multiplatform_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


@dataclass(frozen=True)
class ComposeReview:
    """A deterministic Compose code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_compose_code(code: str) -> ComposeReview:
    """Review Compose code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ComposeReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ComposeReview) -> str:
    """Render the Compose code review report."""
    lines = ["# Compose Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
