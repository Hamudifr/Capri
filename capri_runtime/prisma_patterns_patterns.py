"""Prisma Patterns patterns core (S719).

Deterministic, stdlib-only model of ECC's `prisma-patterns` skill: Prisma ORM patterns for TypeScript backends covering schema design, query optimization, transactions, bulk operations, migrations, and serverless connections The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (update_many_records, transaction_timeout, migrate_dev_reset, migration_checksum, updated_at_stale, delete_many_unbounded);
* ``PrismaPatternsReview`` / ``review_prisma_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_SCHEMA", "AREA_QUERY", "AREA_TRANSACTIONS", "AREA_BULK", "AREA_MIGRATIONS", "AREA_SERVERLESS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PrismaPatternsReview", "review_prisma_patterns_code", "format_review",
"prisma_patterns_patterns_schema_design_decision", "prisma_patterns_patterns_query_patterns_decision", "prisma_patterns_patterns_transaction_forms_decision", "prisma_patterns_patterns_bulk_operations_decision", "prisma_patterns_patterns_migration_safety_decision", "prisma_patterns_patterns_serverless_connections_decision", "prisma_patterns_patterns_anti_update_many_records_decision", "prisma_patterns_patterns_anti_transaction_timeout_decision", "prisma_patterns_patterns_anti_migrate_dev_reset_decision", "prisma_patterns_patterns_anti_migration_checksum_decision", "prisma_patterns_patterns_anti_updated_at_stale_decision", "prisma_patterns_patterns_anti_delete_many_unbounded_decision", ]

AREA_SCHEMA = "schema_design"
AREA_QUERY = "query_patterns"
AREA_TRANSACTIONS = "transaction_forms"
AREA_BULK = "bulk_operations"
AREA_MIGRATIONS = "migration_safety"
AREA_SERVERLESS = "serverless_connections"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCHEMA: 'Schema design: ID strategies, unique constraints, indexes, and soft-delete columns',
    AREA_QUERY: 'Query patterns: include vs select, DTO mapping, and N+1 avoidance',
    AREA_TRANSACTIONS: 'Transaction forms: array vs interactive form selection and timeout handling',
    AREA_BULK: 'Bulk operations: updateMany and deleteMany semantics and updatedAt handling',
    AREA_MIGRATIONS: 'Migration safety: migrate dev resets, checksums, and expand-and-contract steps',
    AREA_SERVERLESS: 'Serverless connections: connection_limit, pooler config, and hot-reload singletons',
}

IDIOMS: Dict[str, str] = {
    AREA_SCHEMA: 'Choose ID strategies per use case and declare unique constraints and indexes explicitly',
    AREA_QUERY: 'Map entities to response DTOs and prefer select over include on hot paths',
    AREA_TRANSACTIONS: 'Pick the array form for independent steps and the interactive form for dependent ones',
    AREA_BULK: 'Capture IDs before bulk updates and set updatedAt manually on updateMany',
    AREA_MIGRATIONS: 'Use migrate deploy everywhere and expand-and-contract for breaking changes',
    AREA_SERVERLESS: 'Instantiate a single PrismaClient and cap connection_limit to one per instance',
}

ANTI_PATTERNS: Dict[str, str] = {
    'update_many_records': 'updateMany used as if it returns records',
    'transaction_timeout': 'External calls inside interactive transactions',
    'migrate_dev_reset': 'migrate dev on shared environments',
    'migration_checksum': 'Edited migration files breaking checksums',
    'updated_at_stale': 'Stale updatedAt after bulk writes',
    'delete_many_unbounded': 'deleteMany without a where clause',
}

def _check_update_many_records(code: str) -> bool:
    if not re.search(r"updateMany\ result\ treated\ as\ records\ instead\ of\ a\ count", code, re.IGNORECASE):
        return False
    return not re.search(r"\bupdateMany\ result\ treated\ as\ a\ count\ with\ ids\ fetched\ separately\b", code, re.IGNORECASE)

def _check_transaction_timeout(code: str) -> bool:
    if not re.search(r"external\ calls\ placed\ inside\ the\ interactive\ transaction\ block", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexternal\ calls\ placed\ outside\ the\ transaction\ block\b", code, re.IGNORECASE)

def _check_migrate_dev_reset(code: str) -> bool:
    if not re.search(r"migrate\ dev\ used\ on\ shared\ staging\ or\ production\ databases", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmigrate\ deploy\ used\ on\ shared\ staging\ or\ production\ databases\b", code, re.IGNORECASE)

def _check_migration_checksum(code: str) -> bool:
    if not re.search(r"applied\ migration\ file\ edited\ after\ deployment", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmigration\ files\ left\ unedited\ with\ new\ migrations\ created\b", code, re.IGNORECASE)

def _check_updated_at_stale(code: str) -> bool:
    if not re.search(r"updatedAt\ left\ stale\ after\ updateMany\ bulk\ writes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bupdatedAt\ set\ manually\ on\ updateMany\ bulk\ writes\b", code, re.IGNORECASE)

def _check_delete_many_unbounded(code: str) -> bool:
    if not re.search(r"deleteMany\ executed\ without\ a\ where\ clause", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdeleteMany\ executed\ with\ a\ where\ clause\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'update_many_records': _check_update_many_records,
    'transaction_timeout': _check_transaction_timeout,
    'migrate_dev_reset': _check_migrate_dev_reset,
    'migration_checksum': _check_migration_checksum,
    'updated_at_stale': _check_updated_at_stale,
    'delete_many_unbounded': _check_delete_many_unbounded
}

_CLASSIFY_SIGNALS = {
    AREA_SCHEMA: ['schema design', 'id strategies', 'unique constraints'],
    AREA_QUERY: ['query patterns', 'over fetching', 'hot paths'],
    AREA_TRANSACTIONS: ['transaction forms', 'interactive transactions', 'timeout handling'],
    AREA_BULK: ['bulk operations', 'update many', 'delete many'],
    AREA_MIGRATIONS: ['migration safety', 'migrate deploy', 'expand and contract'],
    AREA_SERVERLESS: ['serverless connections', 'connection limits', 'connection exhaustion'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_SCHEMA, AREA_QUERY, AREA_TRANSACTIONS, AREA_BULK, AREA_MIGRATIONS, AREA_SERVERLESS):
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


def prisma_patterns_patterns_schema_design_decision(ok: bool) -> dict:
    """Decide the schema_design decision.

    Grounded in the prisma_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"schema_design": bool, "reason": str}``.
    """
    if ok:
        return {"schema_design": True, "reason": "Choose ID strategies per use case and declare unique constraints and indexes explicitly"}
    return {"schema_design": False, "reason": "the schema_design idiom is not satisfied"}
def prisma_patterns_patterns_query_patterns_decision(ok: bool) -> dict:
    """Decide the query_patterns decision.

    Grounded in the prisma_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"query_patterns": bool, "reason": str}``.
    """
    if ok:
        return {"query_patterns": True, "reason": "Map entities to response DTOs and prefer select over include on hot paths"}
    return {"query_patterns": False, "reason": "the query_patterns idiom is not satisfied"}
def prisma_patterns_patterns_transaction_forms_decision(ok: bool) -> dict:
    """Decide the transaction_forms decision.

    Grounded in the prisma_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transaction_forms": bool, "reason": str}``.
    """
    if ok:
        return {"transaction_forms": True, "reason": "Pick the array form for independent steps and the interactive form for dependent ones"}
    return {"transaction_forms": False, "reason": "the transaction_forms idiom is not satisfied"}
def prisma_patterns_patterns_bulk_operations_decision(ok: bool) -> dict:
    """Decide the bulk_operations decision.

    Grounded in the prisma_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bulk_operations": bool, "reason": str}``.
    """
    if ok:
        return {"bulk_operations": True, "reason": "Capture IDs before bulk updates and set updatedAt manually on updateMany"}
    return {"bulk_operations": False, "reason": "the bulk_operations idiom is not satisfied"}
def prisma_patterns_patterns_migration_safety_decision(ok: bool) -> dict:
    """Decide the migration_safety decision.

    Grounded in the prisma_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"migration_safety": bool, "reason": str}``.
    """
    if ok:
        return {"migration_safety": True, "reason": "Use migrate deploy everywhere and expand-and-contract for breaking changes"}
    return {"migration_safety": False, "reason": "the migration_safety idiom is not satisfied"}
def prisma_patterns_patterns_serverless_connections_decision(ok: bool) -> dict:
    """Decide the serverless_connections decision.

    Grounded in the prisma_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"serverless_connections": bool, "reason": str}``.
    """
    if ok:
        return {"serverless_connections": True, "reason": "Instantiate a single PrismaClient and cap connection_limit to one per instance"}
    return {"serverless_connections": False, "reason": "the serverless_connections idiom is not satisfied"}
def prisma_patterns_patterns_anti_update_many_records_decision(clean: bool) -> dict:
    """Decide the prisma_patterns_patterns anti-update_many_records decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: updateMany used as if it returns records"}
    return {"clean": False, "reason": "anti-pattern present: updateMany used as if it returns records"}
def prisma_patterns_patterns_anti_transaction_timeout_decision(clean: bool) -> dict:
    """Decide the prisma_patterns_patterns anti-transaction_timeout decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: External calls inside interactive transactions"}
    return {"clean": False, "reason": "anti-pattern present: External calls inside interactive transactions"}
def prisma_patterns_patterns_anti_migrate_dev_reset_decision(clean: bool) -> dict:
    """Decide the prisma_patterns_patterns anti-migrate_dev_reset decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: migrate dev on shared environments"}
    return {"clean": False, "reason": "anti-pattern present: migrate dev on shared environments"}
def prisma_patterns_patterns_anti_migration_checksum_decision(clean: bool) -> dict:
    """Decide the prisma_patterns_patterns anti-migration_checksum decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Edited migration files breaking checksums"}
    return {"clean": False, "reason": "anti-pattern present: Edited migration files breaking checksums"}
def prisma_patterns_patterns_anti_updated_at_stale_decision(clean: bool) -> dict:
    """Decide the prisma_patterns_patterns anti-updated_at_stale decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Stale updatedAt after bulk writes"}
    return {"clean": False, "reason": "anti-pattern present: Stale updatedAt after bulk writes"}
def prisma_patterns_patterns_anti_delete_many_unbounded_decision(clean: bool) -> dict:
    """Decide the prisma_patterns_patterns anti-delete_many_unbounded decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: deleteMany without a where clause"}
    return {"clean": False, "reason": "anti-pattern present: deleteMany without a where clause"}


@dataclass(frozen=True)
class PrismaPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_prisma_patterns_code(code: str) -> PrismaPatternsReview:
    area = classify_pattern_area(code)
    return PrismaPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PrismaPatternsReview) -> str:
    lines = ["# Prisma Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
