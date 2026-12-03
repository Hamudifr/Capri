"""Quarkus Patterns patterns core (S724).

Deterministic, stdlib-only model of ECC's `quarkus-patterns` skill: Quarkus 3.x architecture patterns with Camel messaging, CDI services, Panache data access, event tracking, profile config, and native async The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (field_injection, missing_transaction, event_payload_null, log_context_leak, async_fire_and_forget, config_hardcoded);
* ``QuarkusPatternsReview`` / ``review_quarkus_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SERVICE", "AREA_CDI", "AREA_DATA", "AREA_EVENTS", "AREA_CONFIG", "AREA_NATIVE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "QuarkusPatternsReview", "review_quarkus_patterns_code", "format_review",
]

AREA_SERVICE = "service_layer"
AREA_CDI = "cdi_injection"
AREA_DATA = "panache_data"
AREA_EVENTS = "event_tracking"
AREA_CONFIG = "profile_config"
AREA_NATIVE = "native_async"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SERVICE: 'Service layer: application-scoped services with constructor injection and transactional writes',
    AREA_CDI: 'CDI injection: application-scoped beans, constructor injection, and dependency wiring',
    AREA_DATA: 'Panache data: Hibernate Panache entities, repositories, and reactive streams',
    AREA_EVENTS: 'Event tracking: success and error event creation with payloads and timestamps',
    AREA_CONFIG: 'Profile config: YAML environment profiles, logging config, and LogContext scopes',
    AREA_NATIVE: 'Native and async: GraalVM native compilation, CompletableFuture, and async Camel publishing',
}

IDIOMS: Dict[str, str] = {
    AREA_SERVICE: 'Use application-scoped services with constructor injection and transactional writes',
    AREA_CDI: 'Wire dependencies through CDI with application-scoped beans',
    AREA_DATA: 'Use Panache entities and repositories for data access',
    AREA_EVENTS: 'Create success and error events with payloads and timestamps',
    AREA_CONFIG: 'Configure environment profiles in YAML and scope log context per operation',
    AREA_NATIVE: 'Publish async with Camel and keep code GraalVM native compatible',
}

ANTI_PATTERNS: Dict[str, str] = {
    'field_injection': 'Field injection instead of constructor injection',
    'missing_transaction': 'Writes without transactional boundaries',
    'event_payload_null': 'Events created with null payloads',
    'log_context_leak': 'Log context leaking across operations',
    'async_fire_and_forget': 'Async publishing without tracking',
    'config_hardcoded': 'Hardcoded config instead of profiles',
}

def _check_field_injection(code: str) -> bool:
    if not re.search(r"dependencies\ injected\ via\ fields\ instead\ of\ constructor\ injection", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdependencies\ injected\ via\ constructor\ injection\b", code, re.IGNORECASE)

def _check_missing_transaction(code: str) -> bool:
    if not re.search(r"writes\ to\ the\ database\ performed\ without\ transactional\ boundaries", code, re.IGNORECASE):
        return False
    return not re.search(r"\bwrites\ to\ the\ database\ wrapped\ in\ transactional\ boundaries\b", code, re.IGNORECASE)

def _check_event_payload_null(code: str) -> bool:
    if not re.search(r"events\ created\ with\ null\ or\ blank\ payloads", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevents\ created\ with\ validated\ non-null\ payloads\b", code, re.IGNORECASE)

def _check_log_context_leak(code: str) -> bool:
    if not re.search(r"log\ context\ scope\ left\ open\ across\ unrelated\ operations", code, re.IGNORECASE):
        return False
    return not re.search(r"\blog\ context\ scoped\ per\ operation\b", code, re.IGNORECASE)

def _check_async_fire_and_forget(code: str) -> bool:
    if not re.search(r"async\ message\ publishing\ performed\ without\ event\ tracking", code, re.IGNORECASE):
        return False
    return not re.search(r"\basync\ message\ publishing\ paired\ with\ event\ tracking\b", code, re.IGNORECASE)

def _check_config_hardcoded(code: str) -> bool:
    if not re.search(r"configuration\ values\ hardcoded\ instead\ of\ profile-driven\ yaml", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconfiguration\ values\ driven\ by\ profile\ yaml\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'field_injection': _check_field_injection,
    'missing_transaction': _check_missing_transaction,
    'event_payload_null': _check_event_payload_null,
    'log_context_leak': _check_log_context_leak,
    'async_fire_and_forget': _check_async_fire_and_forget,
    'config_hardcoded': _check_config_hardcoded
}

_CLASSIFY_SIGNALS = {
    AREA_SERVICE: ['service layer', 'application-scoped services', 'transactional writes'],
    AREA_CDI: ['cdi injection', 'constructor injection', 'bean wiring'],
    AREA_DATA: ['panache data', 'hibernate panache', 'reactive streams'],
    AREA_EVENTS: ['event tracking', 'error events', 'success events'],
    AREA_CONFIG: ['profile config', 'yaml configuration', 'environment profiles'],
    AREA_NATIVE: ['native and async', 'graalvm native', 'completablefuture'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SERVICE, AREA_CDI, AREA_DATA, AREA_EVENTS, AREA_CONFIG, AREA_NATIVE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SERVICE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SERVICE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class QuarkusPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_quarkus_patterns_code(code: str) -> QuarkusPatternsReview:
    area = classify_pattern_area(code)
    return QuarkusPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: QuarkusPatternsReview) -> str:
    lines = ["# Quarkus Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
