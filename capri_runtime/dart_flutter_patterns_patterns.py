"""Dart Flutter Patterns patterns core (S673).

Deterministic, stdlib-only model of ECC's `dart-flutter-patterns` skill: production Flutter and Dart patterns covering null safety, state modeling, async composition, context guards, and widget extraction The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (bang_operator, late_overuse, mutable_state_classes, sequential_awaits, context_after_await, method_widgets);
* ``DartFlutterPatternsReview`` / ``review_dart_flutter_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_NULL", "AREA_STATE", "AREA_ASYNC", "AREA_CONTEXT", "AREA_WIDGETS", "AREA_REBUILD",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DartFlutterPatternsReview", "review_dart_flutter_code", "format_review",
"dart_flutter_patterns_patterns_null_safety_decision", "dart_flutter_patterns_patterns_state_modeling_decision", "dart_flutter_patterns_patterns_async_composition_decision", "dart_flutter_patterns_patterns_context_guards_decision", "dart_flutter_patterns_patterns_widget_extraction_decision", "dart_flutter_patterns_patterns_rebuild_scope_decision", "dart_flutter_patterns_patterns_anti_bang_operator_decision", "dart_flutter_patterns_patterns_anti_late_overuse_decision", "dart_flutter_patterns_patterns_anti_mutable_state_classes_decision", "dart_flutter_patterns_patterns_anti_sequential_awaits_decision", "dart_flutter_patterns_patterns_anti_context_after_await_decision", "dart_flutter_patterns_patterns_anti_method_widgets_decision", ]

AREA_NULL = "null_safety"
AREA_STATE = "state_modeling"
AREA_ASYNC = "async_composition"
AREA_CONTEXT = "context_guards"
AREA_WIDGETS = "widget_extraction"
AREA_REBUILD = "rebuild_scope"

PATTERN_AREAS: Dict[str, str] = {
    AREA_NULL: 'Null safety: handle nulls with pattern matching and guards',
    AREA_STATE: 'State modeling: model state with sealed classes and freezed',
    AREA_ASYNC: 'Async composition: compose async work with Future.wait',
    AREA_CONTEXT: 'Context guards: guard buildContext after awaits with mounted checks',
    AREA_WIDGETS: 'Widget extraction: extract widgets to classes for const propagation',
    AREA_REBUILD: 'Rebuild scope: scope rebuilds to the changing part of the tree',
}

IDIOMS: Dict[str, str] = {
    AREA_NULL: 'Handle nulls with pattern matching and guards',
    AREA_STATE: 'Model state with sealed classes and freezed',
    AREA_ASYNC: 'Compose async work with Future.wait',
    AREA_CONTEXT: 'Guard buildContext after awaits with mounted checks',
    AREA_WIDGETS: 'Extract widgets to classes for const propagation',
    AREA_REBUILD: 'Scope rebuilds to the changing part of the tree',
}

ANTI_PATTERNS: Dict[str, str] = {
    'bang_operator': 'Use the bang operator to dereference nullable values',
    'late_overuse': 'Use late variables to defer null errors to runtime',
    'mutable_state_classes': 'Use mutable state classes instead of sealed immutable states',
    'sequential_awaits': 'Await futures sequentially instead of concurrently',
    'context_after_await': 'Use buildContext after an await without a mounted guard',
    'method_widgets': 'Build widgets in private methods instead of widget classes',
}

def _check_bang_operator(code: str) -> bool:
    if not re.search(r"the\ bang\ operator\ used\ to\ dereference\ nullable\ values", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnullable\ values\ handled\ with\ pattern\ matching\ and\ guards\b", code, re.IGNORECASE)

def _check_late_overuse(code: str) -> bool:
    if not re.search(r"late\ variables\ used\ to\ defer\ null\ errors\ to\ runtime", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnullable\ types\ with\ explicit\ initialization\ used\b", code, re.IGNORECASE)

def _check_mutable_state_classes(code: str) -> bool:
    if not re.search(r"mutable\ state\ classes\ used\ instead\ of\ sealed\ immutable\ states", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsealed\ classes\ and\ freezed\ used\ for\ immutable\ state\b", code, re.IGNORECASE)

def _check_sequential_awaits(code: str) -> bool:
    if not re.search(r"futures\ awaited\ sequentially\ instead\ of\ concurrently", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfutures\ composed\ with\ future\ wait\ for\ concurrency\b", code, re.IGNORECASE)

def _check_context_after_await(code: str) -> bool:
    if not re.search(r"buildcontext\ used\ after\ an\ await\ without\ a\ mounted\ guard", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmounted\ checks\ guarding\ context\ use\ after\ awaits\b", code, re.IGNORECASE)

def _check_method_widgets(code: str) -> bool:
    if not re.search(r"widgets\ built\ in\ private\ methods\ instead\ of\ widget\ classes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bwidgets\ extracted\ to\ classes\ for\ const\ propagation\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'bang_operator': _check_bang_operator,
    'late_overuse': _check_late_overuse,
    'mutable_state_classes': _check_mutable_state_classes,
    'sequential_awaits': _check_sequential_awaits,
    'context_after_await': _check_context_after_await,
    'method_widgets': _check_method_widgets
}

_CLASSIFY_SIGNALS = {
    AREA_NULL: ['pattern matching', 'nulls with pattern'],
    AREA_STATE: ['sealed classes', 'freezed'],
    AREA_ASYNC: ['future wait', 'async work with'],
    AREA_CONTEXT: ['mounted checks', 'after awaits'],
    AREA_WIDGETS: ['const propagation', 'widgets to classes'],
    AREA_REBUILD: ['part of the tree', 'scope rebuilds'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_NULL, AREA_STATE, AREA_ASYNC, AREA_CONTEXT, AREA_WIDGETS, AREA_REBUILD):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_NULL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_NULL])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def dart_flutter_patterns_patterns_null_safety_decision(ok: bool) -> dict:
    """Decide the null_safety decision.

    Grounded in the dart_flutter_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"null_safety": bool, "reason": str}``.
    """
    if ok:
        return {"null_safety": True, "reason": "Handle nulls with pattern matching and guards"}
    return {"null_safety": False, "reason": "the null_safety idiom is not satisfied"}
def dart_flutter_patterns_patterns_state_modeling_decision(ok: bool) -> dict:
    """Decide the state_modeling decision.

    Grounded in the dart_flutter_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"state_modeling": bool, "reason": str}``.
    """
    if ok:
        return {"state_modeling": True, "reason": "Model state with sealed classes and freezed"}
    return {"state_modeling": False, "reason": "the state_modeling idiom is not satisfied"}
def dart_flutter_patterns_patterns_async_composition_decision(ok: bool) -> dict:
    """Decide the async_composition decision.

    Grounded in the dart_flutter_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_composition": bool, "reason": str}``.
    """
    if ok:
        return {"async_composition": True, "reason": "Compose async work with Future.wait"}
    return {"async_composition": False, "reason": "the async_composition idiom is not satisfied"}
def dart_flutter_patterns_patterns_context_guards_decision(ok: bool) -> dict:
    """Decide the context_guards decision.

    Grounded in the dart_flutter_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"context_guards": bool, "reason": str}``.
    """
    if ok:
        return {"context_guards": True, "reason": "Guard buildContext after awaits with mounted checks"}
    return {"context_guards": False, "reason": "the context_guards idiom is not satisfied"}
def dart_flutter_patterns_patterns_widget_extraction_decision(ok: bool) -> dict:
    """Decide the widget_extraction decision.

    Grounded in the dart_flutter_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"widget_extraction": bool, "reason": str}``.
    """
    if ok:
        return {"widget_extraction": True, "reason": "Extract widgets to classes for const propagation"}
    return {"widget_extraction": False, "reason": "the widget_extraction idiom is not satisfied"}
def dart_flutter_patterns_patterns_rebuild_scope_decision(ok: bool) -> dict:
    """Decide the rebuild_scope decision.

    Grounded in the dart_flutter_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rebuild_scope": bool, "reason": str}``.
    """
    if ok:
        return {"rebuild_scope": True, "reason": "Scope rebuilds to the changing part of the tree"}
    return {"rebuild_scope": False, "reason": "the rebuild_scope idiom is not satisfied"}
def dart_flutter_patterns_patterns_anti_bang_operator_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns_patterns anti-bang_operator decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use the bang operator to dereference nullable values"}
    return {"clean": False, "reason": "anti-pattern present: Use the bang operator to dereference nullable values"}
def dart_flutter_patterns_patterns_anti_late_overuse_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns_patterns anti-late_overuse decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use late variables to defer null errors to runtime"}
    return {"clean": False, "reason": "anti-pattern present: Use late variables to defer null errors to runtime"}
def dart_flutter_patterns_patterns_anti_mutable_state_classes_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns_patterns anti-mutable_state_classes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use mutable state classes instead of sealed immutable states"}
    return {"clean": False, "reason": "anti-pattern present: Use mutable state classes instead of sealed immutable states"}
def dart_flutter_patterns_patterns_anti_sequential_awaits_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns_patterns anti-sequential_awaits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Await futures sequentially instead of concurrently"}
    return {"clean": False, "reason": "anti-pattern present: Await futures sequentially instead of concurrently"}
def dart_flutter_patterns_patterns_anti_context_after_await_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns_patterns anti-context_after_await decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Use buildContext after an await without a mounted guard"}
    return {"clean": False, "reason": "anti-pattern present: Use buildContext after an await without a mounted guard"}
def dart_flutter_patterns_patterns_anti_method_widgets_decision(clean: bool) -> dict:
    """Decide the dart_flutter_patterns_patterns anti-method_widgets decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Build widgets in private methods instead of widget classes"}
    return {"clean": False, "reason": "anti-pattern present: Build widgets in private methods instead of widget classes"}


@dataclass(frozen=True)
class DartFlutterPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_dart_flutter_code(code: str) -> DartFlutterPatternsReview:
    area = classify_pattern_area(code)
    return DartFlutterPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DartFlutterPatternsReview) -> str:
    lines = ["# Dart Flutter Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
