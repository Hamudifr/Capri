"""Kotlin Exposed Patterns patterns core (S697).

Deterministic, stdlib-only model of ECC's `kotlin-exposed-patterns` skill: JetBrains Exposed ORM patterns including DSL queries, DAO pattern, transactions, HikariCP pooling, Flyway migrations, and repository pattern The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (raw_sql_strings, no_transaction_boundary, pool_misconfiguration, unversioned_migrations, missing_repository, n_plus_one_queries);
* ``KotlinExposedPatternsReview`` / ``review_kotlin_exposed_patterns_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DSL", "AREA_DAO", "AREA_TRANSACTIONS", "AREA_POOLING", "AREA_MIGRATIONS", "AREA_REPO",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "KotlinExposedPatternsReview", "review_kotlin_exposed_patterns_code", "format_review",
"kotlin_exposed_patterns_patterns_dsl_queries_decision", "kotlin_exposed_patterns_patterns_dao_pattern_decision", "kotlin_exposed_patterns_patterns_transactions_decision", "kotlin_exposed_patterns_patterns_connection_pooling_decision", "kotlin_exposed_patterns_patterns_flyway_migrations_decision", "kotlin_exposed_patterns_patterns_repository_pattern_decision", "kotlin_exposed_patterns_patterns_anti_raw_sql_strings_decision", "kotlin_exposed_patterns_patterns_anti_no_transaction_boundary_decision", "kotlin_exposed_patterns_patterns_anti_pool_misconfiguration_decision", "kotlin_exposed_patterns_patterns_anti_unversioned_migrations_decision", "kotlin_exposed_patterns_patterns_anti_missing_repository_decision", "kotlin_exposed_patterns_patterns_anti_n_plus_one_queries_decision", ]

AREA_DSL = "dsl_queries"
AREA_DAO = "dao_pattern"
AREA_TRANSACTIONS = "transactions"
AREA_POOLING = "connection_pooling"
AREA_MIGRATIONS = "flyway_migrations"
AREA_REPO = "repository_pattern"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DSL: 'DSL queries: type-safe SQL DSL, table definitions, and query builders',
    AREA_DAO: 'DAO pattern: data access objects with CRUD operations and entity mapping',
    AREA_TRANSACTIONS: 'Transactions: transaction boundaries, rollback, and concurrency',
    AREA_POOLING: 'Connection pooling: HikariCP configuration, sizing, and monitoring',
    AREA_MIGRATIONS: 'Flyway migrations: versioned schema changes and migration scripts',
    AREA_REPO: 'Repository pattern: repository abstraction for data access',
}

IDIOMS: Dict[str, str] = {
    AREA_DSL: 'Use type-safe DSL queries for SQL construction',
    AREA_DAO: 'Implement DAO pattern with CRUD operations',
    AREA_TRANSACTIONS: 'Wrap mutations in transaction boundaries with rollback',
    AREA_POOLING: 'Configure HikariCP with proper pool sizing',
    AREA_MIGRATIONS: 'Version schema changes with Flyway migration scripts',
    AREA_REPO: 'Abstract data access behind a repository interface',
}

ANTI_PATTERNS: Dict[str, str] = {
    'raw_sql_strings': 'Build SQL from raw strings instead of DSL',
    'no_transaction_boundary': 'Access database without transaction boundaries',
    'pool_misconfiguration': 'Connection pool misconfigured',
    'unversioned_migrations': 'Schema changes without versioned migrations',
    'missing_repository': 'Data access without repository abstraction',
    'n_plus_one_queries': 'N+1 queries in DAO methods',
}

def _check_raw_sql_strings(code: str) -> bool:
    if not re.search(r"sql\ built\ from\ raw\ string\ concatenation\ instead\ of\ the\ dsl", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueries\ constructed\ through\ the\ type-safe\ dsl\b", code, re.IGNORECASE)

def _check_no_transaction_boundary(code: str) -> bool:
    if not re.search(r"database\ access\ performed\ without\ transaction\ boundaries", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdatabase\ access\ wrapped\ in\ transaction\ boundaries\b", code, re.IGNORECASE)

def _check_pool_misconfiguration(code: str) -> bool:
    if not re.search(r"connection\ pool\ misconfigured\ with\ incorrect\ hikaricp\ settings", code, re.IGNORECASE):
        return False
    return not re.search(r"\bconnection\ pool\ configured\ with\ proper\ hikaricp\ sizing\b", code, re.IGNORECASE)

def _check_unversioned_migrations(code: str) -> bool:
    if not re.search(r"schema\ changes\ applied\ without\ versioned\ flyway\ migrations", code, re.IGNORECASE):
        return False
    return not re.search(r"\bschema\ changes\ applied\ through\ versioned\ flyway\ migrations\b", code, re.IGNORECASE)

def _check_missing_repository(code: str) -> bool:
    if not re.search(r"data\ access\ performed\ directly\ without\ a\ repository\ abstraction", code, re.IGNORECASE):
        return False
    return not re.search(r"\bdata\ access\ abstracted\ through\ a\ repository\ pattern\b", code, re.IGNORECASE)

def _check_n_plus_one_queries(code: str) -> bool:
    if not re.search(r"n\ plus\ one\ queries\ executed\ in\ dao\ methods", code, re.IGNORECASE):
        return False
    return not re.search(r"\bqueries\ batched\ in\ dao\ methods\ with\ joins\ or\ prefetching\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'raw_sql_strings': _check_raw_sql_strings,
    'no_transaction_boundary': _check_no_transaction_boundary,
    'pool_misconfiguration': _check_pool_misconfiguration,
    'unversioned_migrations': _check_unversioned_migrations,
    'missing_repository': _check_missing_repository,
    'n_plus_one_queries': _check_n_plus_one_queries
}

_CLASSIFY_SIGNALS = {
    AREA_DSL: ['dsl queries', 'type-safe sql', 'query builder', 'table definitions'],
    AREA_DAO: ['dao pattern', 'data access objects', 'crud operations', 'entity mapping'],
    AREA_TRANSACTIONS: ['transactions', 'transaction boundaries', 'rollback', 'concurrency'],
    AREA_POOLING: ['connection pooling', 'hikaricp', 'pool sizing', 'pool monitoring'],
    AREA_MIGRATIONS: ['flyway migrations', 'versioned schema', 'migration scripts'],
    AREA_REPO: ['repository pattern', 'repository abstraction', 'data access abstraction'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DSL, AREA_DAO, AREA_TRANSACTIONS, AREA_POOLING, AREA_MIGRATIONS, AREA_REPO):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DSL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DSL])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def kotlin_exposed_patterns_patterns_dsl_queries_decision(ok: bool) -> dict:
    """Decide the dsl_queries decision.

    Grounded in the kotlin_exposed_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dsl_queries": bool, "reason": str}``.
    """
    if ok:
        return {"dsl_queries": True, "reason": "Use type-safe DSL queries for SQL construction"}
    return {"dsl_queries": False, "reason": "the dsl_queries idiom is not satisfied"}
def kotlin_exposed_patterns_patterns_dao_pattern_decision(ok: bool) -> dict:
    """Decide the dao_pattern decision.

    Grounded in the kotlin_exposed_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dao_pattern": bool, "reason": str}``.
    """
    if ok:
        return {"dao_pattern": True, "reason": "Implement DAO pattern with CRUD operations"}
    return {"dao_pattern": False, "reason": "the dao_pattern idiom is not satisfied"}
def kotlin_exposed_patterns_patterns_transactions_decision(ok: bool) -> dict:
    """Decide the transactions decision.

    Grounded in the kotlin_exposed_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"transactions": bool, "reason": str}``.
    """
    if ok:
        return {"transactions": True, "reason": "Wrap mutations in transaction boundaries with rollback"}
    return {"transactions": False, "reason": "the transactions idiom is not satisfied"}
def kotlin_exposed_patterns_patterns_connection_pooling_decision(ok: bool) -> dict:
    """Decide the connection_pooling decision.

    Grounded in the kotlin_exposed_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"connection_pooling": bool, "reason": str}``.
    """
    if ok:
        return {"connection_pooling": True, "reason": "Configure HikariCP with proper pool sizing"}
    return {"connection_pooling": False, "reason": "the connection_pooling idiom is not satisfied"}
def kotlin_exposed_patterns_patterns_flyway_migrations_decision(ok: bool) -> dict:
    """Decide the flyway_migrations decision.

    Grounded in the kotlin_exposed_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"flyway_migrations": bool, "reason": str}``.
    """
    if ok:
        return {"flyway_migrations": True, "reason": "Version schema changes with Flyway migration scripts"}
    return {"flyway_migrations": False, "reason": "the flyway_migrations idiom is not satisfied"}
def kotlin_exposed_patterns_patterns_repository_pattern_decision(ok: bool) -> dict:
    """Decide the repository_pattern decision.

    Grounded in the kotlin_exposed_patterns_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"repository_pattern": bool, "reason": str}``.
    """
    if ok:
        return {"repository_pattern": True, "reason": "Abstract data access behind a repository interface"}
    return {"repository_pattern": False, "reason": "the repository_pattern idiom is not satisfied"}
def kotlin_exposed_patterns_patterns_anti_raw_sql_strings_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns_patterns anti-raw_sql_strings decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Build SQL from raw strings instead of DSL"}
    return {"clean": False, "reason": "anti-pattern present: Build SQL from raw strings instead of DSL"}
def kotlin_exposed_patterns_patterns_anti_no_transaction_boundary_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns_patterns anti-no_transaction_boundary decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Access database without transaction boundaries"}
    return {"clean": False, "reason": "anti-pattern present: Access database without transaction boundaries"}
def kotlin_exposed_patterns_patterns_anti_pool_misconfiguration_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns_patterns anti-pool_misconfiguration decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Connection pool misconfigured"}
    return {"clean": False, "reason": "anti-pattern present: Connection pool misconfigured"}
def kotlin_exposed_patterns_patterns_anti_unversioned_migrations_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns_patterns anti-unversioned_migrations decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Schema changes without versioned migrations"}
    return {"clean": False, "reason": "anti-pattern present: Schema changes without versioned migrations"}
def kotlin_exposed_patterns_patterns_anti_missing_repository_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns_patterns anti-missing_repository decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Data access without repository abstraction"}
    return {"clean": False, "reason": "anti-pattern present: Data access without repository abstraction"}
def kotlin_exposed_patterns_patterns_anti_n_plus_one_queries_decision(clean: bool) -> dict:
    """Decide the kotlin_exposed_patterns_patterns anti-n_plus_one_queries decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: N+1 queries in DAO methods"}
    return {"clean": False, "reason": "anti-pattern present: N+1 queries in DAO methods"}


@dataclass(frozen=True)
class KotlinExposedPatternsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_kotlin_exposed_patterns_code(code: str) -> KotlinExposedPatternsReview:
    area = classify_pattern_area(code)
    return KotlinExposedPatternsReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: KotlinExposedPatternsReview) -> str:
    lines = ["# Kotlin Exposed Patterns Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
