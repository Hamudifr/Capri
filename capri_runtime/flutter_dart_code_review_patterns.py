"""Flutter Dart code review patterns core (S595).

Deterministic, stdlib-only model of ECC's `flutter-dart-code-review`
skill: a library-agnostic Flutter/Dart code review checklist covering
widget best practices, state management patterns, Dart idioms,
performance, accessibility, security, and clean architecture. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> review area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (build logic, boolean flags, root setState, no dispose,
  unkeyed list, unsafe storage);
* ``FlutterDartCodeReviewReview`` / ``review_flutter_dart_code_review_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_WIDGETS", "AREA_DART", "AREA_STATE", "AREA_PERFORMANCE",
    "AREA_TESTING", "AREA_SECURITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FlutterDartCodeReviewReview", "review_flutter_dart_code_review_code",
    "format_review",
]

AREA_WIDGETS = "widget_practices"
AREA_DART = "dart_idioms"
AREA_STATE = "state_management"
AREA_PERFORMANCE = "performance"
AREA_TESTING = "testing"
AREA_SECURITY = "security"

PATTERN_AREAS: Dict[str, str] = {
    AREA_WIDGETS: "Widget practices: decomposition, const usage, key usage, theming, and build method complexity",
    AREA_DART: "Dart idioms: type safety, null safety, exception handling, async discipline, and Dart 3 patterns",
    AREA_STATE: "State management: architecture, immutability, reactivity, rebuild optimization, and disposal",
    AREA_PERFORMANCE: "Performance: unnecessary rebuilds, expensive build operations, image optimization, lazy loading",
    AREA_TESTING: "Testing: unit, widget, integration, and golden tests with isolation and coverage targets",
    AREA_SECURITY: "Security: secure storage, API key handling, input validation, and network security",
}

IDIOMS: Dict[str, str] = {
    AREA_WIDGETS: "Decompose widgets by rebuild boundary and keep build methods presentational",
    AREA_DART: "Enable strict analyzer settings and fix Dart language pitfalls at the source",
    AREA_STATE: "Keep business logic out of widgets and manage state with explicit, disposable lifecycles",
    AREA_PERFORMANCE: "Localize rebuilds and keep expensive work out of build methods",
    AREA_TESTING: "Test behavior with isolated, focused suites across unit, widget, and integration levels",
    AREA_SECURITY: "Store secrets in platform-secure storage and validate all input",
}


def _build_logic(code: str) -> bool:
    return bool(re.search(r"(?i)(build|widget|logic|network)", code)) and bool(
        re.search(r"(?i)(logic.*in.*build|network.*call.*in.*build|heavy.*work.*in.*build|build.*logic.*in.*widget)", code)
    ) and not bool(re.search(r"(?i)(build.*kept.*pure|work.*moved.*out.*of.*build)", code))


def _boolean_flags(code: str) -> bool:
    return bool(re.search(r"(?i)(state|boolean|flag|loading)", code)) and bool(
        re.search(r"(?i)(boolean.*flag.*soup|isloading.*iserror.*flags|boolean.*flags.*instead.*of.*sealed|boolean.*flags.*(multiple|several).*meanings)", code)
    ) and not bool(re.search(r"(?i)(sealed.*types.*used|impossible.*states.*unrepresentable)", code))


def _root_setstate(code: str) -> bool:
    return bool(re.search(r"(?i)(setstate|state|root|rebuild)", code)) and bool(
        re.search(r"(?i)(setstate.*at.*root|root.*widget.*setstate|state.*change.*at.*root|setstate.*called.*(from|at).*root)", code)
    ) and not bool(re.search(r"(?i)(setstate.*localized|state.*change.*localized)", code))


def _no_dispose(code: str) -> bool:
    return bool(re.search(r"(?i)(subscription|dispose|listen|close|timer)", code)) and bool(
        re.search(r"(?i)(subscription.*not.*cancelled|listen.*not.*cancelled.*in.*dispose|dispose.*missing|timer.*never.*disposed|timer.*not.*disposed)", code)
    ) and not bool(re.search(r"(?i)(subscriptions.*cancelled|dispose.*implemented)", code))


def _unkeyed_list(code: str) -> bool:
    return bool(re.search(r"(?i)(list|key|valuekey|grid)", code)) and bool(
        re.search(r"(?i)(list.*without.*key|no.*valuekey.*in.*list|unkeyed.*list.*items)", code)
    ) and not bool(re.search(r"(?i)(valuekey.*used|list.*keyed)", code))


def _unsafe_storage(code: str) -> bool:
    return bool(re.search(r"(?i)(storage|secret|token|credential|plaintext)", code)) and bool(
        re.search(r"(?i)(secret.*in.*plaintext.*storage|token.*stored.*plaintext|credential.*not.*secure.*storage|secret.*stored.*in.*plain.?text|secrets?.*plain.?text)", code)
    ) and not bool(re.search(r"(?i)(secure.*storage.*used|keychain.*or.*encryptedsharedpreferences)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "build_logic": "Putting business logic, network calls, or heavy computation in build methods",
    "boolean_flags": "Modeling state with boolean flag soup instead of sealed types or explicit states",
    "root_setstate": "Calling setState at the root widget instead of localizing state changes",
    "no_dispose": "Leaving subscriptions, timers, or controllers uncancelled in dispose",
    "unkeyed_list": "Building lists or grids without ValueKey, breaking state across reorders",
    "unsafe_storage": "Storing secrets or tokens in plaintext instead of platform-secure storage",
}

_ANTI_CHECKS = {
    "build_logic": _build_logic,
    "boolean_flags": _boolean_flags,
    "root_setstate": _root_setstate,
    "no_dispose": _no_dispose,
    "unkeyed_list": _unkeyed_list,
    "unsafe_storage": _unsafe_storage,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_WIDGETS: ("widget", "const", "key", "theme", "widget tree"),
        AREA_DART: ("dart", "type", "null safety", "async", "idiom", "analyzer"),
        AREA_STATE: ("state management", "state", "bloc", "riverpod", "provider", "immutable"),
        AREA_PERFORMANCE: ("performance", "rebuild", "repaint", "image", "lazy", "listview"),
        AREA_TESTING: ("test", "widget test", "integration", "golden", "coverage"),
        AREA_SECURITY: ("security", "secret", "token", "storage", "validation", "https"),
    }
    for area in (AREA_WIDGETS, AREA_DART, AREA_STATE,
                 AREA_PERFORMANCE, AREA_TESTING, AREA_SECURITY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_WIDGETS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_WIDGETS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class FlutterDartCodeReviewReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_flutter_dart_code_review_code(code: str) -> FlutterDartCodeReviewReview:
    area = classify_pattern_area(code)
    return FlutterDartCodeReviewReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FlutterDartCodeReviewReview) -> str:
    lines = [
        "# Flutter Dart Code Review Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
