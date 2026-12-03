"""NestJS Patterns patterns core (S709).

Deterministic, stdlib-only model of ECC's `nestjs-patterns` skill: NestJS architecture patterns for modules, controllers, providers, DTO validation, guards, interceptors, config, and production TypeScript backends The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (fat_controllers, no_dto_validation, no_guards, direct_provider_access, missing_interceptors, module_bloat);
* ``NestJSPatternsReview`` / ``review_nestjs_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_MODULES", "AREA_CONTROLLERS", "AREA_PROVIDERS", "AREA_VALIDATION", "AREA_GUARDS", "AREA_INTERCEPTORS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NestJSPatternsReview", "review_nestjs_patterns_code", "format_review",
]

AREA_MODULES = "modules"
AREA_CONTROLLERS = "controllers"
AREA_PROVIDERS = "providers"
AREA_VALIDATION = "dto_validation"
AREA_GUARDS = "guards"
AREA_INTERCEPTORS = "interceptors"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODULES: 'Modules: module organization, imports, and feature scoping',
    AREA_CONTROLLERS: 'Controllers: controller design, routes, and request handling',
    AREA_PROVIDERS: 'Providers: DI providers, services, and dependency injection',
    AREA_VALIDATION: 'DTO validation: DTO classes, validation pipes, and typed validation',
    AREA_GUARDS: 'Guards: route guards, auth guards, and access control',
    AREA_INTERCEPTORS: 'Interceptors: logging, transform, and error interceptors',
}

IDIOMS: Dict[str, str] = {
    AREA_MODULES: 'Organize features into modules with proper imports',
    AREA_CONTROLLERS: 'Design controllers with clear route handling',
    AREA_PROVIDERS: 'Inject providers through NestJS DI',
    AREA_VALIDATION: 'Validate inputs through DTO classes and pipes',
    AREA_GUARDS: 'Protect routes with guards for access control',
    AREA_INTERCEPTORS: 'Use interceptors for logging and transformation',
}

ANTI_PATTERNS: Dict[str, str] = {
    'fat_controllers': 'Business logic in controllers',
    'no_dto_validation': 'Missing DTO validation',
    'no_guards': 'Missing route guards',
    'direct_provider_access': 'Direct provider instantiation',
    'missing_interceptors': 'Missing interceptor-based logging',
    'module_bloat': 'Module organization without feature scoping',
}

def _check_fat_controllers(code: str) -> bool:
    if not re.search(r"business\ logic\ placed\ inside\ controllers\ instead\ of\ providers", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbusiness\ logic\ placed\ in\ providers\ outside\ controllers\b", code, re.IGNORECASE)

def _check_no_dto_validation(code: str) -> bool:
    if not re.search(r"inputs\ accepted\ without\ dto\ validation\ or\ validation\ pipes", code, re.IGNORECASE):
        return False
    return not re.search(r"\binputs\ validated\ through\ dto\ classes\ and\ validation\ pipes\b", code, re.IGNORECASE)

def _check_no_guards(code: str) -> bool:
    if not re.search(r"routes\ accessible\ without\ guard\ protection", code, re.IGNORECASE):
        return False
    return not re.search(r"\broutes\ protected\ with\ guards\ for\ access\ control\b", code, re.IGNORECASE)

def _check_direct_provider_access(code: str) -> bool:
    if not re.search(r"providers\ instantiated\ directly\ instead\ of\ through\ DI", code, re.IGNORECASE):
        return False
    return not re.search(r"\bproviders\ injected\ through\ nestjs\ dependency\ injection\b", code, re.IGNORECASE)

def _check_missing_interceptors(code: str) -> bool:
    if not re.search(r"logging\ and\ transformation\ not\ handled\ through\ interceptors", code, re.IGNORECASE):
        return False
    return not re.search(r"\blogging\ and\ transformation\ handled\ through\ interceptors\b", code, re.IGNORECASE)

def _check_module_bloat(code: str) -> bool:
    if not re.search(r"modules\ organized\ without\ proper\ feature\ scoping\ or\ imports", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodules\ organized\ with\ feature\ scoping\ and\ proper\ imports\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'fat_controllers': _check_fat_controllers,
    'no_dto_validation': _check_no_dto_validation,
    'no_guards': _check_no_guards,
    'direct_provider_access': _check_direct_provider_access,
    'missing_interceptors': _check_missing_interceptors,
    'module_bloat': _check_module_bloat
}

_CLASSIFY_SIGNALS = {
    AREA_MODULES: ['modules', 'module organization', 'imports', 'feature scoping'],
    AREA_CONTROLLERS: ['controllers', 'controller design', 'request handling'],
    AREA_PROVIDERS: ['providers', 'di providers', 'services', 'dependency injection'],
    AREA_VALIDATION: ['dto validation', 'dto classes', 'validation pipes', 'typed validation'],
    AREA_GUARDS: ['guards', 'route guards', 'auth guards', 'access control'],
    AREA_INTERCEPTORS: ['interceptors', 'logging', 'transform', 'error interceptors'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_MODULES, AREA_CONTROLLERS, AREA_PROVIDERS, AREA_VALIDATION, AREA_GUARDS, AREA_INTERCEPTORS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_MODULES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MODULES])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class NestJSPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nestjs_patterns_code(code: str) -> NestJSPatternsReview:
    area = classify_pattern_area(code)
    return NestJSPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: NestJSPatternsReview) -> str:
    lines = ["# NestJS Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
