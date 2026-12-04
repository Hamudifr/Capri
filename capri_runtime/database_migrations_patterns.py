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
"database_migrations_patterns_versioned_migration_decision", "database_migrations_patterns_safe_columns_decision", "database_migrations_patterns_concurrent_indexes_decision", "database_migrations_patterns_expand_contract_decision", "database_migrations_patterns_batched_backfill_decision", "database_migrations_patterns_schema_data_separation_decision", "database_migrations_patterns_anti_manual_prod_alter_decision", "database_migrations_patterns_anti_mixed_ddl_dml_decision", "database_migrations_patterns_anti_inline_index_decision", "database_migrations_patterns_anti_notnull_no_default_decision", "database_migrations_patterns_anti_immutable_reedited_decision", "database_migrations_patterns_anti_single_txn_backfill_decision", ]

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


def database_migrations_patterns_versioned_migration_decision(ok: bool) -> dict:
    """Decide the versioned_migration decision.

    Grounded in the database_migrations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"versioned_migration": bool, "reason": str}``.
    """
    if ok:
        return {"versioned_migration": True, "reason": "Express every change as a versioned migration"}
    return {"versioned_migration": False, "reason": "the versioned_migration idiom is not satisfied"}
def database_migrations_patterns_safe_columns_decision(ok: bool) -> dict:
    """Decide the safe_columns decision.

    Grounded in the database_migrations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"safe_columns": bool, "reason": str}``.
    """
    if ok:
        return {"safe_columns": True, "reason": "Add columns with nullable or default values"}
    return {"safe_columns": False, "reason": "the safe_columns idiom is not satisfied"}
def database_migrations_patterns_concurrent_indexes_decision(ok: bool) -> dict:
    """Decide the concurrent_indexes decision.

    Grounded in the database_migrations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrent_indexes": bool, "reason": str}``.
    """
    if ok:
        return {"concurrent_indexes": True, "reason": "Create indexes concurrently on existing tables"}
    return {"concurrent_indexes": False, "reason": "the concurrent_indexes idiom is not satisfied"}
def database_migrations_patterns_expand_contract_decision(ok: bool) -> dict:
    """Decide the expand_contract decision.

    Grounded in the database_migrations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"expand_contract": bool, "reason": str}``.
    """
    if ok:
        return {"expand_contract": True, "reason": "Rename columns with expand and contract steps"}
    return {"expand_contract": False, "reason": "the expand_contract idiom is not satisfied"}
def database_migrations_patterns_batched_backfill_decision(ok: bool) -> dict:
    """Decide the batched_backfill decision.

    Grounded in the database_migrations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"batched_backfill": bool, "reason": str}``.
    """
    if ok:
        return {"batched_backfill": True, "reason": "Batch backfills in bounded primary-key ranges"}
    return {"batched_backfill": False, "reason": "the batched_backfill idiom is not satisfied"}
def database_migrations_patterns_schema_data_separation_decision(ok: bool) -> dict:
    """Decide the schema_data_separation decision.

    Grounded in the database_migrations_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema_data_separation": bool, "reason": str}``.
    """
    if ok:
        return {"schema_data_separation": True, "reason": "Keep schema and data migrations separate"}
    return {"schema_data_separation": False, "reason": "the schema_data_separation idiom is not satisfied"}
def database_migrations_patterns_anti_manual_prod_alter_decision(clean: bool) -> dict:
    """Decide the database_migrations_patterns anti-manual_prod_alter decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Alter production databases manually without a migration"}
    return {"clean": False, "reason": "anti-pattern present: Alter production databases manually without a migration"}
def database_migrations_patterns_anti_mixed_ddl_dml_decision(clean: bool) -> dict:
    """Decide the database_migrations_patterns anti-mixed_ddl_dml decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mix schema and data changes in a single migration"}
    return {"clean": False, "reason": "anti-pattern present: Mix schema and data changes in a single migration"}
def database_migrations_patterns_anti_inline_index_decision(clean: bool) -> dict:
    """Decide the database_migrations_patterns anti-inline_index decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Create indexes inline on populated tables blocking writes"}
    return {"clean": False, "reason": "anti-pattern present: Create indexes inline on populated tables blocking writes"}
def database_migrations_patterns_anti_notnull_no_default_decision(clean: bool) -> dict:
    """Decide the database_migrations_patterns anti-notnull_no_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Add a not null column without a default on populated data"}
    return {"clean": False, "reason": "anti-pattern present: Add a not null column without a default on populated data"}
def database_migrations_patterns_anti_immutable_reedited_decision(clean: bool) -> dict:
    """Decide the database_migrations_patterns anti-immutable_reedited decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Edit a deployed migration after running in production"}
    return {"clean": False, "reason": "anti-pattern present: Edit a deployed migration after running in production"}
def database_migrations_patterns_anti_single_txn_backfill_decision(clean: bool) -> dict:
    """Decide the database_migrations_patterns anti-single_txn_backfill decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Backfill a full table in a single transaction"}
    return {"clean": False, "reason": "anti-pattern present: Backfill a full table in a single transaction"}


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
