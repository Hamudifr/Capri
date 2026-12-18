"""Kotlin Ktor Patterns patterns core (S698).

Deterministic, stdlib-only model of ECC's `kotlin-ktor-patterns` skill: Ktor server patterns for routing DSL, plugins, authentication, Koin DI, kotlinx.serialization, WebSockets, and testApplication testing The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (blocking_in_routing, missing_serialization, plugin_bloat, auth_bypass, di_leaks, missing_test_app);
* ``KotlinKtorPatternsReview`` / ``review_kotlin_ktor_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ROUTING", "AREA_PLUGINS", "AREA_AUTH", "AREA_DI", "AREA_SERIALIZATION", "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KotlinKtorPatternsReview", "review_kotlin_ktor_patterns_code", "format_review",
"kotlin_ktor_patterns_patterns_routing_dsl_decision", "kotlin_ktor_patterns_patterns_plugins_decision", "kotlin_ktor_patterns_patterns_authentication_decision", "kotlin_ktor_patterns_patterns_dependency_injection_decision", "kotlin_ktor_patterns_patterns_serialization_decision", "kotlin_ktor_patterns_patterns_testing_decision", "kotlin_ktor_patterns_patterns_anti_blocking_in_routing_decision", "kotlin_ktor_patterns_patterns_anti_missing_serialization_decision", "kotlin_ktor_patterns_patterns_anti_plugin_bloat_decision", "kotlin_ktor_patterns_patterns_anti_auth_bypass_decision", "kotlin_ktor_patterns_patterns_anti_di_leaks_decision", "kotlin_ktor_patterns_patterns_anti_missing_test_app_decision", ]

AREA_ROUTING = "routing_dsl"
AREA_PLUGINS = "plugins"
AREA_AUTH = "authentication"
AREA_DI = "dependency_injection"
AREA_SERIALIZATION = "serialization"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROUTING: 'Routing DSL: route definitions, nesting, and middleware',
    AREA_PLUGINS: 'Plugins: server plugins, lifecycle, and configuration',
    AREA_AUTH: 'Authentication: auth plugins, principals, and session handling',
    AREA_DI: 'Dependency injection: Koin modules, scopes, and injection',
    AREA_SERIALIZATION: 'Serialization: kotlinx.serialization, DTOs, and JSON config',
    AREA_TESTING: 'Testing: testApplication, routing tests, and mock clients',
}

IDIOMS: Dict[str, str] = {
    AREA_ROUTING: 'Define routes using the routing DSL with nesting',
    AREA_PLUGINS: 'Configure server plugins for lifecycle and behavior',
    AREA_AUTH: 'Implement authentication with auth plugins and principals',
    AREA_DI: 'Inject dependencies through Koin modules and scopes',
    AREA_SERIALIZATION: 'Use kotlinx.serialization for DTOs and JSON',
    AREA_TESTING: 'Test with testApplication and mock clients',
}

ANTI_PATTERNS: Dict[str, str] = {
    'blocking_in_routing': 'Blocking calls in routing handlers',
    'missing_serialization': 'No typed serialization for DTOs',
    'plugin_bloat': 'Excessive plugins without purpose',
    'auth_bypass': 'Authentication bypass in routes',
    'di_leaks': 'Dependency injection scope leaks',
    'missing_test_app': 'No testApplication for routing tests',
}

def _check_blocking_in_routing(code: str) -> bool:
    if not re.search(r"blocking\ calls\ used\ in\ routing\ handlers", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnon-blocking\ calls\ in\ routing\ handlers\b", code, re.IGNORECASE)

def _check_missing_serialization(code: str) -> bool:
    if not re.search(r"dtos\ serialized\ without\ kotlinx.serialization\ or\ typed\ config", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdtos\ serialized\ through\ kotlinx.serialization\ with\ typed\ config\b", code, re.IGNORECASE)

def _check_plugin_bloat(code: str) -> bool:
    if not re.search(r"excessive\ plugins\ registered\ without\ clear\ purpose", code, re.IGNORECASE):
        return False
    return not re.search(r"\bplugins\ registered\ with\ clear\ purpose\ and\ lifecycle\b", code, re.IGNORECASE)

def _check_auth_bypass(code: str) -> bool:
    if not re.search(r"routes\ accessible\ without\ authentication\ enforcement", code, re.IGNORECASE):
        return False
    return not re.search(r"\broutes\ protected\ with\ authentication\ plugins\b", code, re.IGNORECASE)

def _check_di_leaks(code: str) -> bool:
    if not re.search(r"dependency\ injection\ scopes\ leaking\ across\ requests", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdependency\ injection\ scopes\ bound\ to\ request\ lifecycle\b", code, re.IGNORECASE)

def _check_missing_test_app(code: str) -> bool:
    if not re.search(r"routing\ tested\ without\ testApplication\ setup", code, re.IGNORECASE):
        return False
    return not re.search(r"\brouting\ tested\ with\ testApplication\ and\ mock\ clients\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'blocking_in_routing': _check_blocking_in_routing,
    'missing_serialization': _check_missing_serialization,
    'plugin_bloat': _check_plugin_bloat,
    'auth_bypass': _check_auth_bypass,
    'di_leaks': _check_di_leaks,
    'missing_test_app': _check_missing_test_app
}

_CLASSIFY_SIGNALS = {
    AREA_ROUTING: ['routing dsl', 'route definitions', 'nesting', 'middleware'],
    AREA_PLUGINS: ['server plugins', 'plugin lifecycle', 'plugin configuration'],
    AREA_AUTH: ['authentication', 'auth plugins', 'principals', 'session handling'],
    AREA_DI: ['dependency injection', 'koin modules', 'scopes', 'injection'],
    AREA_SERIALIZATION: ['serialization', 'kotlinx.serialization', 'dtos', 'json config'],
    AREA_TESTING: ['testing', 'testapplication', 'routing tests', 'mock clients'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ROUTING, AREA_PLUGINS, AREA_AUTH, AREA_DI, AREA_SERIALIZATION, AREA_TESTING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ROUTING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROUTING])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def kotlin_ktor_patterns_patterns_routing_dsl_decision(ok: bool) -> dict:
    """Decide the routing_dsl decision.

    Grounded in the kotlin_ktor_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing_dsl": bool, "reason": str}``.
    """
    if ok:
        return {"routing_dsl": True, "reason": "Define routes using the routing DSL with nesting"}
    return {"routing_dsl": False, "reason": "the routing_dsl idiom is not satisfied"}
def kotlin_ktor_patterns_patterns_plugins_decision(ok: bool) -> dict:
    """Decide the plugins decision.

    Grounded in the kotlin_ktor_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"plugins": bool, "reason": str}``.
    """
    if ok:
        return {"plugins": True, "reason": "Configure server plugins for lifecycle and behavior"}
    return {"plugins": False, "reason": "the plugins idiom is not satisfied"}
def kotlin_ktor_patterns_patterns_authentication_decision(ok: bool) -> dict:
    """Decide the authentication decision.

    Grounded in the kotlin_ktor_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"authentication": bool, "reason": str}``.
    """
    if ok:
        return {"authentication": True, "reason": "Implement authentication with auth plugins and principals"}
    return {"authentication": False, "reason": "the authentication idiom is not satisfied"}
def kotlin_ktor_patterns_patterns_dependency_injection_decision(ok: bool) -> dict:
    """Decide the dependency_injection decision.

    Grounded in the kotlin_ktor_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dependency_injection": bool, "reason": str}``.
    """
    if ok:
        return {"dependency_injection": True, "reason": "Inject dependencies through Koin modules and scopes"}
    return {"dependency_injection": False, "reason": "the dependency_injection idiom is not satisfied"}
def kotlin_ktor_patterns_patterns_serialization_decision(ok: bool) -> dict:
    """Decide the serialization decision.

    Grounded in the kotlin_ktor_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"serialization": bool, "reason": str}``.
    """
    if ok:
        return {"serialization": True, "reason": "Use kotlinx.serialization for DTOs and JSON"}
    return {"serialization": False, "reason": "the serialization idiom is not satisfied"}
def kotlin_ktor_patterns_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the kotlin_ktor_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Test with testApplication and mock clients"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def kotlin_ktor_patterns_patterns_anti_blocking_in_routing_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns_patterns anti-blocking_in_routing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Blocking calls in routing handlers"}
    return {"clean": False, "reason": "anti-pattern present: Blocking calls in routing handlers"}
def kotlin_ktor_patterns_patterns_anti_missing_serialization_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns_patterns anti-missing_serialization decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No typed serialization for DTOs"}
    return {"clean": False, "reason": "anti-pattern present: No typed serialization for DTOs"}
def kotlin_ktor_patterns_patterns_anti_plugin_bloat_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns_patterns anti-plugin_bloat decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Excessive plugins without purpose"}
    return {"clean": False, "reason": "anti-pattern present: Excessive plugins without purpose"}
def kotlin_ktor_patterns_patterns_anti_auth_bypass_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns_patterns anti-auth_bypass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Authentication bypass in routes"}
    return {"clean": False, "reason": "anti-pattern present: Authentication bypass in routes"}
def kotlin_ktor_patterns_patterns_anti_di_leaks_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns_patterns anti-di_leaks decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Dependency injection scope leaks"}
    return {"clean": False, "reason": "anti-pattern present: Dependency injection scope leaks"}
def kotlin_ktor_patterns_patterns_anti_missing_test_app_decision(clean: bool) -> dict:
    """Decide the kotlin_ktor_patterns_patterns anti-missing_test_app decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: No testApplication for routing tests"}
    return {"clean": False, "reason": "anti-pattern present: No testApplication for routing tests"}


@dataclass(frozen=True)
class KotlinKtorPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_kotlin_ktor_patterns_code(code: str) -> KotlinKtorPatternsReview:
    area = classify_pattern_area(code)
    return KotlinKtorPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KotlinKtorPatternsReview) -> str:
    lines = ["# Kotlin Ktor Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
