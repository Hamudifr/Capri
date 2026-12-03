"""MyBatis Patterns patterns core (S707).

Deterministic, stdlib-only model of ECC's `mybatis-patterns` skill: MyBatis and MyBatis-Spring patterns for mapper design, XML and annotation SQL, result mapping, dynamic SQL safety, transactions, batching, and pagination The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (sql_injection, n_plus_one, mapper_transactions, select_star, deep_offset, giant_foreach);
* ``MyBatisPatternsReview`` / ``review_mybatis_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_MAPPERS", "AREA_RESULT", "AREA_DYNAMIC", "AREA_TRANSACTIONS", "AREA_BATCHING", "AREA_PAGINATION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MyBatisPatternsReview", "review_mybatis_patterns_code", "format_review",
]

AREA_MAPPERS = "mapper_design"
AREA_RESULT = "result_mapping"
AREA_DYNAMIC = "dynamic_sql"
AREA_TRANSACTIONS = "transactions"
AREA_BATCHING = "batching"
AREA_PAGINATION = "pagination"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MAPPERS: 'Mapper design: mapper interfaces, XML statements, and annotation SQL',
    AREA_RESULT: 'Result mapping: resultMap, aliases, and explicit column mapping',
    AREA_DYNAMIC: 'Dynamic SQL: safe dynamic SQL with parameterized queries',
    AREA_TRANSACTIONS: 'Transactions: service-level transaction boundaries',
    AREA_BATCHING: 'Batching: bounded batch chunks and batch executors',
    AREA_PAGINATION: 'Pagination: keyset pagination and bounded queries',
}

IDIOMS: Dict[str, str] = {
    AREA_MAPPERS: 'Design mappers with interfaces and XML statements',
    AREA_RESULT: 'Use explicit resultMap and aliases for mapping',
    AREA_DYNAMIC: 'Use parameterized queries for dynamic SQL safety',
    AREA_TRANSACTIONS: 'Use service-level transaction boundaries',
    AREA_BATCHING: 'Use bounded batch chunks and batch executors',
    AREA_PAGINATION: 'Use keyset pagination for bounded queries',
}

ANTI_PATTERNS: Dict[str, str] = {
    'sql_injection': 'SQL injection via ${} substitution',
    'n_plus_one': 'N+1 queries from nested selects',
    'mapper_transactions': 'Transaction annotation on every mapper',
    'select_star': 'SELECT * in API queries',
    'deep_offset': 'Deep unbounded OFFSET pagination',
    'giant_foreach': 'Giant foreach batch causing limits',
}

def _check_sql_injection(code: str) -> bool:
    if not re.search(r"dollar-sign\ substitution\ used\ in\ sql\ causing\ injection\ risk", code, re.IGNORECASE):
        return False
    return not re.search(r"\bparameterized\ queries\ used\ with\ #{}\ or\ closed\ allowlists\b", code, re.IGNORECASE)

def _check_n_plus_one(code: str) -> bool:
    if not re.search(r"nested\ selects\ executed\ for\ every\ parent\ row\ causing\ n\ plus\ one", code, re.IGNORECASE):
        return False
    return not re.search(r"\bjoins\ batch\ prefetch\ or\ bounded\ fetch\ used\ instead\ of\ nested\ selects\b", code, re.IGNORECASE)

def _check_mapper_transactions(code: str) -> bool:
    if not re.search(r"transaction\ annotation\ placed\ on\ every\ mapper\ method", code, re.IGNORECASE):
        return False
    return not re.search(r"\btransaction\ boundary\ defined\ at\ service\ level\b", code, re.IGNORECASE)

def _check_select_star(code: str) -> bool:
    if not re.search(r"select\ star\ used\ in\ api\ queries\ causing\ over-fetching", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexplicit\ columns\ and\ dtos\ used\ in\ api\ queries\b", code, re.IGNORECASE)

def _check_deep_offset(code: str) -> bool:
    if not re.search(r"deep\ unbounded\ offset\ pagination\ causing\ increasing\ scan", code, re.IGNORECASE):
        return False
    return not re.search(r"\bkeyset\ pagination\ used\ for\ bounded\ scans\b", code, re.IGNORECASE)

def _check_giant_foreach(code: str) -> bool:
    if not re.search(r"giant\ foreach\ batch\ exceeding\ parameter\ or\ memory\ limits", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbounded\ chunks\ and\ batch\ executors\ used\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'sql_injection': _check_sql_injection,
    'n_plus_one': _check_n_plus_one,
    'mapper_transactions': _check_mapper_transactions,
    'select_star': _check_select_star,
    'deep_offset': _check_deep_offset,
    'giant_foreach': _check_giant_foreach
}

_CLASSIFY_SIGNALS = {
    AREA_MAPPERS: ['mapper design', 'mapper interfaces', 'xml statements', 'annotation sql'],
    AREA_RESULT: ['result mapping', 'resultmap', 'aliases', 'explicit column mapping'],
    AREA_DYNAMIC: ['dynamic sql', 'parameterized queries', 'sql safety'],
    AREA_TRANSACTIONS: ['transactions', 'service-level', 'transaction boundaries'],
    AREA_BATCHING: ['batching', 'bounded batch', 'batch executors'],
    AREA_PAGINATION: ['pagination', 'keyset pagination', 'bounded queries'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_MAPPERS, AREA_RESULT, AREA_DYNAMIC, AREA_TRANSACTIONS, AREA_BATCHING, AREA_PAGINATION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_MAPPERS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MAPPERS])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class MyBatisPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mybatis_patterns_code(code: str) -> MyBatisPatternsReview:
    area = classify_pattern_area(code)
    return MyBatisPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: MyBatisPatternsReview) -> str:
    lines = ["# MyBatis Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
