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
]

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
