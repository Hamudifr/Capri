"""PostgreSQL patterns core (S395).

Deterministic, stdlib-only model of ECC's `postgres-patterns` skill: query
optimization, schema design, indexing, Row Level Security, connection
pooling, and configuration for PostgreSQL. The skill ships SQL examples
and tables; the adoptable deterministic core is the **classification,
idiom selection, anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the
  PostgreSQL pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (unindexed foreign key, varchar for strings, timestamp
  without timezone, float for money, offset pagination, missing RLS
  policy, missing statement timeout);
* ``PostgresReview`` / ``review_postgres_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The PostgreSQL runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_QUERY", "AREA_SCHEMA", "AREA_INDEX", "AREA_RLS",
    "AREA_POOLING", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PostgresReview", "review_postgres_code", "format_review",
"postgres_patterns_query_optimization_decision", "postgres_patterns_schema_design_decision", "postgres_patterns_indexing_decision", "postgres_patterns_row_level_security_decision", "postgres_patterns_connection_pooling_decision", "postgres_patterns_configuration_decision", "postgres_patterns_anti_unindexed_fk_decision", "postgres_patterns_anti_varchar_strings_decision", "postgres_patterns_anti_timestamp_no_tz_decision", "postgres_patterns_anti_float_money_decision", "postgres_patterns_anti_offset_pagination_decision", "postgres_patterns_anti_missing_rls_decision", "postgres_patterns_anti_missing_statement_timeout_decision", ]

AREA_QUERY = "query_optimization"
AREA_SCHEMA = "schema_design"
AREA_INDEX = "indexing"
AREA_RLS = "row_level_security"
AREA_POOLING = "connection_pooling"
AREA_CONFIG = "configuration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_QUERY: "cursor pagination, UPSERT, queue processing, slow-query tuning",
    AREA_SCHEMA: "correct data types (bigint, text, timestamptz, numeric, boolean)",
    AREA_INDEX: "B-tree, composite, covering, partial, GIN, BRIN index selection",
    AREA_RLS: "Row Level Security policies wrapped in SELECT",
    AREA_POOLING: "connection limits and pool sizing",
    AREA_CONFIG: "work_mem, timeouts, monitoring extensions, security defaults",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_QUERY: "Use cursor pagination over OFFSET, UPSERT with ON CONFLICT, and FOR UPDATE SKIP LOCKED for queue processing",
    AREA_SCHEMA: "Use bigint IDs, text strings, timestamptz timestamps, numeric(10,2) money, and boolean flags",
    AREA_INDEX: "Match the index to the query pattern: B-tree for equality/range, composite for mixed, GIN for jsonb, BRIN for time series",
    AREA_RLS: "Define RLS policies and wrap auth.uid() in a SELECT",
    AREA_POOLING: "Cap connection limits to fit RAM and use a pooler for high concurrency",
    AREA_CONFIG: "Set work_mem, statement/idle timeouts, enable pg_stat_statements, and revoke schema public from public",
}

# Anti-pattern -> detection predicate over code text.
def _unindexed_fk(code: str) -> bool:
    return bool(re.search(r"contype\s*=\s*['\"]f['\"]", code)) and "NOT EXISTS" in code


def _varchar_strings(code: str) -> bool:
    return bool(re.search(r"\bvarchar\s*\(\s*\d+\s*\)", code, re.IGNORECASE))


def _timestamp_no_tz(code: str) -> bool:
    return bool(re.search(r"\btimestamp\b(?!\s*(tz|with\s+time\s+zone))", code, re.IGNORECASE))


def _float_money(code: str) -> bool:
    return bool(re.search(r"\bfloat\b", code, re.IGNORECASE)) or bool(re.search(r"\bfloat8\b", code, re.IGNORECASE)) or bool(
        re.search(r"\breal\b", code, re.IGNORECASE)
    )


def _offset_pagination(code: str) -> bool:
    return bool(re.search(r"\bOFFSET\s+\d+", code, re.IGNORECASE))


def _missing_rls(code: str) -> bool:
    return bool(re.search(r"\bCREATE\s+TABLE\b", code, re.IGNORECASE)) and "POLICY" not in code and "RLS" not in code


def _missing_statement_timeout(code: str) -> bool:
    return bool(re.search(r"\bALTER\s+SYSTEM\s+SET\b", code, re.IGNORECASE)) and "statement_timeout" not in code


ANTI_PATTERNS: Dict[str, str] = {
    "unindexed_fk": "foreign key column without a matching index",
    "varchar_strings": "using varchar(n) instead of text for strings",
    "timestamp_no_tz": "using timestamp without time zone instead of timestamptz",
    "float_money": "using float/real for money instead of numeric",
    "offset_pagination": "using OFFSET pagination instead of cursor pagination",
    "missing_rls": "table created without a Row Level Security policy",
    "missing_statement_timeout": "ALTER SYSTEM SET without a statement_timeout",
}
_ANTI_CHECKS = {
    "unindexed_fk": _unindexed_fk,
    "varchar_strings": _varchar_strings,
    "timestamp_no_tz": _timestamp_no_tz,
    "float_money": _float_money,
    "offset_pagination": _offset_pagination,
    "missing_rls": _missing_rls,
    "missing_statement_timeout": _missing_statement_timeout,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a PostgreSQL pattern area.

    Matches keyword signals; defaults to query_optimization for
    unrecognized input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_QUERY: ("query optimization", "cursor pagination", "upsert", "queue processing", "slow query", "pagination", "for update"),
        AREA_SCHEMA: ("schema design", "data type", "bigint", "timestamptz", "numeric", "boolean flag", "data types"),
        AREA_INDEX: ("index", "b-tree", "composite index", "covering index", "partial index", "gin", "brin", "indexing"),
        AREA_RLS: ("row level security", "rls", "policy", "rls policy", "row-level"),
        AREA_POOLING: ("connection pooling", "connection limit", "pool sizing", "max_connections", "pooler"),
        AREA_CONFIG: ("configuration", "work_mem", "timeout", "pg_stat_statements", "security defaults", "max_connections"),
    }
    for area in (AREA_QUERY, AREA_SCHEMA, AREA_INDEX, AREA_RLS,
                 AREA_POOLING, AREA_CONFIG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_QUERY


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_QUERY])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented PostgreSQL anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def postgres_patterns_query_optimization_decision(ok: bool) -> dict:
    """Decide the query_optimization decision.

    Grounded in the postgres_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"query_optimization": True, "reason": "Use cursor pagination over OFFSET, UPSERT with ON CONFLICT, and FOR UPDATE SKIP LOCKED for queue processing"}
    return {"query_optimization": False, "reason": "the query_optimization idiom is not satisfied"}
def postgres_patterns_schema_design_decision(ok: bool) -> dict:
    """Decide the schema_design decision.

    Grounded in the postgres_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema_design": bool, "reason": str}``.
    """
    if ok:
        return {"schema_design": True, "reason": "Use bigint IDs, text strings, timestamptz timestamps, numeric(10,2) money, and boolean flags"}
    return {"schema_design": False, "reason": "the schema_design idiom is not satisfied"}
def postgres_patterns_indexing_decision(ok: bool) -> dict:
    """Decide the indexing decision.

    Grounded in the postgres_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"indexing": bool, "reason": str}``.
    """
    if ok:
        return {"indexing": True, "reason": "Match the index to the query pattern: B-tree for equality/range, composite for mixed, GIN for jsonb, BRIN for time series"}
    return {"indexing": False, "reason": "the indexing idiom is not satisfied"}
def postgres_patterns_row_level_security_decision(ok: bool) -> dict:
    """Decide the row_level_security decision.

    Grounded in the postgres_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"row_level_security": bool, "reason": str}``.
    """
    if ok:
        return {"row_level_security": True, "reason": "Define RLS policies and wrap auth.uid() in a SELECT"}
    return {"row_level_security": False, "reason": "the row_level_security idiom is not satisfied"}
def postgres_patterns_connection_pooling_decision(ok: bool) -> dict:
    """Decide the connection_pooling decision.

    Grounded in the postgres_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connection_pooling": bool, "reason": str}``.
    """
    if ok:
        return {"connection_pooling": True, "reason": "Cap connection limits to fit RAM and use a pooler for high concurrency"}
    return {"connection_pooling": False, "reason": "the connection_pooling idiom is not satisfied"}
def postgres_patterns_configuration_decision(ok: bool) -> dict:
    """Decide the configuration decision.

    Grounded in the postgres_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"configuration": bool, "reason": str}``.
    """
    if ok:
        return {"configuration": True, "reason": "Set work_mem, statement/idle timeouts, enable pg_stat_statements, and revoke schema public from public"}
    return {"configuration": False, "reason": "the configuration idiom is not satisfied"}
def postgres_patterns_anti_unindexed_fk_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-unindexed_fk decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: foreign key column without a matching index"}
    return {"clean": False, "reason": "anti-pattern present: foreign key column without a matching index"}
def postgres_patterns_anti_varchar_strings_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-varchar_strings decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using varchar(n) instead of text for strings"}
    return {"clean": False, "reason": "anti-pattern present: using varchar(n) instead of text for strings"}
def postgres_patterns_anti_timestamp_no_tz_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-timestamp_no_tz decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using timestamp without time zone instead of timestamptz"}
    return {"clean": False, "reason": "anti-pattern present: using timestamp without time zone instead of timestamptz"}
def postgres_patterns_anti_float_money_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-float_money decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using float/real for money instead of numeric"}
    return {"clean": False, "reason": "anti-pattern present: using float/real for money instead of numeric"}
def postgres_patterns_anti_offset_pagination_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-offset_pagination decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: using OFFSET pagination instead of cursor pagination"}
    return {"clean": False, "reason": "anti-pattern present: using OFFSET pagination instead of cursor pagination"}
def postgres_patterns_anti_missing_rls_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-missing_rls decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: table created without a Row Level Security policy"}
    return {"clean": False, "reason": "anti-pattern present: table created without a Row Level Security policy"}
def postgres_patterns_anti_missing_statement_timeout_decision(clean: bool) -> dict:
    """Decide the postgres_patterns anti-missing_statement_timeout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ALTER SYSTEM SET without a statement_timeout"}
    return {"clean": False, "reason": "anti-pattern present: ALTER SYSTEM SET without a statement_timeout"}


@dataclass(frozen=True)
class PostgresReview:
    """A deterministic PostgreSQL code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_postgres_code(code: str) -> PostgresReview:
    """Review PostgreSQL code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return PostgresReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PostgresReview) -> str:
    """Render the PostgreSQL code review report."""
    lines = ["# PostgreSQL Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
