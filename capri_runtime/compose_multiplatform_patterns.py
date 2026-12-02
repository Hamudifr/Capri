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
]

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
