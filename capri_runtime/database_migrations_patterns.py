"""Database Migrations patterns core (S674).

Deterministic, stdlib-only model of ECC's `database-migrations` skill: safe database migrations across Prisma, Drizzle, Kysely, Django, and golang with expand-contract renames, concurrent indexes, and batched backfills The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (manual_prod_alter, mixed_ddl_dml, inline_index, notnull_no_default, immutable_reedited, single_txn_backfill);
* ``DatabaseMigrationsReview`` / ``review_database_migrations_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_VERSIONED", "AREA_COLUMNS", "AREA_INDEXES", "AREA_RENAME", "AREA_BACKFILL", "AREA_SEPARATION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DatabaseMigrationsReview", "review_database_migrations_code", "format_review",
]

AREA_VERSIONED = "versioned_migration"
AREA_COLUMNS = "safe_columns"
AREA_INDEXES = "concurrent_indexes"
AREA_RENAME = "expand_contract"
AREA_BACKFILL = "batched_backfill"
AREA_SEPARATION = "schema_data_separation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_VERSIONED: 'Versioned migration: express every change as a versioned migration',
    AREA_COLUMNS: 'Safe columns: add columns safely with nullable or default values',
    AREA_INDEXES: 'Concurrent indexes: create indexes concurrently on existing tables',
    AREA_RENAME: 'Expand and contract: rename columns with expand and contract steps',
    AREA_BACKFILL: 'Batched backfill: batch data backfills in bounded primary-key ranges',
    AREA_SEPARATION: 'Schema/data separation: keep schema and data migrations separate',
}

IDIOMS: Dict[str, str] = {
    AREA_VERSIONED: 'Express every change as a versioned migration',
    AREA_COLUMNS: 'Add columns with nullable or default values',
    AREA_INDEXES: 'Create indexes concurrently on existing tables',
    AREA_RENAME: 'Rename columns with expand and contract steps',
    AREA_BACKFILL: 'Batch backfills in bounded primary-key ranges',
    AREA_SEPARATION: 'Keep schema and data migrations separate',
}

ANTI_PATTERNS: Dict[str, str] = {
    'manual_prod_alter': 'Alter production databases manually without a migration',
    'mixed_ddl_dml': 'Mix schema and data changes in a single migration',
    'inline_index': 'Create indexes inline on populated tables blocking writes',
    'notnull_no_default': 'Add a not null column without a default on populated data',
    'immutable_reedited': 'Edit a deployed migration after running in production',
    'single_txn_backfill': 'Backfill a full table in a single transaction',
}

def _check_manual_prod_alter(code: str) -> bool:
    if not re.search(r"production\ databases\ altered\ manually\ without\ a\ migration", code, re.IGNORECASE):
        return False
    return not re.search(r"\bevery\ change\ expressed\ as\ a\ versioned\ migration\b", code, re.IGNORECASE)

def _check_mixed_ddl_dml(code: str) -> bool:
    if not re.search(r"schema\ and\ data\ changes\ mixed\ in\ a\ single\ migration", code, re.IGNORECASE):
        return False
    return not re.search(r"\bschema\ and\ data\ migrations\ kept\ separate\b", code, re.IGNORECASE)

def _check_inline_index(code: str) -> bool:
    if not re.search(r"indexes\ created\ inline\ on\ populated\ tables\ blocking\ writes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bindexes\ created\ concurrently\ on\ existing\ tables\b", code, re.IGNORECASE)

def _check_notnull_no_default(code: str) -> bool:
    if not re.search(r"a\ not\ null\ column\ added\ without\ a\ default\ on\ populated\ data", code, re.IGNORECASE):
        return False
    return not re.search(r"\bnew\ columns\ nullable\ or\ with\ compatible\ defaults\b", code, re.IGNORECASE)

def _check_immutable_reedited(code: str) -> bool:
    if not re.search(r"a\ deployed\ migration\ edited\ after\ running\ in\ production", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdeployed\ migrations\ treated\ as\ immutable\b", code, re.IGNORECASE)

def _check_single_txn_backfill(code: str) -> bool:
    if not re.search(r"a\ full\ table\ backfilled\ in\ a\ single\ transaction", code, re.IGNORECASE):
        return False
    return not re.search(r"\bbackfills\ batched\ in\ bounded\ primary\-key\ ranges\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'manual_prod_alter': _check_manual_prod_alter,
    'mixed_ddl_dml': _check_mixed_ddl_dml,
    'inline_index': _check_inline_index,
    'notnull_no_default': _check_notnull_no_default,
    'immutable_reedited': _check_immutable_reedited,
    'single_txn_backfill': _check_single_txn_backfill
}

_CLASSIFY_SIGNALS = {
    AREA_VERSIONED: ['versioned migration', 'as a versioned'],
    AREA_COLUMNS: ['nullable or default', 'with nullable'],
    AREA_INDEXES: ['concurrently on', 'create indexes concurrently'],
    AREA_RENAME: ['expand and contract', 'rename columns'],
    AREA_BACKFILL: ['bounded primary-key', 'batch backfills'],
    AREA_SEPARATION: ['schema and data', 'kept separate'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_VERSIONED, AREA_COLUMNS, AREA_INDEXES, AREA_RENAME, AREA_BACKFILL, AREA_SEPARATION):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_VERSIONED


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_VERSIONED])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class DatabaseMigrationsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_database_migrations_code(code: str) -> DatabaseMigrationsReview:
    area = classify_pattern_area(code)
    return DatabaseMigrationsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: DatabaseMigrationsReview) -> str:
    lines = ["# Database Migrations Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
