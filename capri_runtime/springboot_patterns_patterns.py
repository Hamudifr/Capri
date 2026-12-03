"""Spring Boot Patterns patterns core (S740).

Deterministic, stdlib-only model of ECC's `springboot-patterns` skill: Spring Boot patterns for REST structure, Spring Data JPA repositories, transaction boundaries, caching, exception handling, and service reliability The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (thick_controller, jpa_n_plus_one, tx_wide, cache_unbounded, exception_leak, untrusted_forwarded);
* ``SpringBootPatternsReview`` / ``review_springboot_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_LAYER", "AREA_JPA", "AREA_TRANSACTIONS", "AREA_CACHING", "AREA_EXCEPTIONS", "AREA_RELIABILITY",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SpringBootPatternsReview", "review_springboot_patterns_code", "format_review",
]

AREA_LAYER = "layer_structure"
AREA_JPA = "jpa_patterns"
AREA_TRANSACTIONS = "transaction_boundaries"
AREA_CACHING = "caching_strategy"
AREA_EXCEPTIONS = "exception_handling"
AREA_RELIABILITY = "service_reliability"

PATTERN_AREAS: Dict[str, str] = {
    AREA_LAYER: 'Layer structure: controller, service, and repository responsibilities in an MVC layout',
    AREA_JPA: 'JPA patterns: Spring Data JPA repositories, entity design, and lazy loading',
    AREA_TRANSACTIONS: 'Transaction boundaries: @Transactional scope, rollback, and propagation',
    AREA_CACHING: 'Caching strategy: cache annotations, eviction, and time-to-live tuning',
    AREA_EXCEPTIONS: 'Exception handling: global exception handlers, error DTOs, and validation',
    AREA_RELIABILITY: 'Service reliability: retry, rate limiting, and forwarded header trust',
}

IDIOMS: Dict[str, str] = {
    AREA_LAYER: 'Keep controllers thin, services transactional, and repositories focused on data access',
    AREA_JPA: 'Map entities to repositories and control lazy loading with fetch strategies',
    AREA_TRANSACTIONS: 'Keep @Transactional boundaries at the service level and roll back on failure',
    AREA_CACHING: 'Cache at the service boundary with explicit eviction and time-to-live values',
    AREA_EXCEPTIONS: 'Handle exceptions with a global handler and return consistent error DTOs',
    AREA_RELIABILITY: 'Retry external calls and trust forwarded headers only behind a configured proxy',
}

ANTI_PATTERNS: Dict[str, str] = {
    'thick_controller': 'Business logic in controller',
    'jpa_n_plus_one': 'Lazy loading causing N+1 queries',
    'tx_wide': 'Oversized transaction boundary',
    'cache_unbounded': 'Cache without eviction policy',
    'exception_leak': 'Exception detail leaked to client',
    'untrusted_forwarded': 'Forwarded header trusted without proxy config',
}

def _check_thick_controller(code: str) -> bool:
    if not re.search(r"business logic placed directly in the controller", code, re.IGNORECASE):
        return False
    return not re.search(r"business logic placed in the service layer", code, re.IGNORECASE)

def _check_jpa_n_plus_one(code: str) -> bool:
    if not re.search(r"lazy loading in a loop causing N\+1 queries", code, re.IGNORECASE):
        return False
    return not re.search(r"fetch or join strategies that avoid N\+1 queries", code, re.IGNORECASE)

def _check_tx_wide(code: str) -> bool:
    if not re.search(r"transaction boundary covering unrelated service calls", code, re.IGNORECASE):
        return False
    return not re.search(r"transaction boundary scoped to a single service operation", code, re.IGNORECASE)

def _check_cache_unbounded(code: str) -> bool:
    if not re.search(r"cache configured without eviction or time-to-live", code, re.IGNORECASE):
        return False
    return not re.search(r"cache configured with eviction and time-to-live", code, re.IGNORECASE)

def _check_exception_leak(code: str) -> bool:
    if not re.search(r"internal exception detail returned directly to the client", code, re.IGNORECASE):
        return False
    return not re.search(r"client receives a sanitized error DTO", code, re.IGNORECASE)

def _check_untrusted_forwarded(code: str) -> bool:
    if not re.search(r"forwarded header trusted without reverse proxy configuration", code, re.IGNORECASE):
        return False
    return not re.search(r"forwarded header trusted only behind a configured reverse proxy", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'thick_controller': _check_thick_controller,
    'jpa_n_plus_one': _check_jpa_n_plus_one,
    'tx_wide': _check_tx_wide,
    'cache_unbounded': _check_cache_unbounded,
    'exception_leak': _check_exception_leak,
    'untrusted_forwarded': _check_untrusted_forwarded
}

_CLASSIFY_SIGNALS = {
    AREA_LAYER: ['layer structure', 'controller', 'service layer'],
    AREA_JPA: ['jpa patterns', 'spring data jpa', 'lazy loading'],
    AREA_TRANSACTIONS: ['transaction boundaries', 'transactional scope', 'rollback'],
    AREA_CACHING: ['caching strategy', 'cache annotations', 'time-to-live'],
    AREA_EXCEPTIONS: ['exception handling', 'global exception handler', 'error dto'],
    AREA_RELIABILITY: ['service reliability', 'retry', 'forwarded header trust'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_LAYER, AREA_JPA, AREA_TRANSACTIONS, AREA_CACHING, AREA_EXCEPTIONS, AREA_RELIABILITY):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_LAYER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_LAYER])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class SpringBootPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_springboot_patterns_code(code: str) -> SpringBootPatternsReview:
    area = classify_pattern_area(code)
    return SpringBootPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: SpringBootPatternsReview) -> str:
    lines = ["# Spring Boot Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
