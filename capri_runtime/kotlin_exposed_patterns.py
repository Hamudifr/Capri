"""JetBrains Exposed ORM patterns core (S414).

Deterministic, stdlib-only model of ECC's `kotlin-exposed-patterns` skill:
database access with JetBrains Exposed ORM including DSL queries, DAO
pattern, transactions, HikariCP connection pooling, Flyway migrations,
and the repository pattern. The skill ships Kotlin examples; the
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (missing transaction scope, non-suspended transaction,
  selectAll without pagination, hardcoded database URL, inline table
  without DAO/repository, unsuspended query);
* ``ExposedReview`` / ``review_exposed_code(code)`` -> a deterministic
  review combining area classification, detected anti-patterns, and
  idiom recommendations;
* ``format_review(review)`` -> render the review report.

The Exposed runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_POOLING", "AREA_MIGRATIONS", "AREA_TABLES", "AREA_DSL",
    "AREA_DAO", "AREA_TRANSACTIONS", "AREA_REPOSITORY", "AREA_JSON",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ExposedReview", "review_exposed_code", "format_review",
"kotlin_exposed_patterns_connection_pooling_decision", "kotlin_exposed_patterns_migrations_decision", "kotlin_exposed_patterns_table_definitions_decision", "kotlin_exposed_patterns_dsl_queries_decision", "kotlin_exposed_patterns_dao_pattern_decision", "kotlin_exposed_patterns_transactions_decision", "kotlin_exposed_patterns_repository_pattern_decision", "kotlin_exposed_patterns_json_columns_decision", "kotlin_exposed_patterns_anti_missing_transaction_scope_decision", "kotlin_exposed_patterns_anti_non_suspended_transaction_decision", "kotlin_exposed_patterns_anti_select_all_without_pagination_decision", "kotlin_exposed_patterns_anti_hardcoded_db_url_decision", "kotlin_exposed_patterns_anti_inline_table_without_dao_decision", "kotlin_exposed_patterns_anti_unsuspended_query_decision", ]

AREA_POOLING = "connection_pooling"
AREA_MIGRATIONS = "migrations"
AREA_TABLES = "table_definitions"
AREA_DSL = "dsl_queries"
AREA_DAO = "dao_pattern"
AREA_TRANSACTIONS = "transactions"
AREA_REPOSITORY = "repository_pattern"
AREA_JSON = "json_columns"

PATTERN_AREAS: Dict[str, str] = {
    AREA_POOLING: "HikariCP connection pooling, HikariConfig",
    AREA_MIGRATIONS: "Flyway migrations, versioned SQL migration scripts",
    AREA_TABLES: "table definitions, DSL/DAO style tables, composite tables",
    AREA_DSL: "DSL queries: select, insert, update, delete, joins, pagination",
    AREA_DAO: "DAO pattern, entity lifecycle, UUIDEntity",
    AREA_TRANSACTIONS: "newSuspendedTransaction, transaction isolation, savepoints",
    AREA_REPOSITORY: "repository interface wrapping Exposed queries",
    AREA_JSON: "JSONB columns, kotlinx.serialization custom column types",
}

IDIOMS: Dict[str, str] = {
    AREA_POOLING: "Configure HikariCP with HikariConfig and connect via DatabaseFactory",
    AREA_MIGRATIONS: "Run versioned Flyway migrations at startup before connecting",
    AREA_TABLES: "Define tables as objects with UUIDTable and column declarations",
    AREA_DSL: "Use the Exposed DSL (selectAll/where/insert/update/deleteWhere) inside transactions",
    AREA_DAO: "Use the DAO style with UUIDEntity entities for entity lifecycle management",
    AREA_TRANSACTIONS: "Run all database operations inside newSuspendedTransaction for coroutine safety",
    AREA_REPOSITORY: "Wrap Exposed queries behind a repository interface for testability",
    AREA_JSON: "Use a jsonb column type backed by kotlinx.serialization for JSON columns",
}


def _missing_transaction_scope(code: str) -> bool:
    # A query/insert without wrapping it in a transaction block.
    has_query = bool(re.search(
        r"\.(selectAll|insertAndGetId|insert|update|deleteWhere|batchInsert|upsert)\s*\(", code
    ))
    has_tx = bool(re.search(r"newSuspendedTransaction|transaction\s*\(|transaction\s*\{", code))
    return has_query and not has_tx


def _non_suspended_transaction(code: str) -> bool:
    return bool(re.search(r"\btransaction\s*[({]", code)) and not bool(
        re.search(r"newSuspendedTransaction", code)
    )


def _select_all_no_pagination(code: str) -> bool:
    return bool(re.search(r"\.selectAll\s*\(\)", code)) and not bool(
        re.search(r"\.limit\s*\(|\.offset\s*\(|count\s*\(", code)
    )


def _hardcoded_db_url(code: str) -> bool:
    return bool(re.search(
        r"jdbc:[a-zA-Z0-9]+:|jdbcUrl\s*=\s*['\"][^'\"]+", code, re.IGNORECASE
    )) and not bool(re.search(r"\$\{|config\.url|getString\s*\(", code))


def _inline_table_no_dao(code: str) -> bool:
    return bool(re.search(r"object\s+\w+\s*:\s*UUIDTable\s*\(", code, re.IGNORECASE)) and not bool(
        re.search(r"\bclass\s+\w+\s*\(\s*id:\s*EntityID|UUIDEntity\b|interface\s+\w+Repository", code, re.IGNORECASE)
    )


def _unsuspended_query(code: str) -> bool:
    # A suspend query function declared without newSuspendedTransaction.
    has_suspend_query = bool(re.search(r"suspend\s+fun\s+\w+.*\(", code))
    has_table = bool(re.search(r"\w+Table\.\w+|EntityClass", code))
    has_tx = bool(re.search(r"newSuspendedTransaction", code))
    return has_suspend_query and has_table and not has_tx


ANTI_PATTERNS: Dict[str, str] = {
    "missing_transaction_scope": "database operation not wrapped in a transaction block",
    "non_suspended_transaction": "blocking transaction() used instead of coroutine-safe newSuspendedTransaction",
    "select_all_without_pagination": "selectAll() without limit/offset/count pagination",
    "hardcoded_db_url": "hardcoded JDBC URL instead of config/env value",
    "inline_table_without_dao": "table object defined without DAO/repository encapsulation",
    "unsuspended_query": "suspend query function not using newSuspendedTransaction",
}
_ANTI_CHECKS = {
    "missing_transaction_scope": _missing_transaction_scope,
    "non_suspended_transaction": _non_suspended_transaction,
    "select_all_without_pagination": _select_all_no_pagination,
    "hardcoded_db_url": _hardcoded_db_url,
    "inline_table_without_dao": _inline_table_no_dao,
    "unsuspended_query": _unsuspended_query,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into an Exposed pattern area.

    Matches keyword signals; defaults to dsl_queries for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_POOLING: ("connection pooling", "hikari", "hikariconfig", "pool", "maximumpoolsize"),
        AREA_MIGRATIONS: ("migrations", "flyway", "migration script", "db/migration", "baselineonmigrate"),
        AREA_TABLES: ("table definition", "tables", "table object", "uuidtable", "composite table", "table()"),
        AREA_DSL: ("dsl query", "dsl", "select", "insert", "update", "delete", "join", "pagination", "batch"),
        AREA_DAO: ("dao pattern", "dao", "entity", "uuidentity", "entity lifecycle"),
        AREA_TRANSACTIONS: ("transaction", "newSuspendedTransaction", "savepoint", "isolation", "transactionisolation"),
        AREA_REPOSITORY: ("repository pattern", "repository", "repository interface"),
        AREA_JSON: ("json column", "jsonb", "json column type", "custom column type"),
    }
    for area in (AREA_POOLING, AREA_MIGRATIONS, AREA_TABLES, AREA_DSL,
                 AREA_DAO, AREA_TRANSACTIONS, AREA_REPOSITORY, AREA_JSON):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DSL


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_DSL])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented Exposed anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def kotlin_exposed_patterns_connection_pooling_decision(ok: bool) -> dict:
    """Decide the connection_pooling decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connection_pooling": bool, "reason": str}``.
    """
    if ok:
        return {"connection_pooling": True, "reason": "Configure HikariCP with HikariConfig and connect via DatabaseFactory"}
    return {"connection_pooling": False, "reason": "the connection_pooling idiom is not satisfied"}
def kotlin_exposed_patterns_migrations_decision(ok: bool) -> dict:
    """Decide the migrations decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"migrations": bool, "reason": str}``.
    """
    if ok:
        return {"migrations": True, "reason": "Run versioned Flyway migrations at startup before connecting"}
    return {"migrations": False, "reason": "the migrations idiom is not satisfied"}
def kotlin_exposed_patterns_table_definitions_decision(ok: bool) -> dict:
    """Decide the table_definitions decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"table_definitions": bool, "reason": str}``.
    """
    if ok:
        return {"table_definitions": True, "reason": "Define tables as objects with UUIDTable and column declarations"}
    return {"table_definitions": False, "reason": "the table_definitions idiom is not satisfied"}
def kotlin_exposed_patterns_dsl_queries_decision(ok: bool) -> dict:
    """Decide the dsl_queries decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dsl_queries": bool, "reason": str}``.
    """
    if ok:
        return {"dsl_queries": True, "reason": "Use the Exposed DSL (selectAll/where/insert/update/deleteWhere) inside transactions"}
    return {"dsl_queries": False, "reason": "the dsl_queries idiom is not satisfied"}
def kotlin_exposed_patterns_dao_pattern_decision(ok: bool) -> dict:
    """Decide the dao_pattern decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dao_pattern": bool, "reason": str}``.
    """
    if ok:
        return {"dao_pattern": True, "reason": "Use the DAO style with UUIDEntity entities for entity lifecycle management"}
    return {"dao_pattern": False, "reason": "the dao_pattern idiom is not satisfied"}
def kotlin_exposed_patterns_transactions_decision(ok: bool) -> dict:
    """Decide the transactions decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transactions": bool, "reason": str}``.
    """
    if ok:
        return {"transactions": True, "reason": "Run all database operations inside newSuspendedTransaction for coroutine safety"}
    return {"transactions": False, "reason": "the transactions idiom is not satisfied"}
def kotlin_exposed_patterns_repository_pattern_decision(ok: bool) -> dict:
    """Decide the repository_pattern decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repository_pattern": bool, "reason": str}``.
    """
    if ok:
        return {"repository_pattern": True, "reason": "Wrap Exposed queries behind a repository interface for testability"}
    return {"repository_pattern": False, "reason": "the repository_pattern idiom is not satisfied"}
def kotlin_exposed_patterns_json_columns_decision(ok: bool) -> dict:
    """Decide the json_columns decision.

    Grounded in the kotlin_exposed_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"json_columns": bool, "reason": str}``.
    """
    if ok:
        return {"json_columns": True, "reason": "Use a jsonb column type backed by kotlinx.serialization for JSON columns"}
    return {"json_columns": False, "reason": "the json_columns idiom is not satisfied"}
def kotlin_exposed_patterns_anti_missing_transaction_scope_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns anti-missing_transaction_scope decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: database operation not wrapped in a transaction block"}
    return {"clean": False, "reason": "anti-pattern present: database operation not wrapped in a transaction block"}
def kotlin_exposed_patterns_anti_non_suspended_transaction_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns anti-non_suspended_transaction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: blocking transaction() used instead of coroutine-safe newSuspendedTransaction"}
    return {"clean": False, "reason": "anti-pattern present: blocking transaction() used instead of coroutine-safe newSuspendedTransaction"}
def kotlin_exposed_patterns_anti_select_all_without_pagination_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns anti-select_all_without_pagination decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: selectAll() without limit/offset/count pagination"}
    return {"clean": False, "reason": "anti-pattern present: selectAll() without limit/offset/count pagination"}
def kotlin_exposed_patterns_anti_hardcoded_db_url_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns anti-hardcoded_db_url decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: hardcoded JDBC URL instead of config/env value"}
    return {"clean": False, "reason": "anti-pattern present: hardcoded JDBC URL instead of config/env value"}
def kotlin_exposed_patterns_anti_inline_table_without_dao_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns anti-inline_table_without_dao decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: table object defined without DAO/repository encapsulation"}
    return {"clean": False, "reason": "anti-pattern present: table object defined without DAO/repository encapsulation"}
def kotlin_exposed_patterns_anti_unsuspended_query_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns anti-unsuspended_query decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: suspend query function not using newSuspendedTransaction"}
    return {"clean": False, "reason": "anti-pattern present: suspend query function not using newSuspendedTransaction"}


@dataclass(frozen=True)
class ExposedReview:
    """A deterministic Exposed code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_exposed_code(code: str) -> ExposedReview:
    """Review Exposed code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return ExposedReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: ExposedReview) -> str:
    """Render the Exposed code review report."""
    lines = ["# Exposed Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
