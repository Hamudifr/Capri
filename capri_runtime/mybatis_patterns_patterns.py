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
"mybatis_patterns_patterns_mapper_design_decision", "mybatis_patterns_patterns_result_mapping_decision", "mybatis_patterns_patterns_dynamic_sql_decision", "mybatis_patterns_patterns_transactions_decision", "mybatis_patterns_patterns_batching_decision", "mybatis_patterns_patterns_pagination_decision", "mybatis_patterns_patterns_anti_sql_injection_decision", "mybatis_patterns_patterns_anti_n_plus_one_decision", "mybatis_patterns_patterns_anti_mapper_transactions_decision", "mybatis_patterns_patterns_anti_select_star_decision", "mybatis_patterns_patterns_anti_deep_offset_decision", "mybatis_patterns_patterns_anti_giant_foreach_decision", ]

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


def mybatis_patterns_patterns_mapper_design_decision(ok: bool) -> dict:
    """Decide the mapper_design decision.

    Grounded in the mybatis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mapper_design": bool, "reason": str}``.
    """
    if ok:
        return {"mapper_design": True, "reason": "Design mappers with interfaces and XML statements"}
    return {"mapper_design": False, "reason": "the mapper_design idiom is not satisfied"}
def mybatis_patterns_patterns_result_mapping_decision(ok: bool) -> dict:
    """Decide the result_mapping decision.

    Grounded in the mybatis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"result_mapping": bool, "reason": str}``.
    """
    if ok:
        return {"result_mapping": True, "reason": "Use explicit resultMap and aliases for mapping"}
    return {"result_mapping": False, "reason": "the result_mapping idiom is not satisfied"}
def mybatis_patterns_patterns_dynamic_sql_decision(ok: bool) -> dict:
    """Decide the dynamic_sql decision.

    Grounded in the mybatis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dynamic_sql": bool, "reason": str}``.
    """
    if ok:
        return {"dynamic_sql": True, "reason": "Use parameterized queries for dynamic SQL safety"}
    return {"dynamic_sql": False, "reason": "the dynamic_sql idiom is not satisfied"}
def mybatis_patterns_patterns_transactions_decision(ok: bool) -> dict:
    """Decide the transactions decision.

    Grounded in the mybatis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transactions": bool, "reason": str}``.
    """
    if ok:
        return {"transactions": True, "reason": "Use service-level transaction boundaries"}
    return {"transactions": False, "reason": "the transactions idiom is not satisfied"}
def mybatis_patterns_patterns_batching_decision(ok: bool) -> dict:
    """Decide the batching decision.

    Grounded in the mybatis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"batching": bool, "reason": str}``.
    """
    if ok:
        return {"batching": True, "reason": "Use bounded batch chunks and batch executors"}
    return {"batching": False, "reason": "the batching idiom is not satisfied"}
def mybatis_patterns_patterns_pagination_decision(ok: bool) -> dict:
    """Decide the pagination decision.

    Grounded in the mybatis_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pagination": bool, "reason": str}``.
    """
    if ok:
        return {"pagination": True, "reason": "Use keyset pagination for bounded queries"}
    return {"pagination": False, "reason": "the pagination idiom is not satisfied"}
def mybatis_patterns_patterns_anti_sql_injection_decision(clean: bool) -> dict:
    """Decide the mybatis_patterns_patterns anti-sql_injection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SQL injection via ${} substitution"}
    return {"clean": False, "reason": "anti-pattern present: SQL injection via ${} substitution"}
def mybatis_patterns_patterns_anti_n_plus_one_decision(clean: bool) -> dict:
    """Decide the mybatis_patterns_patterns anti-n_plus_one decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: N+1 queries from nested selects"}
    return {"clean": False, "reason": "anti-pattern present: N+1 queries from nested selects"}
def mybatis_patterns_patterns_anti_mapper_transactions_decision(clean: bool) -> dict:
    """Decide the mybatis_patterns_patterns anti-mapper_transactions decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Transaction annotation on every mapper"}
    return {"clean": False, "reason": "anti-pattern present: Transaction annotation on every mapper"}
def mybatis_patterns_patterns_anti_select_star_decision(clean: bool) -> dict:
    """Decide the mybatis_patterns_patterns anti-select_star decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: SELECT * in API queries"}
    return {"clean": False, "reason": "anti-pattern present: SELECT * in API queries"}
def mybatis_patterns_patterns_anti_deep_offset_decision(clean: bool) -> dict:
    """Decide the mybatis_patterns_patterns anti-deep_offset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Deep unbounded OFFSET pagination"}
    return {"clean": False, "reason": "anti-pattern present: Deep unbounded OFFSET pagination"}
def mybatis_patterns_patterns_anti_giant_foreach_decision(clean: bool) -> dict:
    """Decide the mybatis_patterns_patterns anti-giant_foreach decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Giant foreach batch causing limits"}
    return {"clean": False, "reason": "anti-pattern present: Giant foreach batch causing limits"}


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
