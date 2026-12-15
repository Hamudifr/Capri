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
"dart_flutter_patterns_null_safety_decision", "dart_flutter_patterns_immutable_state_decision", "dart_flutter_patterns_async_composition_decision", "dart_flutter_patterns_widget_architecture_decision", "dart_flutter_patterns_state_management_decision", "dart_flutter_patterns_navigation_decision", "dart_flutter_patterns_networking_decision", "dart_flutter_patterns_error_handling_decision", "dart_flutter_patterns_testing_decision", "dart_flutter_patterns_anti_bang_operator_decision", "dart_flutter_patterns_anti_late_overuse_decision", "dart_flutter_patterns_anti_context_after_await_decision", "dart_flutter_patterns_anti_widget_as_method_decision", "dart_flutter_patterns_anti_unscoped_rebuilds_decision", ]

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


def dart_flutter_patterns_null_safety_decision(ok: bool) -> dict:
    """Decide the null_safety decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"null_safety": bool, "reason": str}``.
    """
    if ok:
        return {"null_safety": True, "reason": "Prefer ?./?? and Dart 3 pattern matching over the ! bang operator; use late only when init is guaranteed"}
    return {"null_safety": False, "reason": "the null_safety idiom is not satisfied"}
def dart_flutter_patterns_immutable_state_decision(ok: bool) -> dict:
    """Decide the immutable_state decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"immutable_state": bool, "reason": str}``.
    """
    if ok:
        return {"immutable_state": True, "reason": "Use sealed classes and Freezed with copyWith for immutable state and exhaustive switches"}
    return {"immutable_state": False, "reason": "the immutable_state idiom is not satisfied"}
def dart_flutter_patterns_async_composition_decision(ok: bool) -> dict:
    """Decide the async_composition decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_composition": bool, "reason": str}``.
    """
    if ok:
        return {"async_composition": True, "reason": "Use Future.wait for concurrent work and always guard BuildContext with mounted after await"}
    return {"async_composition": False, "reason": "the async_composition idiom is not satisfied"}
def dart_flutter_patterns_widget_architecture_decision(ok: bool) -> dict:
    """Decide the widget_architecture decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"widget_architecture": bool, "reason": str}``.
    """
    if ok:
        return {"widget_architecture": True, "reason": "Extract widgets to classes (not methods) and propagate const to limit rebuilds"}
    return {"widget_architecture": False, "reason": "the widget_architecture idiom is not satisfied"}
def dart_flutter_patterns_state_management_decision(ok: bool) -> dict:
    """Decide the state_management decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_management": bool, "reason": str}``.
    """
    if ok:
        return {"state_management": True, "reason": "Use BLoC/Cubit events or Riverpod notifiers/derived providers for state management"}
    return {"state_management": False, "reason": "the state_management idiom is not satisfied"}
def dart_flutter_patterns_navigation_decision(ok: bool) -> dict:
    """Decide the navigation decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"navigation": bool, "reason": str}``.
    """
    if ok:
        return {"navigation": True, "reason": "Use GoRouter with refreshListenable for reactive auth redirect guards"}
    return {"navigation": False, "reason": "the navigation idiom is not satisfied"}
def dart_flutter_patterns_networking_decision(ok: bool) -> dict:
    """Decide the networking decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"networking": bool, "reason": str}``.
    """
    if ok:
        return {"networking": True, "reason": "Use Dio with interceptors and a one-time token-refresh retry guard"}
    return {"networking": False, "reason": "the networking idiom is not satisfied"}
def dart_flutter_patterns_error_handling_decision(ok: bool) -> dict:
    """Decide the error_handling decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_handling": bool, "reason": str}``.
    """
    if ok:
        return {"error_handling": True, "reason": "Capture errors globally in main() and set a production ErrorWidget.builder"}
    return {"error_handling": False, "reason": "the error_handling idiom is not satisfied"}
def dart_flutter_patterns_testing_decision(ok: bool) -> dict:
    """Decide the testing decision.

    Grounded in the dart_flutter_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"testing": bool, "reason": str}``.
    """
    if ok:
        return {"testing": True, "reason": "Write unit, BLoC, and widget tests using fakes over mocks"}
    return {"testing": False, "reason": "the testing idiom is not satisfied"}
def dart_flutter_patterns_anti_bang_operator_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns anti-bang_operator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ! bang operator crashing on null instead of ?./??/pattern matching"}
    return {"clean": False, "reason": "anti-pattern present: ! bang operator crashing on null instead of ?./??/pattern matching"}
def dart_flutter_patterns_anti_late_overuse_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns anti-late_overuse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: late overuse deferring null errors to runtime"}
    return {"clean": False, "reason": "anti-pattern present: late overuse deferring null errors to runtime"}
def dart_flutter_patterns_anti_context_after_await_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns anti-context_after_await decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: BuildContext used after await without a mounted guard"}
    return {"clean": False, "reason": "anti-pattern present: BuildContext used after await without a mounted guard"}
def dart_flutter_patterns_anti_widget_as_method_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns anti-widget_as_method decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: widget built via a private method instead of a class (blocks const/reuse)"}
    return {"clean": False, "reason": "anti-pattern present: widget built via a private method instead of a class (blocks const/reuse)"}
def dart_flutter_patterns_anti_unscoped_rebuilds_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns anti-unscoped_rebuilds decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ref.watch in a parent widget causing unscoped rebuilds"}
    return {"clean": False, "reason": "anti-pattern present: ref.watch in a parent widget causing unscoped rebuilds"}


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
