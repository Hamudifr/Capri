"""Secure coding (S50): output encoding, access control, dependency safety.

A dependency-free reference model of the secure-coding layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Output encoding (HTML, JS, URL, SQL-literal) for preventing injection
- Parameterized-query enforcement model (rejecting raw query construction)
- Access control: roles, permissions, policy evaluation
- Resource-ownership checks (IDOR / broken access control defense)
- Dependency safety: vulnerable-version matching and SBOM generation
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field


class SecureCodingError(ValueError):
    """Raised for invalid secure-coding inputs."""


# ---------------------------------------------------------------------------
# Output encoding
# ---------------------------------------------------------------------------

def encode_html(value: str) -> str:
    """HTML-encode a value (XSS defense at the output boundary)."""
    return html.escape(value, quote=True)


def encode_js(value: str) -> str:
    """JavaScript-encode a value for safe inclusion in a script context."""
    replacements = {
        "\\": "\\\\", "'": "\\'", '"': '\\"', "<": "\\x3c", ">": "\\x3e",
        "`": "\\x60", "/": "\\/", "\n": "\\n", "\r": "\\r",
    }
    return "".join(replacements.get(c, c) for c in value)


def encode_url(value: str) -> str:
    """URL-encode a value (query-parameter injection defense)."""
    from urllib.parse import quote
    return quote(value, safe="")


def encode_sql_literal(value: str) -> str:
    """SQL-literal-encode a value (defense-in-depth; parameterized queries
    remain the primary defense)."""
    return value.replace("'", "''")


# ---------------------------------------------------------------------------
# Parameterized-query enforcement
# ---------------------------------------------------------------------------

# Signatures of raw query construction (SQL injection root cause).
_RAW_QUERY_SIGNATURES: dict[str, re.Pattern[str]] = {
    "string_concat": re.compile(r"['\"]\s*\+", re.IGNORECASE),
    "fstring_in_query": re.compile(r"(execute|executemany)\s*\(\s*f['\"]", re.IGNORECASE),
    "percent_format": re.compile(r"(execute|executemany)\s*\([^)]*%\s*\(", re.IGNORECASE),
    "format_in_query": re.compile(r"(execute|executemany)\s*\([^)]*\.format\s*\(", re.IGNORECASE),
}


def detect_raw_query(code: str) -> list[str]:
    """Return the raw-query construction signatures found in code.

    Finding these means SQL injection risk — the fix is parameterized
    queries with placeholders.
    """
    return [name for name, pattern in _RAW_QUERY_SIGNATURES.items() if pattern.search(code)]


def is_parameterized(query: str) -> bool:
    """True if a query uses placeholders (parameterized), not string
    interpolation."""
    return bool(re.search(r"[?%s]|:\w+", query))


# ---------------------------------------------------------------------------
# Access control
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Role:
    """A role with a set of permissions."""

    name: str
    permissions: frozenset[str]


@dataclass
class AccessPolicy:
    """Role-based access policy: role -> permissions."""

    roles: dict[str, Role] = field(default_factory=dict)

    def add_role(self, role: Role) -> None:
        self.roles[role.name] = role

    def is_allowed(self, role_name: str, permission: str) -> bool:
        """True if the role has the permission (deny by default)."""
        role = self.roles.get(role_name)
        if role is None:
            return False
        return permission in role.permissions

    def effective_permissions(self, role_name: str) -> frozenset[str]:
        """The permissions a role has (empty for unknown roles)."""
        role = self.roles.get(role_name)
        return role.permissions if role else frozenset()


@dataclass(frozen=True)
class Resource:
    """A resource with an owner (for ownership-based access control)."""

    id: str
    owner: str


def can_access_resource(user: str, resource: Resource, policy: AccessPolicy,
                        permission: str = "read") -> bool:
    """Access control with ownership: a user may access a resource if their
    role has the permission AND (they own it OR a shared-role grant exists).

    This is the IDOR (insecure direct object reference) defense: the
    resource's owner is part of the decision, not just the role.
    """
    if not policy.is_allowed(_role_for(user, policy), permission):
        return False
    return user == resource.owner or _is_shared(user, resource, policy)


def _role_for(user: str, policy: AccessPolicy) -> str:
    # Simple model: role name = "role:" + user (real systems map users to
    # roles in a directory).
    return f"role:{user}"


def _is_shared(user: str, resource: Resource, policy: AccessPolicy) -> bool:
    """A resource is shared if the owner granted the user's role access."""
    owner_role = f"role:{resource.owner}"
    return policy.is_allowed(owner_role, f"share:{user}")


# ---------------------------------------------------------------------------
# Dependency safety
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class KnownVulnerability:
    """A known vulnerable package/version range."""

    package: str
    vulnerable_versions: frozenset[str]
    cve: str = ""
    severity: str = "high"


@dataclass
class DependencyScan:
    """Result of scanning dependencies against known vulnerabilities."""

    installed: dict[str, str]  # package -> version
    vulnerabilities: list[KnownVulnerability]

    def vulnerable_packages(self) -> list[str]:
        """Installed packages matching a known-vulnerable version."""
        found: list[str] = []
        for vuln in self.vulnerabilities:
            version = self.installed.get(vuln.package)
            if version is not None and version in vuln.vulnerable_versions:
                found.append(vuln.package)
        return found

    def is_clean(self) -> bool:
        return not self.vulnerable_packages()


def scan_dependencies(installed: dict[str, str],
                      vulnerabilities: list[KnownVulnerability]) -> DependencyScan:
    """Scan installed packages against the known-vulnerability list."""
    return DependencyScan(dict(installed), list(vulnerabilities))


def generate_sbom(installed: dict[str, str]) -> str:
    """Generate a minimal SBOM (software bill of materials) listing."""
    lines = ["# SBOM", "packages:"]
    for package, version in sorted(installed.items()):
        lines.append(f"  - {package}@{version}")
    return "\n".join(lines)
