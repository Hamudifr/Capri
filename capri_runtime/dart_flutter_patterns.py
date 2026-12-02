"""Dart / Flutter patterns core (S387).

Deterministic, stdlib-only model of ECC's `dart-flutter-patterns` skill:
production-ready Dart and Flutter patterns for null safety, immutable state
with Freezed, async composition, widget architecture, state management
(BLoC/Riverpod/Provider), GoRouter navigation, Dio networking, error
handling, and testing. The skill ships code examples and prose; the adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Dart/Flutter
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (bang operator, `late` overuse, BuildContext after await
  without a mounted guard, widget-as-private-method, unscoped rebuilds);
* ``DartReview`` / ``review_dart_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Dart/Flutter build is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_NULL", "AREA_IMMUTABLE", "AREA_ASYNC", "AREA_WIDGET",
    "AREA_STATE", "AREA_NAVIGATION", "AREA_NETWORKING", "AREA_ERRORS",
    "AREA_TESTING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DartReview", "review_dart_code", "format_review",
]

AREA_NULL = "null_safety"
AREA_IMMUTABLE = "immutable_state"
AREA_ASYNC = "async_composition"
AREA_WIDGET = "widget_architecture"
AREA_STATE = "state_management"
AREA_NAVIGATION = "navigation"
AREA_NETWORKING = "networking"
AREA_ERRORS = "error_handling"
AREA_TESTING = "testing"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NULL: "null safety: ?./??/pattern matching, avoid ! and late",
    AREA_IMMUTABLE: "sealed classes, Freezed, copyWith immutable state",
    AREA_ASYNC: "Future.wait, streams, BuildContext-after-await safety",
    AREA_WIDGET: "extract to classes, const propagation, scoped rebuilds",
    AREA_STATE: "BLoC/Cubit, Riverpod notifiers and derived providers",
    AREA_NAVIGATION: "GoRouter with reactive auth guards",
    AREA_NETWORKING: "Dio with interceptors, token refresh retry guard",
    AREA_ERRORS: "global error capture, ErrorWidget.builder",
    AREA_TESTING: "unit, BLoC, and widget tests with fakes",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_NULL: "Prefer ?./?? and Dart 3 pattern matching over the ! bang operator; use late only when init is guaranteed",
    AREA_IMMUTABLE: "Use sealed classes and Freezed with copyWith for immutable state and exhaustive switches",
    AREA_ASYNC: "Use Future.wait for concurrent work and always guard BuildContext with mounted after await",
    AREA_WIDGET: "Extract widgets to classes (not methods) and propagate const to limit rebuilds",
    AREA_STATE: "Use BLoC/Cubit events or Riverpod notifiers/derived providers for state management",
    AREA_NAVIGATION: "Use GoRouter with refreshListenable for reactive auth redirect guards",
    AREA_NETWORKING: "Use Dio with interceptors and a one-time token-refresh retry guard",
    AREA_ERRORS: "Capture errors globally in main() and set a production ErrorWidget.builder",
    AREA_TESTING: "Write unit, BLoC, and widget tests using fakes over mocks",
}

# Anti-pattern -> detection predicate over code text.
def _bang_operator(code: str) -> bool:
    return "!." in code or bool(re.search(r"\bas\s+\w+\s+!", code))


def _late_overuse(code: str) -> bool:
    return bool(re.search(r"\blate\s+(?!final)\w", code))


def _context_after_await(code: str) -> bool:
    return "await" in code and "context." in code and "mounted" not in code


def _widget_as_method(code: str) -> bool:
    return bool(re.search(r"(?m)^\s*Widget\s+_build\w*\s*\(", code))


def _unscoped_rebuilds(code: str) -> bool:
    return "ConsumerWidget" in code and "ref.watch" in code


ANTI_PATTERNS: Dict[str, str] = {
    "bang_operator": "! bang operator crashing on null instead of ?./??/pattern matching",
    "late_overuse": "late overuse deferring null errors to runtime",
    "context_after_await": "BuildContext used after await without a mounted guard",
    "widget_as_method": "widget built via a private method instead of a class (blocks const/reuse)",
    "unscoped_rebuilds": "ref.watch in a parent widget causing unscoped rebuilds",
}
_ANTI_CHECKS = {
    "bang_operator": _bang_operator,
    "late_overuse": _late_overuse,
    "context_after_await": _context_after_await,
    "widget_as_method": _widget_as_method,
    "unscoped_rebuilds": _unscoped_rebuilds,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Dart/Flutter pattern area.

    Matches keyword signals; defaults to null_safety for unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_NULL: ("null", "safe call", "bang", "nullable", "pattern matching", "late"),
        AREA_IMMUTABLE: ("immutable", "sealed", "freezed", "copywith", "state hierarchy"),
        AREA_ASYNC: ("async", "await", "future.wait", "stream", "buildcontext after await", "mounted"),
        AREA_WIDGET: ("widget architecture", "extract to class", "scoped rebuild", "const propagation", "build method", "consumerwidget"),
        AREA_STATE: ("state management", "bloc ", "cubit", "riverpod", "provider", "notifier", "derived provider", "blocbuilder"),
        AREA_NAVIGATION: ("navigation", "gorouter", "redirect", "route", "auth guard", "refreshlistenable"),
        AREA_NETWORKING: ("networking", "dio", "interceptor", "token refresh", "http", "baseurl"),
        AREA_ERRORS: ("error handling", "errorwidget", "global error", "crashlytics", "onerror"),
        AREA_TESTING: ("testing", "unit test", "bloctest", "testwidgets", "fake", "widget test"),
    }
    for area in (AREA_NULL, AREA_IMMUTABLE, AREA_ASYNC, AREA_WIDGET,
                 AREA_STATE, AREA_NAVIGATION, AREA_NETWORKING, AREA_ERRORS,
                 AREA_TESTING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_NULL


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_NULL])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Dart/Flutter anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DartReview:
    """A deterministic Dart/Flutter code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dart_code(code: str) -> DartReview:
    """Review Dart/Flutter code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return DartReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DartReview) -> str:
    """Render the Dart/Flutter code review report."""
    lines = ["# Dart/Flutter Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
