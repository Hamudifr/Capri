"""MySQL / MariaDB patterns core (S400).

Deterministic, stdlib-only model of ECC's `mysql-patterns` skill: schema
design, indexing, query patterns, transactions, connection pools,
diagnostics, replication, and configuration for MySQL and MariaDB
production backends. The skill ships SQL/config examples and tables; the
adoptable deterministic core is the **classification, idiom selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the pattern
  area a concern or code snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended technique for an
  area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (SELECT * in hot paths, deep OFFSET pagination, no FK
  index, long transactions, direct DML on mysql.user, admin grants to
  app users, stale pooled connections, replica reads after writes);
* ``MySQLReview`` / ``review_mysql_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The MySQL runtime is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCHEMA", "AREA_INDEXING", "AREA_QUERY", "AREA_TRANSACTIONS",
    "AREA_POOLS", "AREA_DIAGNOSTICS", "AREA_REPLICATION", "AREA_CONFIG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "MySQLReview", "review_mysql_code", "format_review",
]

AREA_SCHEMA = "schema_design"
AREA_INDEXING = "indexing"
AREA_QUERY = "query_patterns"
AREA_TRANSACTIONS = "transactions"
AREA_POOLS = "connection_pools"
AREA_DIAGNOSTICS = "diagnostics"
AREA_REPLICATION = "replication"
AREA_CONFIG = "configuration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCHEMA: "table design, column types, defaults, surrogate keys, charsets",
    AREA_INDEXING: "composite index order, EXPLAIN, selective predicates",
    AREA_QUERY: "upserts, keyset pagination, JSON fields, full-text search",
    AREA_TRANSACTIONS: "short transactions, lock order, SKIP LOCKED, deadlocks",
    AREA_POOLS: "connection pool sizing, recycle, pre-ping",
    AREA_DIAGNOSTICS: "processlist, InnoDB status, slow query log, EXPLAIN",
    AREA_REPLICATION: "read replicas, replica lag, read-after-write routing",
    AREA_CONFIG: "mysqld memory, connections, durability, binlog settings",
}

# Recommended technique per area.
IDIOMS: Dict[str, str] = {
    AREA_SCHEMA: "Use BIGINT UNSIGNED surrogate keys, DECIMAL for money, utf8mb4, and DATETIME with UTC managed by the app",
    AREA_INDEXING: "Order composite indexes by equality predicates first, then range/sort columns, and EXPLAIN before changing an index",
    AREA_QUERY: "Use keyset pagination instead of deep OFFSET, expose generated columns for JSON paths, and use full-text search for text",
    AREA_TRANSACTIONS: "Keep transactions short, lock rows in a consistent order, and use SKIP LOCKED only for queue-style work",
    AREA_POOLS: "Size pools to the workload, recycle below wait_timeout, and enable pre-ping to survive failover",
    AREA_DIAGNOSTICS: "Start with SHOW PROCESSLIST, SHOW ENGINE INNODB STATUS, and the slow query log before tuning",
    AREA_REPLICATION: "Monitor replica lag and SQL/IO thread health; never route read-after-write flows to a replica immediately",
    AREA_CONFIG: "Treat configuration as a prompt for review; size buffer pool, connections, and durability from the workload",
}

# Anti-pattern -> detection predicate over code text.
def _select_star_hot(code: str) -> bool:
    return bool(re.search(r"SELECT\s+\*", code, re.IGNORECASE))


def _deep_offset(code: str) -> bool:
    return bool(re.search(r"\bOFFSET\s+\d", code, re.IGNORECASE)) or bool(
        re.search(r"\bLIMIT\s+\d+\s+,\s*\d+", code, re.IGNORECASE)
    )


def _no_fk_index(code: str) -> bool:
    return bool(re.search(r"\bFOREIGN\s+KEY\b", code, re.IGNORECASE)) and not bool(
        re.search(r"\bINDEX\b|\bKEY\s+\w+", code, re.IGNORECASE)
    )


def _long_transaction(code: str) -> bool:
    return bool(re.search(r"\bSTART\s+TRANSACTION\b", code, re.IGNORECASE)) and bool(
        re.search(r"(http|fetch|axios|api|request)\w*|sleep\s*\(|time\.sleep", code)
    )


def _direct_dml_mysql_user(code: str) -> bool:
    return bool(re.search(r"(UPDATE|INSERT|DELETE)\s+(INTO\s+)?mysql\.user\b", code, re.IGNORECASE))


def _admin_grants_app(code: str) -> bool:
    return bool(re.search(r"GRANT\s+ALL\s+PRIVILEGES\b", code, re.IGNORECASE)) or bool(
        re.search(r"GRANT\s+\*\s*\.\s*\*", code, re.IGNORECASE)
    )


def _stale_pool(code: str) -> bool:
    return bool(re.search(r"pool_recycle\s*=\s*(\d{4,})", code))


def _replica_read_after_write(code: str) -> bool:
    return bool(re.search(r"\b(replica|slave)\b", code, re.IGNORECASE)) and bool(
        re.search(r"(write|update|insert|after.{0,20}write)", code, re.IGNORECASE)
    )


ANTI_PATTERNS: Dict[str, str] = {
    "select_star": "SELECT * in hot paths (over-fetching, brittle clients)",
    "deep_offset": "deep OFFSET pagination (linear scans, slow pages)",
    "no_fk_index": "no index on foreign-key joins",
    "long_transaction": "long transactions (lock waits, large undo history)",
    "direct_dml_mysql_user": "direct DML against mysql.user (grant-table corruption risk)",
    "admin_grants_app": "application user with admin grants (high blast radius)",
    "stale_pool": "pool recycle above wait_timeout (stale pooled connections)",
    "replica_read_after_write": "replica reads after writes (stale user-facing state)",
}
_ANTI_CHECKS = {
    "select_star": _select_star_hot,
    "deep_offset": _deep_offset,
    "no_fk_index": _no_fk_index,
    "long_transaction": _long_transaction,
    "direct_dml_mysql_user": _direct_dml_mysql_user,
    "admin_grants_app": _admin_grants_app,
    "stale_pool": _stale_pool,
    "replica_read_after_write": _replica_read_after_write,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or code snippet into a MySQL pattern area.

    Matches keyword signals; defaults to schema_design for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_SCHEMA: ("schema design", "table design", "column type", "surrogate key", "charset", "utf8mb4", "create table"),
        AREA_INDEXING: ("indexing", "composite index", "index strategy", "selective predicate", "index order"),
        AREA_QUERY: ("query pattern", "upsert", "keyset pagination", "json field", "full-text", "offset pagination", "upsert query"),
        AREA_TRANSACTIONS: ("transaction", "lock order", "skip locked", "deadlock", "for update", "start transaction"),
        AREA_POOLS: ("connection pool", "pool size", "pool_recycle", "pool_pre_ping", "connection pools"),
        AREA_DIAGNOSTICS: ("diagnostics", "processlist", "innodb status", "slow query log", "explain analyze", "slow log"),
        AREA_REPLICATION: ("replication", "replica", "slave", "replica lag", "read replica", "read-after-write"),
        AREA_CONFIG: ("configuration", "mysqld", "innodb_buffer_pool", "max_connections", "binlog", "server configuration"),
    }
    for area in (AREA_SCHEMA, AREA_INDEXING, AREA_QUERY, AREA_TRANSACTIONS,
                 AREA_POOLS, AREA_DIAGNOSTICS, AREA_REPLICATION, AREA_CONFIG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCHEMA


def select_idiom(area: str) -> str:
    """Return the recommended technique for a pattern area."""
    return IDIOMS.get(area, IDIOMS[AREA_SCHEMA])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented MySQL anti-patterns in code text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class MySQLReview:
    """A deterministic MySQL code review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_mysql_code(code: str) -> MySQLReview:
    """Review MySQL code: classify the area, detect anti-patterns,
    recommend a technique."""
    area = classify_pattern_area(code)
    return MySQLReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: MySQLReview) -> str:
    """Render the MySQL code review report."""
    lines = ["# MySQL Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
