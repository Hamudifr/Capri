"""React / Next.js performance patterns core (S416).

Deterministic, stdlib-only model of ECC's `react-performance` skill:
performance optimization patterns for React 18/19 and Next.js organized
by priority across eight categories — waterfalls, bundle size,
server-side, client fetching, re-render, rendering, JS micro-perf, and
advanced patterns. The skill ships TypeScript examples; the adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the priority
  category a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for a
  category;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (sequential await waterfalls, barrel imports, mutable
  module-level state, components defined inside components,
  non-primitive effect deps, `&&` conditional that renders zero);
* ``ReactPerfReview`` / ``review_react_performance_code(code)`` -> a
  deterministic review combining category classification, detected
  anti-patterns, and idiom recommendations;
* ``format_review(review)`` -> render the review report.

The React/Next.js runtime is external; classification and detection are
fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_WATERFALLS", "AREA_BUNDLE", "AREA_SERVER", "AREA_CLIENT",
    "AREA_RERENDER", "AREA_RENDERING", "AREA_JS", "AREA_ADVANCED",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ReactPerfReview", "review_react_performance_code", "format_review",
"react_performance_patterns_waterfalls_decision", "react_performance_patterns_bundle_size_decision", "react_performance_patterns_server_side_decision", "react_performance_patterns_client_fetching_decision", "react_performance_patterns_rerender_decision", "react_performance_patterns_rendering_decision", "react_performance_patterns_js_microperf_decision", "react_performance_patterns_advanced_decision", "react_performance_patterns_anti_sequential_await_waterfall_decision", "react_performance_patterns_anti_barrel_import_decision", "react_performance_patterns_anti_mutable_module_state_decision", "react_performance_patterns_anti_component_defined_in_component_decision", "react_performance_patterns_anti_nonprimitive_effect_deps_decision", "react_performance_patterns_anti_conditional_and_zero_render_decision", ]

AREA_WATERFALLS = "waterfalls"
AREA_BUNDLE = "bundle_size"
AREA_SERVER = "server_side"
AREA_CLIENT = "client_fetching"
AREA_RERENDER = "rerender"
AREA_RENDERING = "rendering"
AREA_JS = "js_microperf"
AREA_ADVANCED = "advanced"

PATTERN_AREAS: Dict[str, str] = {
    AREA_WATERFALLS: "eliminating waterfalls, sequential awaits, Promise.all, Suspense streaming",
    AREA_BUNDLE: "bundle size, direct imports, dynamic imports, deferring third-party scripts",
    AREA_SERVER: "server-side performance, RSC, server actions, caching, auth",
    AREA_CLIENT: "client-side data fetching, SWR/TanStack Query, listeners, localStorage",
    AREA_RERENDER: "re-render optimization, memo, useCallback, useTransition, useDeferredValue",
    AREA_RENDERING: "rendering performance, long lists, animations, hydration, content-visibility",
    AREA_JS: "JavaScript micro-optimization, hot loops, Map/Set, flatMap",
    AREA_ADVANCED: "advanced patterns, useEffectEvent, stable refs, event handler refs",
}

IDIOMS: Dict[str, str] = {
    AREA_WATERFALLS: "Eliminate waterfalls by short-circuiting on cheap sync conditions and parallelizing independent awaits with Promise.all",
    AREA_BUNDLE: "Reduce bundle size with direct imports, statically analyzable paths, and dynamic imports for heavy components",
    AREA_SERVER: "Improve server-side performance with React.cache, LRU caches, request-scoped storage, and authenticated server actions",
    AREA_CLIENT: "Optimize client fetching with SWR/TanStack Query, deduplicated listeners, and passive scroll listeners",
    AREA_RERENDER: "Reduce re-renders with memo, primitive effect deps, derived selectors, and useTransition/useDeferredValue",
    AREA_RENDERING: "Improve rendering with content-visibility, hoisted static JSX, and correct conditional rendering",
    AREA_JS: "Improve JS micro-perf with Map/Set lookups, batched DOM changes, and flatMap over filter+map",
    AREA_ADVANCED: "Apply advanced patterns with stable refs, useEffectEvent, and event handler refs",
}


def _sequential_await_waterfall(code: str) -> bool:
    # Two or more independent awaits that could be parallelized with Promise.all.
    return len(re.findall(r"await\s+\w+\s*\(", code)) >= 2 and not bool(
        re.search(r"Promise\.all", code)
    )


def _barrel_import(code: str) -> bool:
    # Multiple named imports from a single source is the barrel-import smell.
    m = re.search(r"import\s+\{([^}]*)\}\s+from\s+['\"][^'\"]+['\"]", code)
    if not m:
        return False
    names = [n.strip() for n in m.group(1).split(",") if n.strip()]
    return len(names) >= 2


def _mutable_module_state(code: str) -> bool:
    return bool(re.search(r"^(let|var)\s+\w+\s*=|let\s+\w+\s*=\s*\[\]", code, re.MULTILINE)) and bool(
        re.search(r"module|server|rsc|ssr", code, re.IGNORECASE)
    )


def _component_defined_in_component(code: str) -> bool:
    return bool(re.search(r"function\s+\w+\s*\([^)]*\)\s*\{", code)) and bool(
        re.search(r"const\s+\w+\s*=\s*\([^)]*\)\s*=>|const\s+\w+\s*=\s*function", code)
    ) and bool(re.search(r"return\s+<|return\s*\(?\s*<", code))


def _nonprimitive_effect_deps(code: str) -> bool:
    # useEffect whose dependency array contains an object literal.
    return bool(re.search(r"useEffect\s*\([\s\S]*?\[[^\]]*\{[^\]]*\}[^\]]*\]", code))


def _conditional_and_zero_render(code: str) -> bool:
    return bool(re.search(r"\{[a-zA-Z_]\w*\s*&&\s*<", code))


ANTI_PATTERNS: Dict[str, str] = {
    "sequential_await_waterfall": "independent awaits run sequentially instead of via Promise.all",
    "barrel_import": "importing from a barrel index file instead of direct module paths",
    "mutable_module_state": "mutable module-level state shared across requests on the server",
    "component_defined_in_component": "a component defined inside another component, defeating reconciliation",
    "nonprimitive_effect_deps": "useEffect with a non-primitive (object) dependency causing re-runs",
    "conditional_and_zero_render": "`&&` conditional that renders 0 as a text node",
}
_ANTI_CHECKS = {
    "sequential_await_waterfall": _sequential_await_waterfall,
    "barrel_import": _barrel_import,
    "mutable_module_state": _mutable_module_state,
    "component_defined_in_component": _component_defined_in_component,
    "nonprimitive_effect_deps": _nonprimitive_effect_deps,
    "conditional_and_zero_render": _conditional_and_zero_render,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a React performance
    priority category.

    Matches keyword signals; defaults to waterfalls for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_WATERFALLS: ("waterfall", "sequential await", "promise.all", "suspense", "streaming", "async-"),
        AREA_BUNDLE: ("bundle size", "bundle", "barrel", "dynamic import", "tree-shaking", "bundle-", "first-load js"),
        AREA_SERVER: ("server-side", "server side", "rsc", "server component", "server action", "react.cache", "server-"),
        AREA_CLIENT: ("client-side", "client side", "swr", "tanstack", "useeffect fetch", "client-", "localstorage", "listener"),
        AREA_RERENDER: ("re-render", "rerender", "memo", "usecallback", "usetransition", "usedeferredvalue", "rerender-"),
        AREA_RENDERING: ("rendering performance", "rendering", "content-visibility", "hydration", "long list", "rendering-"),
        AREA_JS: ("javascript performance", "js micro", "js-", "hot loop", "micro-perf", "flatmap"),
        AREA_ADVANCED: ("advanced pattern", "useeffectevent", "stable ref", "event handler ref", "advanced-"),
    }
    for area in (AREA_WATERFALLS, AREA_BUNDLE, AREA_SERVER, AREA_CLIENT,
                 AREA_RERENDER, AREA_RENDERING, AREA_JS, AREA_ADVANCED):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_WATERFALLS


def select_idiom(area: str) -> str:
    """Return the recommended technique for a priority category."""
    return IDIOMS.get(area, IDIOMS[AREA_WATERFALLS])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented React performance anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def react_performance_patterns_waterfalls_decision(ok: bool) -> dict:
    """Decide the waterfalls decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"waterfalls": bool, "reason": str}``.
    """
    if ok:
        return {"waterfalls": True, "reason": "Eliminate waterfalls by short-circuiting on cheap sync conditions and parallelizing independent awaits with Promise.all"}
    return {"waterfalls": False, "reason": "the waterfalls idiom is not satisfied"}
def react_performance_patterns_bundle_size_decision(ok: bool) -> dict:
    """Decide the bundle_size decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bundle_size": bool, "reason": str}``.
    """
    if ok:
        return {"bundle_size": True, "reason": "Reduce bundle size with direct imports, statically analyzable paths, and dynamic imports for heavy components"}
    return {"bundle_size": False, "reason": "the bundle_size idiom is not satisfied"}
def react_performance_patterns_server_side_decision(ok: bool) -> dict:
    """Decide the server_side decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"server_side": bool, "reason": str}``.
    """
    if ok:
        return {"server_side": True, "reason": "Improve server-side performance with React.cache, LRU caches, request-scoped storage, and authenticated server actions"}
    return {"server_side": False, "reason": "the server_side idiom is not satisfied"}
def react_performance_patterns_client_fetching_decision(ok: bool) -> dict:
    """Decide the client_fetching decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"client_fetching": bool, "reason": str}``.
    """
    if ok:
        return {"client_fetching": True, "reason": "Optimize client fetching with SWR/TanStack Query, deduplicated listeners, and passive scroll listeners"}
    return {"client_fetching": False, "reason": "the client_fetching idiom is not satisfied"}
def react_performance_patterns_rerender_decision(ok: bool) -> dict:
    """Decide the rerender decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rerender": bool, "reason": str}``.
    """
    if ok:
        return {"rerender": True, "reason": "Reduce re-renders with memo, primitive effect deps, derived selectors, and useTransition/useDeferredValue"}
    return {"rerender": False, "reason": "the rerender idiom is not satisfied"}
def react_performance_patterns_rendering_decision(ok: bool) -> dict:
    """Decide the rendering decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rendering": bool, "reason": str}``.
    """
    if ok:
        return {"rendering": True, "reason": "Improve rendering with content-visibility, hoisted static JSX, and correct conditional rendering"}
    return {"rendering": False, "reason": "the rendering idiom is not satisfied"}
def react_performance_patterns_js_microperf_decision(ok: bool) -> dict:
    """Decide the js_microperf decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"js_microperf": bool, "reason": str}``.
    """
    if ok:
        return {"js_microperf": True, "reason": "Improve JS micro-perf with Map/Set lookups, batched DOM changes, and flatMap over filter+map"}
    return {"js_microperf": False, "reason": "the js_microperf idiom is not satisfied"}
def react_performance_patterns_advanced_decision(ok: bool) -> dict:
    """Decide the advanced decision.

    Grounded in the react_performance_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"advanced": bool, "reason": str}``.
    """
    if ok:
        return {"advanced": True, "reason": "Apply advanced patterns with stable refs, useEffectEvent, and event handler refs"}
    return {"advanced": False, "reason": "the advanced idiom is not satisfied"}
def react_performance_patterns_anti_sequential_await_waterfall_decision(clean: bool) -> dict:
    """Decide the react_performance_patterns anti-sequential_await_waterfall decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: independent awaits run sequentially instead of via Promise.all"}
    return {"clean": False, "reason": "anti-pattern present: independent awaits run sequentially instead of via Promise.all"}
def react_performance_patterns_anti_barrel_import_decision(clean: bool) -> dict:
    """Decide the react_performance_patterns anti-barrel_import decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: importing from a barrel index file instead of direct module paths"}
    return {"clean": False, "reason": "anti-pattern present: importing from a barrel index file instead of direct module paths"}
def react_performance_patterns_anti_mutable_module_state_decision(clean: bool) -> dict:
    """Decide the react_performance_patterns anti-mutable_module_state decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: mutable module-level state shared across requests on the server"}
    return {"clean": False, "reason": "anti-pattern present: mutable module-level state shared across requests on the server"}
def react_performance_patterns_anti_component_defined_in_component_decision(clean: bool) -> dict:
    """Decide the react_performance_patterns anti-component_defined_in_component decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: a component defined inside another component, defeating reconciliation"}
    return {"clean": False, "reason": "anti-pattern present: a component defined inside another component, defeating reconciliation"}
def react_performance_patterns_anti_nonprimitive_effect_deps_decision(clean: bool) -> dict:
    """Decide the react_performance_patterns anti-nonprimitive_effect_deps decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: useEffect with a non-primitive (object) dependency causing re-runs"}
    return {"clean": False, "reason": "anti-pattern present: useEffect with a non-primitive (object) dependency causing re-runs"}
def react_performance_patterns_anti_conditional_and_zero_render_decision(clean: bool) -> dict:
    """Decide the react_performance_patterns anti-conditional_and_zero_render decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: `&&` conditional that renders 0 as a text node"}
    return {"clean": False, "reason": "anti-pattern present: `&&` conditional that renders 0 as a text node"}


@dataclass(frozen=True)
class ReactPerfReview:
    """A deterministic React performance code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_react_performance_code(code: str) -> ReactPerfReview:
    """Review React performance code: classify the category, detect
    anti-patterns, recommend a technique."""
    area = classify_pattern_area(code)
    return ReactPerfReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ReactPerfReview) -> str:
    """Render the React performance code review report."""
    lines = ["# React Performance Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
