"""Vue Patterns patterns core (S750).

Deterministic, stdlib-only model of ECC's `vue-patterns` skill: Vue 3 Composition API patterns for project structure, component architecture, composables, Pinia state, Vue Router, and reactivity The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (destructured_props, mutating_props, vhtml_unsafe, mixins, reactive_replace, watcher_leak);
* ``VuePatternsReview`` / ``review_vue_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_STRUCTURE", "AREA_COMPONENTS", "AREA_COMPOSABLES", "AREA_STATE", "AREA_ROUTER", "AREA_REACTIVITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VuePatternsReview", "review_vue_patterns_code", "format_review",
"vue_patterns_patterns_project_structure_decision", "vue_patterns_patterns_component_architecture_decision", "vue_patterns_patterns_composables_decision", "vue_patterns_patterns_state_management_decision", "vue_patterns_patterns_router_navigation_decision", "vue_patterns_patterns_reactivity_patterns_decision", "vue_patterns_patterns_anti_destructured_props_decision", "vue_patterns_patterns_anti_mutating_props_decision", "vue_patterns_patterns_anti_vhtml_unsafe_decision", "vue_patterns_patterns_anti_mixins_decision", "vue_patterns_patterns_anti_reactive_replace_decision", "vue_patterns_patterns_anti_watcher_leak_decision", ]

AREA_STRUCTURE = "project_structure"
AREA_COMPONENTS = "component_architecture"
AREA_COMPOSABLES = "composables"
AREA_STATE = "state_management"
AREA_ROUTER = "router_navigation"
AREA_REACTIVITY = "reactivity_patterns"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: 'Project structure: the feature-first directory layout and file naming',
    AREA_COMPONENTS: 'Component architecture: SFC order, presentational versus container, props, and events',
    AREA_COMPOSABLES: 'Composables: reusable Composition API logic and reactivity scope',
    AREA_STATE: 'State management: Pinia stores and store design',
    AREA_ROUTER: 'Router navigation: Vue Router configuration and navigation patterns',
    AREA_REACTIVITY: 'Reactivity patterns: ref versus reactive, computed, watch, and SSR',
}

IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: 'Use a feature-first layout with PascalCase components and camelCase composables',
    AREA_COMPONENTS: 'Separate presentational components from container components',
    AREA_COMPOSABLES: 'Build reusable composables that own their reactivity scope',
    AREA_STATE: 'Model state in Pinia stores with explicit store definitions',
    AREA_ROUTER: 'Configure Vue Router with route-level page components',
    AREA_REACTIVITY: 'Prefer ref over reactive for replaceable state and scope watchers',
}

ANTI_PATTERNS: Dict[str, str] = {
    'destructured_props': 'Props destructured losing reactivity',
    'mutating_props': 'Mutating props in a component',
    'vhtml_unsafe': 'v-html with user content',
    'mixins': 'Mixins used in Vue 3',
    'reactive_replace': 'reactive used for replaceable state',
    'watcher_leak': 'Watcher without cleanup',
}

def _check_destructured_props(code: str) -> bool:
    if not re.search(r"props destructured losing reactivity on the component", code, re.IGNORECASE):
        return False
    return not re.search(r"props accessed via props.xxx or toRefs for reactivity", code, re.IGNORECASE)

def _check_mutating_props(code: str) -> bool:
    if not re.search(r"component mutating its props directly", code, re.IGNORECASE):
        return False
    return not re.search(r"component emitting events instead of mutating props", code, re.IGNORECASE)

def _check_vhtml_unsafe(code: str) -> bool:
    if not re.search(r"v-html rendered with unsanitized user content", code, re.IGNORECASE):
        return False
    return not re.search(r"user content sanitized before rendering", code, re.IGNORECASE)

def _check_mixins(code: str) -> bool:
    if not re.search(r"mixins used in new Vue 3 components", code, re.IGNORECASE):
        return False
    return not re.search(r"composables used instead of mixins", code, re.IGNORECASE)

def _check_reactive_replace(code: str) -> bool:
    if not re.search(r"reactive used for state that gets replaced entirely", code, re.IGNORECASE):
        return False
    return not re.search(r"ref used instead of reactive for replaceable state", code, re.IGNORECASE)

def _check_watcher_leak(code: str) -> bool:
    if not re.search(r"watcher set up without cleanup causing leaks", code, re.IGNORECASE):
        return False
    return not re.search(r"watcher cleaned up with onWatcherCleanup", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'destructured_props': _check_destructured_props,
    'mutating_props': _check_mutating_props,
    'vhtml_unsafe': _check_vhtml_unsafe,
    'mixins': _check_mixins,
    'reactive_replace': _check_reactive_replace,
    'watcher_leak': _check_watcher_leak
}

_CLASSIFY_SIGNALS = {
    AREA_STRUCTURE: ['project structure', 'feature-first layout', 'file naming'],
    AREA_COMPONENTS: ['component architecture', 'presentational versus container', 'props and events'],
    AREA_COMPOSABLES: ['composables', 'composition api logic', 'reactivity scope'],
    AREA_STATE: ['state management', 'pinia stores', 'store design'],
    AREA_ROUTER: ['router navigation', 'vue router configuration', 'route-level pages'],
    AREA_REACTIVITY: ['reactivity patterns', 'ref versus reactive', 'computed and watch'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_STRUCTURE, AREA_COMPONENTS, AREA_COMPOSABLES, AREA_STATE, AREA_ROUTER, AREA_REACTIVITY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_STRUCTURE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_STRUCTURE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def vue_patterns_patterns_project_structure_decision(ok: bool) -> dict:
    """Decide the project_structure decision.

    Grounded in the vue_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"project_structure": bool, "reason": str}``.
    """
    if ok:
        return {"project_structure": True, "reason": "Use a feature-first layout with PascalCase components and camelCase composables"}
    return {"project_structure": False, "reason": "the project_structure idiom is not satisfied"}
def vue_patterns_patterns_component_architecture_decision(ok: bool) -> dict:
    """Decide the component_architecture decision.

    Grounded in the vue_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"component_architecture": bool, "reason": str}``.
    """
    if ok:
        return {"component_architecture": True, "reason": "Separate presentational components from container components"}
    return {"component_architecture": False, "reason": "the component_architecture idiom is not satisfied"}
def vue_patterns_patterns_composables_decision(ok: bool) -> dict:
    """Decide the composables decision.

    Grounded in the vue_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"composables": bool, "reason": str}``.
    """
    if ok:
        return {"composables": True, "reason": "Build reusable composables that own their reactivity scope"}
    return {"composables": False, "reason": "the composables idiom is not satisfied"}
def vue_patterns_patterns_state_management_decision(ok: bool) -> dict:
    """Decide the state_management decision.

    Grounded in the vue_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_management": bool, "reason": str}``.
    """
    if ok:
        return {"state_management": True, "reason": "Model state in Pinia stores with explicit store definitions"}
    return {"state_management": False, "reason": "the state_management idiom is not satisfied"}
def vue_patterns_patterns_router_navigation_decision(ok: bool) -> dict:
    """Decide the router_navigation decision.

    Grounded in the vue_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"router_navigation": bool, "reason": str}``.
    """
    if ok:
        return {"router_navigation": True, "reason": "Configure Vue Router with route-level page components"}
    return {"router_navigation": False, "reason": "the router_navigation idiom is not satisfied"}
def vue_patterns_patterns_reactivity_patterns_decision(ok: bool) -> dict:
    """Decide the reactivity_patterns decision.

    Grounded in the vue_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"reactivity_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"reactivity_patterns": True, "reason": "Prefer ref over reactive for replaceable state and scope watchers"}
    return {"reactivity_patterns": False, "reason": "the reactivity_patterns idiom is not satisfied"}
def vue_patterns_patterns_anti_destructured_props_decision(clean: bool) -> dict:
    """Decide the vue_patterns_patterns anti-destructured_props decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Props destructured losing reactivity"}
    return {"clean": False, "reason": "anti-pattern present: Props destructured losing reactivity"}
def vue_patterns_patterns_anti_mutating_props_decision(clean: bool) -> dict:
    """Decide the vue_patterns_patterns anti-mutating_props decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mutating props in a component"}
    return {"clean": False, "reason": "anti-pattern present: Mutating props in a component"}
def vue_patterns_patterns_anti_vhtml_unsafe_decision(clean: bool) -> dict:
    """Decide the vue_patterns_patterns anti-vhtml_unsafe decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: v-html with user content"}
    return {"clean": False, "reason": "anti-pattern present: v-html with user content"}
def vue_patterns_patterns_anti_mixins_decision(clean: bool) -> dict:
    """Decide the vue_patterns_patterns anti-mixins decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mixins used in Vue 3"}
    return {"clean": False, "reason": "anti-pattern present: Mixins used in Vue 3"}
def vue_patterns_patterns_anti_reactive_replace_decision(clean: bool) -> dict:
    """Decide the vue_patterns_patterns anti-reactive_replace decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: reactive used for replaceable state"}
    return {"clean": False, "reason": "anti-pattern present: reactive used for replaceable state"}
def vue_patterns_patterns_anti_watcher_leak_decision(clean: bool) -> dict:
    """Decide the vue_patterns_patterns anti-watcher_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Watcher without cleanup"}
    return {"clean": False, "reason": "anti-pattern present: Watcher without cleanup"}


@dataclass(frozen=True)
class VuePatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_vue_patterns_code(code: str) -> VuePatternsReview:
    area = classify_pattern_area(code)
    return VuePatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: VuePatternsReview) -> str:
    lines = ["# Vue Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
