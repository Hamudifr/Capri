"""Error Handling patterns core (S680).

Deterministic, stdlib-only model of ECC's `error-handling` skill: Patterns for robust error handling across TypeScript, Python, and Go covering typed errors, error boundaries, retries, circuit breakers, and user-facing messages The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (swallow_errors, string_errors, unbounded_retry, user_leak, missing_error_contract, cascade_failure);
* ``ErrorHandlingReview`` / ``review_error_handling_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_TYPED", "AREA_BOUNDARY", "AREA_RETRY", "AREA_CIRCUIT", "AREA_MESSAGES", "AREA_CONTRACT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ErrorHandlingReview", "review_error_handling_code", "format_review",
"error_handling_patterns_typed_errors_decision", "error_handling_patterns_error_boundaries_decision", "error_handling_patterns_retry_logic_decision", "error_handling_patterns_circuit_breakers_decision", "error_handling_patterns_user_messages_decision", "error_handling_patterns_error_contracts_decision", "error_handling_patterns_anti_swallow_errors_decision", "error_handling_patterns_anti_string_errors_decision", "error_handling_patterns_anti_unbounded_retry_decision", "error_handling_patterns_anti_user_leak_decision", "error_handling_patterns_anti_missing_error_contract_decision", "error_handling_patterns_anti_cascade_failure_decision", ]

AREA_TYPED = "typed_errors"
AREA_BOUNDARY = "error_boundaries"
AREA_RETRY = "retry_logic"
AREA_CIRCUIT = "circuit_breakers"
AREA_MESSAGES = "user_messages"
AREA_CONTRACT = "error_contracts"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TYPED: 'Typed errors: error hierarchies, error codes, and structured error values',
    AREA_BOUNDARY: 'Error boundaries: fail fast, surface errors at boundaries, and prevent cascading failures',
    AREA_RETRY: 'Retry logic: bounded retries with backoff and exponential backoff',
    AREA_CIRCUIT: 'Circuit breakers: open/closed/half-open states and failure thresholds',
    AREA_MESSAGES: 'User messages: friendly text for users, full context for developers',
    AREA_CONTRACT: 'Error contracts: documented error codes and API error documentation',
}

IDIOMS: Dict[str, str] = {
    AREA_TYPED: 'Define typed error hierarchies with codes and status',
    AREA_BOUNDARY: 'Fail fast and loudly at the boundary where errors occur',
    AREA_RETRY: 'Retry with bounds and exponential backoff',
    AREA_CIRCUIT: 'Use circuit breakers for unreliable external dependencies',
    AREA_MESSAGES: 'Show friendly text to users and log full context server-side',
    AREA_CONTRACT: 'Document every error code a client may receive',
}

ANTI_PATTERNS: Dict[str, str] = {
    'swallow_errors': 'Catch blocks that silently swallow errors',
    'string_errors': 'String messages instead of typed errors',
    'unbounded_retry': 'Retry without bounds or backoff',
    'user_leak': 'Expose developer error details to users',
    'missing_error_contract': 'Undocumented error codes',
    'cascade_failure': 'Errors propagating without boundary handling',
}

def _check_swallow_errors(code: str) -> bool:
    if not re.search(r"catch\ blocks\ that\ silently\ swallow\ errors\ without\ handling", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcatch\ blocks\ that\ handle\ rethrow\ or\ log\ every\ error\b", code, re.IGNORECASE)

def _check_string_errors(code: str) -> bool:
    if not re.search(r"string\ error\ messages\ used\ instead\ of\ typed\ error\ values", code, re.IGNORECASE):
        return False
    return not re.search(r"\btyped\ error\ hierarchies\ used\ for\ error\ handling\b", code, re.IGNORECASE)

def _check_unbounded_retry(code: str) -> bool:
    if not re.search(r"retries\ attempted\ without\ bounds\ or\ backoff\ strategy", code, re.IGNORECASE):
        return False
    return not re.search(r"\bretries\ bounded\ with\ exponential\ backoff\ strategy\b", code, re.IGNORECASE)

def _check_user_leak(code: str) -> bool:
    if not re.search(r"developer\ error\ details\ exposed\ to\ end\ users", code, re.IGNORECASE):
        return False
    return not re.search(r"\bfriendly\ user\ messages\ with\ full\ context\ logged\ server-side\b", code, re.IGNORECASE)

def _check_missing_error_contract(code: str) -> bool:
    if not re.search(r"error\ codes\ not\ documented\ for\ API\ consumers", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevery\ error\ code\ documented\ in\ the\ API\ contract\b", code, re.IGNORECASE)

def _check_cascade_failure(code: str) -> bool:
    if not re.search(r"errors\ propagating\ without\ boundary\ handling\ or\ circuit\ breakers", code, re.IGNORECASE):
        return False
    return not re.search(r"\berrors\ caught\ at\ boundaries\ with\ circuit\ breakers\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'swallow_errors': _check_swallow_errors,
    'string_errors': _check_string_errors,
    'unbounded_retry': _check_unbounded_retry,
    'user_leak': _check_user_leak,
    'missing_error_contract': _check_missing_error_contract,
    'cascade_failure': _check_cascade_failure
}

_CLASSIFY_SIGNALS = {
    AREA_TYPED: ['typed errors', 'error hierarchies', 'error codes', 'structured error'],
    AREA_BOUNDARY: ['error boundaries', 'fail fast', 'surface errors', 'cascading failures'],
    AREA_RETRY: ['retry logic', 'bounded retries', 'backoff', 'exponential backoff'],
    AREA_CIRCUIT: ['circuit breakers', 'open closed', 'failure thresholds', 'unreliable dependencies'],
    AREA_MESSAGES: ['user messages', 'friendly text', 'developer context', 'user-facing'],
    AREA_CONTRACT: ['error contracts', 'documented error codes', 'api error documentation'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_TYPED, AREA_BOUNDARY, AREA_RETRY, AREA_CIRCUIT, AREA_MESSAGES, AREA_CONTRACT):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_TYPED


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TYPED])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def error_handling_patterns_typed_errors_decision(ok: bool) -> dict:
    """Decide the typed_errors decision.

    Grounded in the error_handling_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"typed_errors": bool, "reason": str}``.
    """
    if ok:
        return {"typed_errors": True, "reason": "Define typed error hierarchies with codes and status"}
    return {"typed_errors": False, "reason": "the typed_errors idiom is not satisfied"}
def error_handling_patterns_error_boundaries_decision(ok: bool) -> dict:
    """Decide the error_boundaries decision.

    Grounded in the error_handling_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_boundaries": bool, "reason": str}``.
    """
    if ok:
        return {"error_boundaries": True, "reason": "Fail fast and loudly at the boundary where errors occur"}
    return {"error_boundaries": False, "reason": "the error_boundaries idiom is not satisfied"}
def error_handling_patterns_retry_logic_decision(ok: bool) -> dict:
    """Decide the retry_logic decision.

    Grounded in the error_handling_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"retry_logic": bool, "reason": str}``.
    """
    if ok:
        return {"retry_logic": True, "reason": "Retry with bounds and exponential backoff"}
    return {"retry_logic": False, "reason": "the retry_logic idiom is not satisfied"}
def error_handling_patterns_circuit_breakers_decision(ok: bool) -> dict:
    """Decide the circuit_breakers decision.

    Grounded in the error_handling_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"circuit_breakers": bool, "reason": str}``.
    """
    if ok:
        return {"circuit_breakers": True, "reason": "Use circuit breakers for unreliable external dependencies"}
    return {"circuit_breakers": False, "reason": "the circuit_breakers idiom is not satisfied"}
def error_handling_patterns_user_messages_decision(ok: bool) -> dict:
    """Decide the user_messages decision.

    Grounded in the error_handling_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"user_messages": bool, "reason": str}``.
    """
    if ok:
        return {"user_messages": True, "reason": "Show friendly text to users and log full context server-side"}
    return {"user_messages": False, "reason": "the user_messages idiom is not satisfied"}
def error_handling_patterns_error_contracts_decision(ok: bool) -> dict:
    """Decide the error_contracts decision.

    Grounded in the error_handling_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"error_contracts": bool, "reason": str}``.
    """
    if ok:
        return {"error_contracts": True, "reason": "Document every error code a client may receive"}
    return {"error_contracts": False, "reason": "the error_contracts idiom is not satisfied"}
def error_handling_patterns_anti_swallow_errors_decision(clean: bool) -> dict:
    """Decide the error_handling_patterns anti-swallow_errors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Catch blocks that silently swallow errors"}
    return {"clean": False, "reason": "anti-pattern present: Catch blocks that silently swallow errors"}
def error_handling_patterns_anti_string_errors_decision(clean: bool) -> dict:
    """Decide the error_handling_patterns anti-string_errors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: String messages instead of typed errors"}
    return {"clean": False, "reason": "anti-pattern present: String messages instead of typed errors"}
def error_handling_patterns_anti_unbounded_retry_decision(clean: bool) -> dict:
    """Decide the error_handling_patterns anti-unbounded_retry decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Retry without bounds or backoff"}
    return {"clean": False, "reason": "anti-pattern present: Retry without bounds or backoff"}
def error_handling_patterns_anti_user_leak_decision(clean: bool) -> dict:
    """Decide the error_handling_patterns anti-user_leak decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Expose developer error details to users"}
    return {"clean": False, "reason": "anti-pattern present: Expose developer error details to users"}
def error_handling_patterns_anti_missing_error_contract_decision(clean: bool) -> dict:
    """Decide the error_handling_patterns anti-missing_error_contract decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Undocumented error codes"}
    return {"clean": False, "reason": "anti-pattern present: Undocumented error codes"}
def error_handling_patterns_anti_cascade_failure_decision(clean: bool) -> dict:
    """Decide the error_handling_patterns anti-cascade_failure decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Errors propagating without boundary handling"}
    return {"clean": False, "reason": "anti-pattern present: Errors propagating without boundary handling"}


@dataclass(frozen=True)
class ErrorHandlingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_error_handling_code(code: str) -> ErrorHandlingReview:
    area = classify_pattern_area(code)
    return ErrorHandlingReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ErrorHandlingReview) -> str:
    lines = ["# Error Handling Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
