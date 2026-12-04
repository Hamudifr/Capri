"""Compose Multiplatform Patterns patterns core (S665).

Deterministic, stdlib-only model of ECC's `compose-multiplatform-patterns` skill: Jetpack Compose Multiplatform patterns for state, navigation, composable API design, recomposition, and Material 3 theming The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (mutable_state_in_vm, navcontroller_deep_pass, computation_in_composable, launchedeffect_init, new_instances_in_params, unstable_recomposition);
* ``ComposeMultiplatformPatternsReview`` / ``review_compose_multiplatform_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STATE", "AREA_NAV", "AREA_API", "AREA_RECOMPOSITION", "AREA_THEMING", "AREA_LIFECYCLE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ComposeMultiplatformPatternsReview", "review_compose_multiplatform_code", "format_review",
"compose_multiplatform_patterns_patterns_ui_state_decision", "compose_multiplatform_patterns_patterns_navigation_decision", "compose_multiplatform_patterns_patterns_composable_api_decision", "compose_multiplatform_patterns_patterns_recomposition_decision", "compose_multiplatform_patterns_patterns_material_theming_decision", "compose_multiplatform_patterns_patterns_lifecycle_effects_decision", "compose_multiplatform_patterns_patterns_anti_mutable_state_in_vm_decision", "compose_multiplatform_patterns_patterns_anti_navcontroller_deep_pass_decision", "compose_multiplatform_patterns_patterns_anti_computation_in_composable_decision", "compose_multiplatform_patterns_patterns_anti_launchedeffect_init_decision", "compose_multiplatform_patterns_patterns_anti_new_instances_in_params_decision", "compose_multiplatform_patterns_patterns_anti_unstable_recomposition_decision", ]

AREA_STATE = "ui_state"
AREA_NAV = "navigation"
AREA_API = "composable_api"
AREA_RECOMPOSITION = "recomposition"
AREA_THEMING = "material_theming"
AREA_LIFECYCLE = "lifecycle_effects"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STATE: 'UI state: manage state in ViewModels with StateFlow and lifecycle-aware collection',
    AREA_NAV: 'Navigation: route with type-safe serializable routes and lambda callbacks',
    AREA_API: 'Composable API: design composables with slot-based parameters',
    AREA_RECOMPOSITION: 'Recomposition: optimize with stable types, keys, and skippable parameters',
    AREA_THEMING: 'Material theming: apply Material 3 dynamic color and theming',
    AREA_LIFECYCLE: 'Lifecycle effects: use launch and LaunchedEffect correctly for init',
}

IDIOMS: Dict[str, str] = {
    AREA_STATE: 'Hold UI state in a ViewModel and expose StateFlow',
    AREA_NAV: 'Pass navigation as lambda callbacks, not deep NavController',
    AREA_API: 'Design composables with slot-based parameters',
    AREA_RECOMPOSITION: 'Use stable types and keys to skip recomposition',
    AREA_THEMING: 'Apply Material 3 dynamic color in the app theme',
    AREA_LIFECYCLE: 'Use ViewModel init instead of LaunchedEffect for setup',
}

ANTI_PATTERNS: Dict[str, str] = {
    'mutable_state_in_vm': 'Use mutableStateOf in ViewModels instead of StateFlow',
    'navcontroller_deep_pass': 'Pass NavController deep into composables',
    'computation_in_composable': 'Place heavy computation inside a composable function',
    'launchedeffect_init': 'Use LaunchedEffect as a substitute for ViewModel init',
    'new_instances_in_params': 'Create new object instances in composable parameters',
    'unstable_recomposition': 'Use unstable types causing unnecessary recomposition',
}

def _check_mutable_state_in_vm(code: str) -> bool:
    if not re.search(r"mutablestateof\ used\ in\ viewmodels\ instead\ of\ stateflow", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstateflow\ with\ collectasstatewithlifecycle\ used\ in\ viewmodels\b", code, re.IGNORECASE)

def _check_navcontroller_deep_pass(code: str) -> bool:
    if not re.search(r"navcontroller\ passed\ deep\ into\ composables", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnavigation\ passed\ as\ lambda\ callbacks\ instead\b", code, re.IGNORECASE)

def _check_computation_in_composable(code: str) -> bool:
    if not re.search(r"heavy\ computation\ placed\ inside\ a\ composable\ function", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcomputation\ moved\ to\ the\ viewmodel\ or\ remember\ block\b", code, re.IGNORECASE)

def _check_launchedeffect_init(code: str) -> bool:
    if not re.search(r"launchedeffect\ used\ as\ a\ substitute\ for\ viewmodel\ init", code, re.IGNORECASE):
        return False
    return not re.search(r"\bviewmodel\ init\ used\ instead\ of\ launchedeffect\ for\ setup\b", code, re.IGNORECASE)

def _check_new_instances_in_params(code: str) -> bool:
    if not re.search(r"new\ object\ instances\ created\ in\ composable\ parameters", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcomposable\ parameters\ kept\ free\ of\ new\ instances\b", code, re.IGNORECASE)

def _check_unstable_recomposition(code: str) -> bool:
    if not re.search(r"unstable\ types\ causing\ unnecessary\ recomposition", code, re.IGNORECASE):
        return False
    return not re.search(r"\bstable\ and\ immutable\ types\ marked\ for\ skippable\ recomposition\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'mutable_state_in_vm': _check_mutable_state_in_vm,
    'navcontroller_deep_pass': _check_navcontroller_deep_pass,
    'computation_in_composable': _check_computation_in_composable,
    'launchedeffect_init': _check_launchedeffect_init,
    'new_instances_in_params': _check_new_instances_in_params,
    'unstable_recomposition': _check_unstable_recomposition
}

_CLASSIFY_SIGNALS = {
    AREA_STATE: ['viewmodel and expose', 'expose stateflow'],
    AREA_NAV: ['serializable routes', 'type-safe serializable'],
    AREA_API: ['slot-based parameters', 'composables with slot'],
    AREA_RECOMPOSITION: ['stable types and keys', 'recomposition with stable'],
    AREA_THEMING: ['dynamic theming', 'material 3 dynamic'],
    AREA_LIFECYCLE: ['lifecycle awareness', 'lifecycle-aware'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STATE, AREA_NAV, AREA_API, AREA_RECOMPOSITION, AREA_THEMING, AREA_LIFECYCLE):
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


def compose_multiplatform_patterns_patterns_ui_state_decision(ok: bool) -> dict:
    """Decide the ui_state decision.

    Grounded in the compose_multiplatform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ui_state": bool, "reason": str}``.
    """
    if ok:
        return {"ui_state": True, "reason": "Hold UI state in a ViewModel and expose StateFlow"}
    return {"ui_state": False, "reason": "the ui_state idiom is not satisfied"}
def compose_multiplatform_patterns_patterns_navigation_decision(ok: bool) -> dict:
    """Decide the navigation decision.

    Grounded in the compose_multiplatform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"navigation": bool, "reason": str}``.
    """
    if ok:
        return {"navigation": True, "reason": "Pass navigation as lambda callbacks, not deep NavController"}
    return {"navigation": False, "reason": "the navigation idiom is not satisfied"}
def compose_multiplatform_patterns_patterns_composable_api_decision(ok: bool) -> dict:
    """Decide the composable_api decision.

    Grounded in the compose_multiplatform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"composable_api": bool, "reason": str}``.
    """
    if ok:
        return {"composable_api": True, "reason": "Design composables with slot-based parameters"}
    return {"composable_api": False, "reason": "the composable_api idiom is not satisfied"}
def compose_multiplatform_patterns_patterns_recomposition_decision(ok: bool) -> dict:
    """Decide the recomposition decision.

    Grounded in the compose_multiplatform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recomposition": bool, "reason": str}``.
    """
    if ok:
        return {"recomposition": True, "reason": "Use stable types and keys to skip recomposition"}
    return {"recomposition": False, "reason": "the recomposition idiom is not satisfied"}
def compose_multiplatform_patterns_patterns_material_theming_decision(ok: bool) -> dict:
    """Decide the material_theming decision.

    Grounded in the compose_multiplatform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"material_theming": bool, "reason": str}``.
    """
    if ok:
        return {"material_theming": True, "reason": "Apply Material 3 dynamic color in the app theme"}
    return {"material_theming": False, "reason": "the material_theming idiom is not satisfied"}
def compose_multiplatform_patterns_patterns_lifecycle_effects_decision(ok: bool) -> dict:
    """Decide the lifecycle_effects decision.

    Grounded in the compose_multiplatform_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"lifecycle_effects": bool, "reason": str}``.
    """
    if ok:
        return {"lifecycle_effects": True, "reason": "Use ViewModel init instead of LaunchedEffect for setup"}
    return {"lifecycle_effects": False, "reason": "the lifecycle_effects idiom is not satisfied"}
def compose_multiplatform_patterns_patterns_anti_mutable_state_in_vm_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns_patterns anti-mutable_state_in_vm decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use mutableStateOf in ViewModels instead of StateFlow"}
    return {"clean": False, "reason": "anti-pattern present: Use mutableStateOf in ViewModels instead of StateFlow"}
def compose_multiplatform_patterns_patterns_anti_navcontroller_deep_pass_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns_patterns anti-navcontroller_deep_pass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Pass NavController deep into composables"}
    return {"clean": False, "reason": "anti-pattern present: Pass NavController deep into composables"}
def compose_multiplatform_patterns_patterns_anti_computation_in_composable_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns_patterns anti-computation_in_composable decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Place heavy computation inside a composable function"}
    return {"clean": False, "reason": "anti-pattern present: Place heavy computation inside a composable function"}
def compose_multiplatform_patterns_patterns_anti_launchedeffect_init_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns_patterns anti-launchedeffect_init decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use LaunchedEffect as a substitute for ViewModel init"}
    return {"clean": False, "reason": "anti-pattern present: Use LaunchedEffect as a substitute for ViewModel init"}
def compose_multiplatform_patterns_patterns_anti_new_instances_in_params_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns_patterns anti-new_instances_in_params decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Create new object instances in composable parameters"}
    return {"clean": False, "reason": "anti-pattern present: Create new object instances in composable parameters"}
def compose_multiplatform_patterns_patterns_anti_unstable_recomposition_decision(clean: bool) -> dict:
    """Decide the compose_multiplatform_patterns_patterns anti-unstable_recomposition decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use unstable types causing unnecessary recomposition"}
    return {"clean": False, "reason": "anti-pattern present: Use unstable types causing unnecessary recomposition"}


@dataclass(frozen=True)
class ComposeMultiplatformPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_compose_multiplatform_code(code: str) -> ComposeMultiplatformPatternsReview:
    area = classify_pattern_area(code)
    return ComposeMultiplatformPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ComposeMultiplatformPatternsReview) -> str:
    lines = ["# Compose Multiplatform Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
