"""Prisma ORM patterns core (S393).

Deterministic, stdlib-only model of ECC's `prisma-patterns` skill: schema
design, query optimization, transactions, pagination, error handling,
connection pooling, and migrations for Prisma ORM in TypeScript backends.
The skill ships code examples and prose; the adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the Prisma
  pattern area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (updateMany returning count not records, $transaction
  interactive timeout, migrate dev on shared DB, manually edited
  migration file, breaking schema change in one migration, @updatedAt
  skipped on bulk writes, soft-delete + findUniqueOrThrow leak,
  deleteMany without where);
* ``PrismaReview`` / ``review_prisma_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The Prisma runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCHEMA", "AREA_QUERY", "AREA_TRANSACTIONS", "AREA_PAGINATION",
    "AREA_ERRORS", "AREA_POOL", "AREA_MIGRATIONS", "AREA_BULK",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PrismaReview", "review_prisma_code", "format_review",
"prisma_schema_design_decision", ]

AREA_SCHEMA = "schema_design"
AREA_QUERY = "query_optimization"
AREA_TRANSACTIONS = "transactions"
AREA_PAGINATION = "pagination"
AREA_ERRORS = "error_handling"
AREA_POOL = "connection_pooling"
AREA_MIGRATIONS = "migrations"
AREA_BULK = "bulk_operations"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCHEMA: "ID strategy, schema defaults, indexes, include vs select, DTO mapping",
    AREA_QUERY: "avoid N+1, include vs select, relation joins",
    AREA_TRANSACTIONS: "array vs interactive transaction form; external calls outside",
    AREA_PAGINATION: "cursor pagination with limit+1 pop; secondary sort key",
    AREA_ERRORS: "PrismaClientKnownRequestError codes P2002/P2025/P2003; translate at boundary",
    AREA_POOL: "PrismaClient singleton; connection_limit=1; external pooler",
    AREA_MIGRATIONS: "migrate deploy in CI; expand-and-contract; checksums",
    AREA_BULK: "updateMany/deleteMany count semantics; @updatedAt on bulk writes",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_SCHEMA: "Use cuid IDs by default, index every FK/WHERE/ORDER BY column, declare deletedAt upfront, and map entities to DTOs",
    AREA_QUERY: "Avoid N+1 with include; prefer select on hot paths; benchmark relationJoins on large 1:N sets",
    AREA_TRANSACTIONS: "Use array form for independent ops, interactive form when later steps depend, and keep external calls outside the transaction",
    AREA_PAGINATION: "Use cursor pagination with limit+1 pop and a secondary unique sort key to prevent unstable pagination",
    AREA_ERRORS: "Catch PrismaClientKnownRequestError at the service boundary and translate to domain errors",
    AREA_POOL: "Instantiate PrismaClient once via a singleton; cap connection_limit to 1 and use an external pooler in serverless",
    AREA_MIGRATIONS: "Use migrate deploy in CI/CD, migrate dev only locally, and use expand-and-contract for breaking changes",
    AREA_BULK: "Capture IDs before bulk updates, set updatedAt manually in updateMany, and always pass where to deleteMany",
}

# Anti-pattern -> detection predicate over code text.
def _update_many_returns_count(code: str) -> bool:
    # updateMany result indexed like records (users[0]) when it only returns { count }
    return "updateMany" in code and bool(re.search(r"\b\w+\s*\[\s*0\s*\]", code))


def _transaction_interactive_timeout(code: str) -> bool:
    return "async (tx)" in code and bool(
        re.search(r"\b(send|fetch|axios|request|http)\w*", code, re.IGNORECASE)
    )


def _migrate_dev_shared(code: str) -> bool:
    return bool(re.search(r"migrate\s+dev\b", code)) and bool(
        re.search(r"\b(production|prod|staging|shared)\b", code, re.IGNORECASE)
    )


def _edited_migration_file(code: str) -> bool:
    return bool(re.search(r"P3006|checksum\s+mismatch|edit\s+the\s+migration", code, re.IGNORECASE))


def _breaking_single_migration(code: str) -> bool:
    return bool(re.search(r"NOT\s+NULL", code, re.IGNORECASE)) and bool(
        re.search(r"\b(rename|drop|alter)\b", code, re.IGNORECASE)
    ) and "expand" not in code.lower() and "contract" not in code.lower()


def _updated_at_skipped_bulk(code: str) -> bool:
    return "updateMany" in code and "updatedAt" not in code


def _soft_delete_unique_leak(code: str) -> bool:
    return "findUniqueOrThrow" in code and "deletedAt" in code


def _delete_many_no_where(code: str) -> bool:
    return bool(re.search(r"\.deleteMany\s*\(\s*\)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "update_many_count_as_records": "updateMany returns { count } not records; indexing the result is undefined",
    "transaction_interactive_timeout": "external call inside interactive $transaction exceeds the 5s default",
    "migrate_dev_shared": "migrate dev on shared/staging/production can reset the database",
    "edited_migration_file": "manually editing an applied migration file causes P3006 checksum mismatch",
    "breaking_single_migration": "breaking schema change (NOT NULL/rename) applied in one migration instead of expand-and-contract",
    "updated_at_skipped_bulk": "@updatedAt is skipped on updateMany; updatedAt stays stale",
    "soft_delete_unique_leak": "findUniqueOrThrow with deletedAt leaks soft-deleted rows; use findFirstOrThrow",
    "delete_many_no_where": "deleteMany without a where clause wipes the entire table",
}
_ANTI_CHECKS = {
    "update_many_count_as_records": _update_many_returns_count,
    "transaction_interactive_timeout": _transaction_interactive_timeout,
    "migrate_dev_shared": _migrate_dev_shared,
    "edited_migration_file": _edited_migration_file,
    "breaking_single_migration": _breaking_single_migration,
    "updated_at_skipped_bulk": _updated_at_skipped_bulk,
    "soft_delete_unique_leak": _soft_delete_unique_leak,
    "delete_many_no_where": _delete_many_no_where,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a Prisma pattern area.

    Matches keyword signals; defaults to schema_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_SCHEMA: ("schema", "id strategy", "cuid", "uuid", "autoincrement", "@unique", "index", "include vs select", "dto mapping", "model "),
        AREA_QUERY: ("query optimization", "n+1", "include", "select", "relation join", "findmany", "over-fetch"),
        AREA_TRANSACTIONS: ("transaction", "$transaction", "tx", "interactive form", "array form"),
        AREA_PAGINATION: ("pagination", "cursor", "take", "skip", "orderby"),
        AREA_ERRORS: ("error handling", "prismaclientknownrequesterror", "p2002", "p2025", "p2003", "domain error"),
        AREA_POOL: ("connection pool", "connection_limit", "prismaclient singleton", "globalthis", "serverless", "pooler", "connection exhaustion"),
        AREA_MIGRATIONS: ("migration", "migrate deploy", "migrate dev", "expand-and-contract", "checksum"),
        AREA_BULK: ("bulk", "updatemany", "deletemany", "bulk operation", "bulk write"),
    }
    for area in (AREA_SCHEMA, AREA_QUERY, AREA_TRANSACTIONS, AREA_PAGINATION,
                 AREA_ERRORS, AREA_POOL, AREA_MIGRATIONS, AREA_BULK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCHEMA


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SCHEMA])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Prisma anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def prisma_schema_design_decision(indexed: bool) -> Dict[str, object]:
    """Decide the Prisma schema-design decision.

    Mirrors the schema_design idiom: cuid IDs by default, index every
    FK/WHERE/ORDER BY column, declare deletedAt upfront, map entities to
    DTO maps.

    Args:
        indexed: whether FK/WHERE/ORDER BY columns are indexed.

    Returns:
        ``{"indexed": bool, "reason": str}``.
    """
    if indexed:
        return {"indexed": True, "reason": "cuid IDs, FK/WHERE/ORDER BY columns indexed, deletedAt declared"}
    return {"indexed": False, "reason": "missing indexes or deletedAt; index FK/WHERE/ORDER BY and declare deletedAt"}


def prisma_query_optimization_decision(n1_fixed: bool) -> Dict[str, object]:
    """Decide the Prisma query-optimization decision.

    Mirrors the query_optimization idiom: avoid N+1 with include;
    prefer select on hot paths; benchmark relationJoins on large 1:N sets.

    Args:
        n1_fixed: whether N+1 is avoided with include.

    Returns:
        ``{"n1_fixed": bool, "reason": str}``.
    """
    if n1_fixed:
        return {"n1_fixed": True, "reason": "N+1 avoided with include, select on hot paths, relationJoins benchmarked"}
    return {"n1_fixed": False, "reason": "N+1 present; use include and select on hot paths"}


def prisma_transactions_decision(appropriate: bool) -> Dict[str, object]:
    """Decide the Prisma transactions decision.

    Mirrors the transactions idiom: array form for independent ops,
    interactive form when later steps depend, keep external calls outside.

    Args:
        appropriate: whether the transaction form matches the need.

    Returns:
        ``{"appropriate": bool, "reason": str}``.
    """
    if appropriate:
        return {"appropriate": True, "reason": "array form for independent ops, interactive for dependent, external calls outside"}
    return {"appropriate": False, "reason": "transaction form mismatched; match array vs interactive form to the need"}


def prisma_pagination_decision(cursor: bool) -> Dict[str, object]:
    """Decide the Prisma pagination decision.

    Mirrors the pagination idiom: cursor pagination with limit+1 pop and
    a secondary unique sort key to prevent unstable pagination.

    Args:
        cursor: whether cursor pagination with a unique sort key is used.

    Returns:
        ``{"cursor": bool, "reason": str}``.
    """
    if cursor:
        return {"cursor": True, "reason": "cursor pagination with limit+1 pop and a unique secondary sort key"}
    return {"cursor": False, "reason": "unstable offset pagination; use cursor pagination with a unique sort key"}


def prisma_error_handling_decision(translated: bool) -> Dict[str, object]:
    """Decide the Prisma error-handling decision.

    Mirrors the error_handling idiom: catch
    PrismaClientKnownRequestError at the service boundary and translate to
    domain errors.

    Args:
        translated: whether known errors are translated to domain errors.

    Returns:
        ``{"translated": bool, "reason": str}``.
    """
    if translated:
        return {"translated": True, "reason": "PrismaClientKnownRequestError caught and translated to domain errors"}
    return {"translated": False, "reason": "Prisma errors leak to callers; translate them at the service boundary"}


def prisma_connection_pooling_decision(singleton: bool) -> Dict[str, object]:
    """Decide the Prisma connection-pooling decision.

    Mirrors the connection_pooling idiom: instantiate PrismaClient once
    via a singleton; cap connection_limit to 1 and use an external pooler
    in serverless.

    Args:
        singleton: whether PrismaClient is a singleton with capped connections.

    Returns:
        ``{"singleton": bool, "reason": str}``.
    """
    if singleton:
        return {"singleton": True, "reason": "PrismaClient singleton with connection_limit capped and an external pooler"}
    return {"singleton": False, "reason": "client not a singleton; instantiate once and cap the connection limit"}


def prisma_migrations_decision(deploy_flow: bool) -> Dict[str, object]:
    """Decide the Prisma migrations decision.

    Mirrors the migrations idiom: migrate deploy in CI/CD, migrate dev
    only locally, expand-and-contract for breaking changes.

    Args:
        deploy_flow: whether CI/CD uses migrate deploy.

    Returns:
        ``{"deploy_flow": bool, "reason": str}``.
    """
    if deploy_flow:
        return {"deploy_flow": True, "reason": "migrate deploy in CI/CD, migrate dev local, expand-and-contract breaking changes"}
    return {"deploy_flow": False, "reason": "migrate dev used in CI/CD; use migrate deploy and expand-and-contract"}


def prisma_bulk_operations_decision(safe: bool) -> Dict[str, object]:
    """Decide the Prisma bulk-operations decision.

    Mirrors the bulk_operations idiom: capture IDs before bulk updates,
    set updatedAt manually in updateMany, always pass where to deleteMany.

    Args:
        safe: whether bulk ops capture IDs and always pass where.

    Returns:
        ``{"safe": bool, "reason": str}``.
    """
    if safe:
        return {"safe": True, "reason": "IDs captured before bulk updates, updatedAt set manually, where passed to deleteMany"}
    return {"safe": False, "reason": "bulk ops unsafe; capture IDs, set updatedAt, and always pass where"}


def prisma_anti_delete_many_no_where_decision(has_where: bool) -> Dict[str, object]:
    """Decide the Prisma anti-delete-many-no-where decision.

    Args:
        has_where: whether deleteMany always passes a where clause.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if has_where:
        return {"clean": True, "reason": "deleteMany always passes a where clause"}
    return {"clean": False, "reason": "deleteMany without where; always pass a where clause"}


def prisma_anti_soft_delete_leak_decision(declared: bool) -> Dict[str, object]:
    """Decide the Prisma anti-soft-delete-unique-leak decision.

    Args:
        declared: whether deletedAt is declared so unique constraints are scoped.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if declared:
        return {"clean": True, "reason": "deletedAt declared upfront, scoping unique constraints"}
    return {"clean": False, "reason": "soft-delete unique leak; declare deletedAt upfront"}


def prisma_anti_updated_at_skipped_decision(set_manually: bool) -> Dict[str, object]:
    """Decide the Prisma anti-updated-at-skipped-bulk decision.

    Args:
        set_manually: whether updatedAt is set manually in updateMany.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if set_manually:
        return {"clean": True, "reason": "updatedAt set manually in updateMany"}
    return {"clean": False, "reason": "updatedAt skipped in bulk update; set it manually"}


def prisma_anti_breaking_single_decision(expand_contract: bool) -> Dict[str, object]:
    """Decide the Prisma anti-breaking-single-migration decision.

    Args:
        expand_contract: whether breaking changes use expand-and-contract.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if expand_contract:
        return {"clean": True, "reason": "breaking changes use expand-and-contract across migrations"}
    return {"clean": False, "reason": "breaking change in a single migration; use expand-and-contract"}


@dataclass(frozen=True)
class PrismaReview:
    """A deterministic Prisma code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_prisma_code(code: str) -> PrismaReview:
    """Review Prisma code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return PrismaReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: PrismaReview) -> str:
    """Render the Prisma code review report."""
    lines = ["# Prisma Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
