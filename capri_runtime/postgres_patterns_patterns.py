"""Postgres Patterns patterns core (S717).

Deterministic, stdlib-only model of ECC's `postgres-patterns` skill: PostgreSQL patterns for query optimization, schema design, indexing, row level security, connection pooling, and migrations The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (missing_index, offset_pagination, wrong_data_type, rls_bypass, pool_overload, unversioned_migration);
* ``PostgresPatternsReview`` / ``review_postgres_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_INDEXING", "AREA_QUERY", "AREA_SCHEMA", "AREA_SECURITY", "AREA_POOLING", "AREA_MIGRATIONS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PostgresPatternsReview", "review_postgres_patterns_code", "format_review",
]

AREA_INDEXING = "indexing_strategy"
AREA_QUERY = "query_optimization"
AREA_SCHEMA = "schema_design"
AREA_SECURITY = "row_security"
AREA_POOLING = "connection_pooling"
AREA_MIGRATIONS = "migration_config"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INDEXING: 'Indexing strategy: B-tree, GIN, BRIN, composite, covering, and partial indexes matched to query patterns',
    AREA_QUERY: 'Query optimization: execution plans, slow query analysis, cursor pagination, and UPSERT patterns',
    AREA_SCHEMA: 'Schema design: data type selection, constraint design, and table normalization',
    AREA_SECURITY: 'Row security: RLS policies, privilege revocation, and safe defaults',
    AREA_POOLING: 'Connection pooling: pool sizing, timeouts, and monitoring',
    AREA_MIGRATIONS: 'Migration and configuration: versioned migrations, extension setup, and reload configuration',
}

IDIOMS: Dict[str, str] = {
    AREA_INDEXING: 'Choose index types from the query pattern cheat sheet and order composite index columns equality first',
    AREA_QUERY: 'Analyze execution plans with pg_stat_statements and use cursor pagination over OFFSET',
    AREA_SCHEMA: 'Pick correct data types such as bigint text timestamptz and numeric and declare constraints explicitly',
    AREA_SECURITY: 'Revoke schema privileges from public and enforce row level security with wrapped auth policies',
    AREA_POOLING: 'Size the connection pool for available memory and set idle and statement timeouts',
    AREA_MIGRATIONS: 'Apply versioned migrations in CI and reload configuration after changes',
}

ANTI_PATTERNS: Dict[str, str] = {
    'missing_index': 'Missing index on queried columns',
    'offset_pagination': 'OFFSET pagination on large tables',
    'wrong_data_type': 'Wrong data types for columns',
    'rls_bypass': 'Row level security bypass',
    'pool_overload': 'Unbounded connection pool',
    'unversioned_migration': 'Schema changes without versioned migrations',
}

def _check_missing_index(code: str) -> bool:
    if not re.search(r"foreign\ key\ columns\ without\ an\ index", code, re.IGNORECASE):
        return False
    return not re.search(r"\bforeign\ key\ columns\ covered\ by\ an\ index\b", code, re.IGNORECASE)

def _check_offset_pagination(code: str) -> bool:
    if not re.search(r"pagination\ using\ offset\ for\ large\ result\ sets", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpagination\ using\ cursor\ for\ large\ result\ sets\b", code, re.IGNORECASE)

def _check_wrong_data_type(code: str) -> bool:
    if not re.search(r"money\ stored\ as\ float\ instead\ of\ numeric", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmoney\ stored\ as\ numeric\ with\ scale\b", code, re.IGNORECASE)

def _check_rls_bypass(code: str) -> bool:
    if not re.search(r"row\ level\ security\ disabled\ or\ bypassed\ on\ sensitive\ tables", code, re.IGNORECASE):
        return False
    return not re.search(r"\brow\ level\ security\ enforced\ on\ sensitive\ tables\b", code, re.IGNORECASE)

def _check_pool_overload(code: str) -> bool:
    if not re.search(r"connection\ pool\ sized\ without\ limits\ for\ available\ memory", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconnection\ pool\ sized\ with\ limits\ for\ available\ memory\b", code, re.IGNORECASE)

def _check_unversioned_migration(code: str) -> bool:
    if not re.search(r"schema\ changes\ applied\ without\ versioned\ migration\ files", code, re.IGNORECASE):
        return False
    return not re.search(r"\bschema\ changes\ applied\ through\ versioned\ migration\ files\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'missing_index': _check_missing_index,
    'offset_pagination': _check_offset_pagination,
    'wrong_data_type': _check_wrong_data_type,
    'rls_bypass': _check_rls_bypass,
    'pool_overload': _check_pool_overload,
    'unversioned_migration': _check_unversioned_migration
}

_CLASSIFY_SIGNALS = {
    AREA_INDEXING: ['indexing strategy', 'index types', 'index selection'],
    AREA_QUERY: ['query optimization', 'slow queries', 'execution plans'],
    AREA_SCHEMA: ['schema design', 'data types', 'column types'],
    AREA_SECURITY: ['row security', 'row level security', 'rls policies'],
    AREA_POOLING: ['connection pooling', 'pool sizing', 'pool timeouts'],
    AREA_MIGRATIONS: ['migration config', 'versioned migrations', 'migration scripts'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_INDEXING, AREA_QUERY, AREA_SCHEMA, AREA_SECURITY, AREA_POOLING, AREA_MIGRATIONS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_INDEXING


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INDEXING])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class PostgresPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_postgres_patterns_code(code: str) -> PostgresPatternsReview:
    area = classify_pattern_area(code)
    return PostgresPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PostgresPatternsReview) -> str:
    lines = ["# Postgres Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
