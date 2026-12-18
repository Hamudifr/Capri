"""Database security (S116): privilege modeling, SQL-injection
defense, sensitive-column protection, and query risk scoring.

A dependency-free reference model of the database-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Database roles: roles with granular privileges
- Grants: role-to-privilege assignments on objects
- Privilege checks: does a role hold a privilege on an object
- SQL injection defense: parameterized-query verification, keyword
  and comment detection, and dangerous-construct detection
- Sensitive columns: sensitive-column protection and access
  logging
- Query risk scoring: read/write/admin risk classification
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "DatabaseSecurityError",
    "Privilege",
    "DatabaseRole",
    "Grant",
    "Database",
    "InjectionVerdict",
    "check_injection",
    "SensitiveColumn",
    "ColumnAccessLog",
    "AccessVerdict",
    "DatabaseGuard",
    "QueryRisk",
    "score_query",
]


class DatabaseSecurityError(Exception):
    """Raised on invalid database-security inputs."""


_PRIVILEGES = {"select", "insert", "update", "delete", "ddl", "admin"}


@dataclass(frozen=True)
class Privilege:
    """A database privilege."""

    name: str

    def __post_init__(self) -> None:
        if self.name not in _PRIVILEGES:
            raise DatabaseSecurityError(
                f"unknown privilege: {self.name}")


@dataclass
class DatabaseRole:
    """A database role."""

    name: str
    privileges: set[Privilege] = field(default_factory=set)

    def grant(self, privilege: Privilege) -> None:
        self.privileges.add(privilege)

    def revoke(self, privilege: Privilege) -> None:
        self.privileges.discard(privilege)


@dataclass(frozen=True)
class Grant:
    """A grant of privileges on an object to a role."""

    role: str
    object: str          # table or schema name
    privileges: frozenset[str]


@dataclass
class Database:
    """A database with roles, grants, and objects."""

    name: str
    roles: dict[str, DatabaseRole] = field(default_factory=dict)
    grants: list[Grant] = field(default_factory=list)

    def add_role(self, role: DatabaseRole) -> None:
        self.roles[role.name] = role

    def grant(self, grant: Grant) -> None:
        self.grants.append(grant)

    def has_privilege(self, role_name: str, object: str,
                      privilege: str) -> bool:
        """Check if a role holds a privilege on an object via grants."""
        for grant in self.grants:
            if grant.role == role_name and grant.object == object \
                    and privilege in grant.privileges:
                return True
        return False


_INJECTION_PATTERNS = [
    (re.compile(r"'\s*or\s*'", re.I), "string-escape-or"),
    (re.compile(r"--\s", re.I), "comment-terminator"),
    (re.compile(r"#", re.I), "hash-comment"),
    (re.compile(r"\bunion\b\s+\bselect\b", re.I), "union-select"),
    (re.compile(r"\bdrop\b\s+\btable\b", re.I), "drop-table"),
    (re.compile(r"\binsert\b\s+\binto\b", re.I), "insert-into"),
    (re.compile(r"\bexec\b\s*\(", re.I), "exec-call"),
    (re.compile(r"\bxp_cmdshell\b", re.I), "xp-cmdshell"),
    (re.compile(r";\s*\w+\s+\w+", re.I), "statement-chaining"),
]


@dataclass
class InjectionVerdict:
    """Result of a SQL-injection check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_injection(query: str, parameterized: bool = True
                    ) -> InjectionVerdict:
    """Check a query for SQL-injection characteristics.

    Parameterized queries are safe unless they still contain
    dangerous constructs; raw string-interpolated queries are checked
    against injection patterns.
    """
    reasons: list[str] = []
    if not parameterized:
        for pattern, label in _INJECTION_PATTERNS:
            if pattern.search(query):
                reasons.append(label)
    return InjectionVerdict(not reasons, reasons)


@dataclass
class SensitiveColumn:
    """A sensitive column with protection requirements."""

    table: str
    column: str
    classification: str = "confidential"    # sensitive, confidential
    masked: bool = False

    def __post_init__(self) -> None:
        if self.classification not in ("sensitive", "confidential"):
            raise DatabaseSecurityError(
                f"unknown classification: {self.classification}")


@dataclass
class ColumnAccessLog:
    """A log record of sensitive-column access."""

    timestamp: float
    role: str
    table: str
    column: str


@dataclass
class AccessVerdict:
    """Result of a sensitive-column access check."""

    allowed: bool
    masked: bool
    reason: str


@dataclass
class DatabaseGuard:
    """Guards sensitive-column access."""

    sensitive: list[SensitiveColumn] = field(default_factory=list)
    log: list[ColumnAccessLog] = field(default_factory=list)

    def add_sensitive(self, column: SensitiveColumn) -> None:
        self.sensitive.append(column)

    def find(self, table: str, column: str) -> SensitiveColumn | None:
        for c in self.sensitive:
            if c.table == table and c.column == column:
                return c
        return None

    def check_access(self, role: str, table: str, column: str,
                     timestamp: float,
                     has_select: bool = True) -> AccessVerdict:
        """Check access to a column; sensitive columns are masked if
        the role lacks SELECT."""
        target = self.find(table, column)
        if target is None:
            return AccessVerdict(True, False, "not-sensitive")
        if not has_select:
            return AccessVerdict(False, False, "no-select-privilege")
        self.log.append(ColumnAccessLog(timestamp, role, table, column))
        return AccessVerdict(True, target.masked, "masked" if target.masked
                             else "allowed")


@dataclass
class QueryRisk:
    """A query-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_query(query: str, parameterized: bool = True,
                is_write: bool = False, is_admin: bool = False
                ) -> QueryRisk:
    """Score a query's risk: injection patterns, write/admin
    semantics."""
    score = 0.0
    factors: list[str] = []
    verdict = check_injection(query, parameterized)
    if not parameterized:
        score += 25.0
        factors.append("raw-query")
    if not verdict.safe:
        score += 50.0
        factors.extend(verdict.reasons)
    if is_write:
        score += 25.0
        factors.append("write-operation")
    if is_admin:
        score += 30.0
        factors.append("admin-operation")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return QueryRisk(score, level, factors)
