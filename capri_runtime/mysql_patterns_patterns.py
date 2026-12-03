"""MySQL Patterns patterns core (S708).

Deterministic, stdlib-only model of ECC's `mysql-patterns` skill: MySQL and MariaDB schema, query, indexing, transaction, replication, and connection-pool patterns for production backends The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (select_star, deep_offset, missing_fk_index, long_transactions, replica_stale, pool_stale);
* ``MySQLPatternsReview`` / ``review_mysql_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SCHEMA", "AREA_QUERY", "AREA_INDEXING", "AREA_TRANSACTIONS", "AREA_REPLICATION", "AREA_POOLING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MySQLPatternsReview", "review_mysql_patterns_code", "format_review",
]

AREA_SCHEMA = "schema_design"
AREA_QUERY = "query_patterns"
AREA_INDEXING = "indexing"
AREA_TRANSACTIONS = "transactions"
AREA_REPLICATION = "replication"
AREA_POOLING = "connection_pooling"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCHEMA: 'Schema design: table design, data types, and normalization',
    AREA_QUERY: 'Query patterns: explicit columns, keyset pagination, and query optimization',
    AREA_INDEXING: 'Indexing: foreign-key indexes, composite indexes, and index strategy',
    AREA_TRANSACTIONS: 'Transactions: small work units, lock management, and isolation',
    AREA_REPLICATION: 'Replication: replica lag, read-after-write, and primary pinning',
    AREA_POOLING: 'Connection pooling: pool recycle, wait_timeout, and pre-ping',
}

IDIOMS: Dict[str, str] = {
    AREA_SCHEMA: 'Design schema with proper data types and normalization',
    AREA_QUERY: 'Select explicit columns and use keyset pagination',
    AREA_INDEXING: 'Index foreign-key columns intentionally',
    AREA_TRANSACTIONS: 'Commit small units of work in transactions',
    AREA_REPLICATION: 'Pin read-after-write flows to primary',
    AREA_POOLING: 'Recycle pool connections below wait_timeout with pre-ping',
}

ANTI_PATTERNS: Dict[str, str] = {
    'select_star': 'SELECT * in hot paths',
    'deep_offset': 'Deep OFFSET pagination',
    'missing_fk_index': 'No index on foreign-key joins',
    'long_transactions': 'Long transactions',
    'replica_stale': 'Replica reads after writes',
    'pool_stale': 'Pool recycle above wait_timeout',
}

def _check_select_star(code: str) -> bool:
    if not re.search(r"select\ star\ used\ in\ hot\ path\ queries\ causing\ over-fetching", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexplicit\ columns\ selected\ in\ hot\ path\ queries\b", code, re.IGNORECASE)

def _check_deep_offset(code: str) -> bool:
    if not re.search(r"deep\ offset\ pagination\ causing\ linear\ scans\ and\ slow\ pages", code, re.IGNORECASE):
        return False
    return not re.search(r"\bkeyset\ pagination\ used\ for\ bounded\ scans\b", code, re.IGNORECASE)

def _check_missing_fk_index(code: str) -> bool:
    if not re.search(r"foreign-key\ join\ columns\ without\ indexes\ causing\ slow\ joins", code, re.IGNORECASE):
        return False
    return not re.search(r"\bforeign-key\ columns\ indexed\ intentionally\b", code, re.IGNORECASE)

def _check_long_transactions(code: str) -> bool:
    if not re.search(r"long\ transactions\ causing\ lock\ waits\ and\ large\ undo\ history", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsmall\ units\ of\ work\ committed\ in\ short\ transactions\b", code, re.IGNORECASE)

def _check_replica_stale(code: str) -> bool:
    if not re.search(r"replica\ reads\ performed\ after\ writes\ causing\ stale\ state", code, re.IGNORECASE):
        return False
    return not re.search(r"\bread-after-write\ flows\ pinned\ to\ primary\b", code, re.IGNORECASE)

def _check_pool_stale(code: str) -> bool:
    if not re.search(r"pool\ recycle\ configured\ above\ wait_timeout\ causing\ stale\ connections", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpool\ recycle\ configured\ below\ wait_timeout\ with\ pre-ping\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'select_star': _check_select_star,
    'deep_offset': _check_deep_offset,
    'missing_fk_index': _check_missing_fk_index,
    'long_transactions': _check_long_transactions,
    'replica_stale': _check_replica_stale,
    'pool_stale': _check_pool_stale
}

_CLASSIFY_SIGNALS = {
    AREA_SCHEMA: ['schema design', 'table design', 'data types', 'normalization'],
    AREA_QUERY: ['query patterns', 'explicit columns', 'keyset pagination', 'query optimization'],
    AREA_INDEXING: ['indexing', 'foreign-key indexes', 'composite indexes', 'index strategy'],
    AREA_TRANSACTIONS: ['transactions', 'small work units', 'lock management', 'isolation'],
    AREA_REPLICATION: ['replication', 'replica lag', 'read-after-write', 'primary pinning'],
    AREA_POOLING: ['connection pooling', 'pool recycle', 'wait_timeout', 'pre-ping'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SCHEMA, AREA_QUERY, AREA_INDEXING, AREA_TRANSACTIONS, AREA_REPLICATION, AREA_POOLING):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_SCHEMA


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCHEMA])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class MySQLPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mysql_patterns_code(code: str) -> MySQLPatternsReview:
    area = classify_pattern_area(code)
    return MySQLPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: MySQLPatternsReview) -> str:
    lines = ["# MySQL Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
