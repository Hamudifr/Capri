"""Vue.js 3 patterns core (S388).

Deterministic, stdlib-only model of ECC's `vue-patterns` skill: Vue 3
Composition API (`<script setup>`), component architecture, reactivity,
Pinia state management, Vue Router navigation, and Nuxt SSR patterns. The
skill ships code examples, tables, and an anti-pattern list; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Vue pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (destructured defineProps, v-if + v-for on one element,
  index keys, mutating props, v-html with user content, mixins, Options
  API, watcher without cleanup);
* ``VueReview`` / ``review_vue_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Vue/Nuxt build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_STRUCTURE", "AREA_COMPONENT", "AREA_COMPOSABLES", "AREA_STATE",
    "AREA_ROUTER", "AREA_TEMPLATE", "AREA_PERFORMANCE", "AREA_TESTING",
    "AREA_NUXT", "AREA_NEW_APIS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VueReview", "review_vue_code", "format_review",
"vue_area_structure_decision", ]

AREA_STRUCTURE = "project_structure"
AREA_COMPONENT = "component_architecture"
AREA_COMPOSABLES = "composables"
AREA_STATE = "state_management"
AREA_ROUTER = "router"
AREA_TEMPLATE = "template_patterns"
AREA_PERFORMANCE = "performance"
AREA_TESTING = "testing"
AREA_NUXT = "nuxt_patterns"
AREA_NEW_APIS = "vue35_apis"

PATTERN_AREAS: Dict[str, str] = {
    AREA_STRUCTURE: "feature-first layout, file naming conventions",
    AREA_COMPONENT: "SFC order, presentational vs container, props/emits",
    AREA_COMPOSABLES: "use* composables, reactive inputs, cleanup",
    AREA_STATE: "ref/reactive, props/emits, provide/inject, Pinia",
    AREA_ROUTER: "Vue Router routes, guards, reactive params",
    AREA_TEMPLATE: "v-if/v-show, v-for keys, v-model, events",
    AREA_PERFORMANCE: "v-memo, v-once, shallowRef, KeepAlive, lazy routes",
    AREA_TESTING: "Vitest, Vue Test Utils, @pinia/testing",
    AREA_NUXT: "auto-imports, useAsyncData/useFetch, server routes",
    AREA_NEW_APIS: "Vue 3.5+ reactive props destructure, useTemplateRef, etc.",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_STRUCTURE: "Use a feature-first layout with PascalCase components, useCamelCase composables, camelCase utils",
    AREA_COMPONENT: "Order SFC imports/props/composables/state/computed/methods/watchers/hooks; split presentational vs container",
    AREA_COMPOSABLES: "Name composables with a use prefix, return reactive values, clean up in onUnmounted",
    AREA_STATE: "Use ref/reactive for local state, props/emits for parent-child, Pinia for global shared state",
    AREA_ROUTER: "Define lazy routes with named paths, use beforeEach guards, compute reactive route params",
    AREA_TEMPLATE: "Use v-if/v-else chains, stable v-for keys, v-model, and @event handlers",
    AREA_PERFORMANCE: "Use v-memo, v-once, shallowRef, KeepAlive, and lazy routes for large lists and toggles",
    AREA_TESTING: "Use Vitest with Vue Test Utils for components and @pinia/testing for stores",
    AREA_NUXT: "Use auto-imports, useAsyncData/useFetch with keys, and server routes with defineEventHandler",
    AREA_NEW_APIS: "Use Vue 3.5+ reactive props destructure, useTemplateRef, onWatcherCleanup, and useId",
}

# Anti-pattern -> detection predicate over code text.
def _destructure_props(code: str) -> bool:
    return bool(re.search(r"\{\s*\w+\s*(?:[,=].*)?\}\s*=\s*defineProps", code))


def _vif_vfor_same_element(code: str) -> bool:
    return bool(re.search(r"\b(?:v-if|v-for)\b[^>]*\b(?:v-if|v-for)\b", code))


def _vfor_key_index(code: str) -> bool:
    return bool(re.search(r":key\s*=\s*\"\s*\$?index", code)) or bool(
        re.search(r":key\s*=\s*\"\s*i\s*\"", code)
    )


def _mutate_props(code: str) -> bool:
    return bool(re.search(r"props\.\w+\s*(?:=|\+\+|--)", code))


def _vhtml_user_content(code: str) -> bool:
    return "v-html" in code


def _mixins(code: str) -> bool:
    return bool(re.search(r"\bmixins\s*:", code))


def _options_api(code: str) -> bool:
    return bool(re.search(r"\b(?:methods|data|computed|watch)\s*:\s*(?:\{|\()", code))


def _watcher_without_cleanup(code: str) -> bool:
    return "watch(" in code and not any(
        sig in code for sig in ("onCleanup", "onWatcherCleanup", "clearTimeout", "abort")
    )


ANTI_PATTERNS: Dict[str, str] = {
    "destructure_props": "destructuring defineProps() losing reactivity (Vue < 3.5)",
    "vif_vfor_same_element": "v-if and v-for on the same element (ambiguous order)",
    "vfor_key_index": "v-for key set to an index (breaks state on reorder)",
    "mutate_props": "mutating props (violates one-way data flow)",
    "vhtml_user_content": "v-html with user content (XSS risk)",
    "mixins": "mixins in Vue 3 (opaque, collision-prone)",
    "options_api": "Options API in new Vue 3 code (use <script setup>)",
    "watcher_without_cleanup": "watcher without cleanup (leaks, races)",
}
_ANTI_CHECKS = {
    "destructure_props": _destructure_props,
    "vif_vfor_same_element": _vif_vfor_same_element,
    "vfor_key_index": _vfor_key_index,
    "mutate_props": _mutate_props,
    "vhtml_user_content": _vhtml_user_content,
    "mixins": _mixins,
    "options_api": _options_api,
    "watcher_without_cleanup": _watcher_without_cleanup,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Vue pattern area.

    Matches keyword signals; defaults to component_architecture for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_STRUCTURE: ("project structure", "layout", "file naming", "folder", "directory"),
        AREA_COMPONENT: ("component", "single-file component", "sfc", "props", "emits", "presentational", "container"),
        AREA_COMPOSABLES: ("composable", "use function", "usedebounce", "reusable logic"),
        AREA_STATE: ("state management", "pinia", "store", " ref", "reactive", "provide", "inject"),
        AREA_ROUTER: ("router", "route", "navigation guard", "beforeeach", "route params"),
        AREA_TEMPLATE: ("template pattern", "template syntax", "v-if", "v-for", "v-model", "v-show", "directive"),
        AREA_PERFORMANCE: ("performance", "v-memo", "v-once", "shallowref", "keepalive", "lazy route"),
        AREA_TESTING: ("testing", "vitest", "vue test utils", "component test", "e2e"),
        AREA_NUXT: ("nuxt", "auto-import", "useasyncdata", "usefetch", "server route", "runtime config"),
        AREA_NEW_APIS: ("vue 3.5", "vue3.5", "usetemplateref", "onwatchercleanup", "useid", "reactive props destructure"),
    }
    for area in (AREA_STRUCTURE, AREA_COMPONENT, AREA_COMPOSABLES, AREA_STATE,
                 AREA_ROUTER, AREA_TEMPLATE, AREA_PERFORMANCE, AREA_TESTING,
                 AREA_NUXT, AREA_NEW_APIS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_COMPONENT


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_COMPONENT])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Vue anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def vue_area_structure_decision(feature_first: bool) -> Dict[str, object]:
    """Decide the Vue project-structure decision.

    Mirrors the structure idiom: a feature-first layout with PascalCase
    components, useCamelCase composables, camelCase utils.

    Args:
        feature_first: whether the layout is feature-first.

    Returns:
        ``{"ok": bool, "reason": str}``.
    """
    if feature_first:
        return {"ok": True, "reason": "feature-first layout with PascalCase components and use/camelCase utils"}
    return {"ok": False, "reason": "layout is not feature-first; use a feature-first layout with naming conventions"}


def vue_component_sfc_order_decision(ordered: bool) -> Dict[str, object]:
    """Decide the Vue SFC-order decision.

    Mirrors the component area: order SFC imports/props/composables/state/
    computed/methods/watchers/hooks and split presentational vs container.

    Args:
        ordered: whether the SFC sections are ordered.

    Returns:
        ``{"ordered": bool, "reason": str}``.
    """
    if ordered:
        return {"ordered": True, "reason": "SFC sections ordered, presentational vs container split"}
    return {"ordered": False, "reason": "SFC sections out of order; order imports/props/state/computed/methods/hooks"}


def vue_composable_naming_decision(prefixed: bool) -> Dict[str, object]:
    """Decide the Vue composable-naming decision.

    Mirrors the composables idiom: name composables with a use prefix,
    return reactive values, clean up in onUnmounted.

    Args:
        prefixed: whether composables use the use prefix.

    Returns:
        ``{"prefixed": bool, "reason": str}``.
    """
    if prefixed:
        return {"prefixed": True, "reason": "composables use the use prefix and return reactive values"}
    return {"prefixed": False, "reason": "composable lacks the use prefix; name it with a use prefix"}


def vue_state_choice_decision(global_shared: bool) -> Dict[str, object]:
    """Decide the Vue state-management decision.

    Mirrors the state idiom: ref/reactive for local state, props/emits
    for parent-child, Pinia for global shared state.

    Args:
        global_shared: whether global shared state uses Pinia.

    Returns:
        ``{"uses_pinia": bool, "reason": str}``.
    """
    if global_shared:
        return {"uses_pinia": True, "reason": "global shared state uses Pinia, local state uses ref/reactive"}
    return {"uses_pinia": False, "reason": "global shared state uses local state; use Pinia for shared state"}


def vue_router_lazy_decision(lazy: bool) -> Dict[str, object]:
    """Decide the Vue router-lazy decision.

    Mirrors the router idiom: define lazy routes with named paths, use
    beforeEach guards, compute reactive route params.

    Args:
        lazy: whether routes are lazy.

    Returns:
        ``{"lazy": bool, "reason": str}``.
    """
    if lazy:
        return {"lazy": True, "reason": "routes are lazy with named paths and beforeEach guards"}
    return {"lazy": False, "reason": "routes are eager; define lazy routes with named paths and guards"}


def vue_template_key_decision(stable_key: bool) -> Dict[str, object]:
    """Decide the Vue v-for-key decision.

    Mirrors the template idiom: stable v-for keys, v-if/v-else chains,
    v-model, and @event handlers.

    Args:
        stable_key: whether v-for keys are stable (not index).

    Returns:
        ``{"stable": bool, "reason": str}``.
    """
    if stable_key:
        return {"stable": True, "reason": "v-for uses stable keys instead of the index"}
    return {"stable": False, "reason": "v-for key is the index; use a stable key"}


def vue_performance_memo_decision(uses_memo: bool) -> Dict[str, object]:
    """Decide the Vue performance decision.

    Mirrors the performance idiom: v-memo, v-once, shallowRef,
    KeepAlive, and lazy routes for large lists and toggles.

    Args:
        uses_memo: whether memoization/KeepAlive is used.

    Returns:
        ``{"optimized": bool, "reason": str}``.
    """
    if uses_memo:
        return {"optimized": True, "reason": "v-memo/v-once/KeepAlive used for large lists and toggles"}
    return {"optimized": False, "reason": "no memoization; use v-memo/v-once/KeepAlive for large lists"}


def vue_testing_idiom_decision(uses_vitest: bool) -> Dict[str, object]:
    """Decide the Vue testing decision.

    Mirrors the testing idiom: Vitest with Vue Test Utils for components
    and @pinia/testing for stores.

    Args:
        uses_vitest: whether Vitest is used.

    Returns:
        ``{"vitest": bool, "reason": str}``.
    """
    if uses_vitest:
        return {"vitest": True, "reason": "Vitest with Vue Test Utils and @pinia/testing for stores"}
    return {"vitest": False, "reason": "tests not on Vitest; use Vitest with Vue Test Utils"}


def vue_nuxt_data_decision(uses_async_data: bool) -> Dict[str, object]:
    """Decide the Vue Nuxt-data decision.

    Mirrors the Nuxt idiom: auto-imports, useAsyncData/useFetch with keys,
    server routes with defineEventHandler.

    Args:
        uses_async_data: whether useAsyncData/useFetch is used with keys.

    Returns:
        ``{"keyed": bool, "reason": str}``.
    """
    if uses_async_data:
        return {"keyed": True, "reason": "useAsyncData/useFetch used with keys and auto-imports"}
    return {"keyed": False, "reason": "Nuxt data not via useAsyncData/useFetch with keys"}


def vue_vue35_api_decision(uses_new_api: bool) -> Dict[str, object]:
    """Decide the Vue 3.5-api decision.

    Mirrors the Vue 3.5+ idiom: reactive props destructure,
    useTemplateRef, onWatcherCleanup, and useId.

    Args:
        uses_new_api: whether a Vue 3.5+ API is used.

    Returns:
        ``{"modern": bool, "reason": str}``.
    """
    if uses_new_api:
        return {"modern": True, "reason": "Vue 3.5+ reactive props destructure/useTemplateRef/onWatcherCleanup used"}
    return {"modern": False, "reason": "Vue 3.5+ APIs not used; adopt reactive props destructure and friends"}


def vue_anti_destructure_props_decision(safe: bool) -> Dict[str, object]:
    """Decide the Vue anti-destructure_props decision.

    Args:
        safe: whether defineProps is not destructured (or uses Vue 3.5+).

    Returns:
        ``{"safe": bool, "reason": str}``.
    """
    if safe:
        return {"safe": True, "reason": "defineProps is not destructured; reactivity is preserved"}
    return {"safe": False, "reason": "defineProps destructured losing reactivity; use a whole props object or Vue 3.5+"}


def vue_anti_vfor_key_index_decision(index_key: bool) -> Dict[str, object]:
    """Decide the Vue anti-vfor_key_index decision.

    Args:
        index_key: whether the v-for key is the index.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if index_key:
        return {"clean": False, "reason": "v-for key is the index, breaking state on reorder"}
    return {"clean": True, "reason": "v-for key is a stable identifier, not the index"}


@dataclass(frozen=True)
class VueReview:
    """A deterministic Vue code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_vue_code(code: str) -> VueReview:
    """Review Vue code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return VueReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: VueReview) -> str:
    """Render the Vue code review report."""
    lines = ["# Vue Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
