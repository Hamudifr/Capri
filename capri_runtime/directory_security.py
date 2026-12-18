"""Directory security (S128): Active Directory / LDAP modeling,
Kerberos-style authentication, delegation and privilege-path
analysis.

A dependency-free reference model of the directory-services layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Directory objects: users, groups, computers, services
- Group membership: nested group resolution
- Kerberos-style authentication: ticket-granting flow
- Delegated rights: service-account delegation checks
- Privilege paths: reachability analysis via group membership
- Directory risk scoring: weak delegation, path exposure
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "DirectorySecurityError",
    "DirectoryObject",
    "DirectoryService",
    "KerberosTicket",
    "DelegationVerdict",
    "check_delegation",
    "PrivilegePath",
    "find_privilege_paths",
    "DirectoryRisk",
    "score_directory_risk",
]


class DirectorySecurityError(Exception):
    """Raised on invalid directory-security inputs."""


@dataclass
class DirectoryObject:
    """A directory object (user, group, computer, service)."""

    name: str
    object_type: str = "user"    # user, group, computer, service
    members: set[str] = field(default_factory=set)
    delegated_services: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        valid = {"user", "group", "computer", "service"}
        if self.object_type not in valid:
            raise DirectorySecurityError(
                f"unknown object type: {self.object_type}")


@dataclass
class DirectoryService:
    """A directory service holding objects."""

    name: str
    objects: dict[str, DirectoryObject] = field(default_factory=dict)

    def add(self, obj: DirectoryObject) -> None:
        self.objects[obj.name] = obj

    def get(self, name: str) -> DirectoryObject | None:
        return self.objects.get(name)

    def members_of(self, name: str) -> set[str]:
        """Resolve a group's members including nested groups."""
        seen: set[str] = set()
        to_visit = [name]
        while to_visit:
            obj = self.objects.get(to_visit.pop())
            if obj is None or obj.name in seen:
                continue
            seen.add(obj.name)
            if obj.object_type == "group":
                to_visit.extend(m for m in obj.members if m != name)
        return seen - {name}


@dataclass
class KerberosTicket:
    """A Kerberos-style ticket."""

    principal: str
    service: str
    session_key_hash: str

    def is_valid(self, valid_keys: frozenset[str]) -> bool:
        return self.session_key_hash in valid_keys


@dataclass
class DelegationVerdict:
    """Result of a delegation check."""

    allowed: bool
    reason: str


def check_delegation(service_account: DirectoryObject,
                     target_service: str,
                     allowed_services: frozenset[str]
                     ) -> DelegationVerdict:
    """Check whether a service account may delegate to a service."""
    if target_service in allowed_services:
        return DelegationVerdict(True, "delegation-allowed")
    return DelegationVerdict(False, "delegation-not-allowed")


@dataclass
class PrivilegePath:
    """A privilege path: a principal reaching a resource via groups."""

    principal: str
    resource: str
    chain: list[str]


def find_privilege_paths(service: DirectoryService,
                         principal: str,
                         resource: str) -> list[PrivilegePath]:
    """Find all group-membership paths from a principal to a
    resource."""
    paths: list[PrivilegePath] = []

    def _explore(current: str, chain: list[str]) -> None:
        if current == resource:
            paths.append(PrivilegePath(principal, resource, chain))
            return
        obj = service.get(current)
        if obj is None:
            return
        for member in obj.members:
            if member not in chain:
                _explore(member, chain + [member])

    obj = service.get(principal)
    if obj is None:
        return paths
    for member in obj.members:
        _explore(member, [principal, member])
    return paths


@dataclass
class DirectoryRisk:
    """A directory-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_directory_risk(service: DirectoryService,
                         weak_delegations: int = 0,
                         exposed_paths: int = 0) -> DirectoryRisk:
    """Score directory risk from delegation and path exposure."""
    score = 0.0
    factors: list[str] = []
    score += min(weak_delegations * 25.0, 50.0)
    if weak_delegations:
        factors.append("weak-delegations")
    score += min(exposed_paths * 20.0, 40.0)
    if exposed_paths:
        factors.append("exposed-privilege-paths")
    # Service accounts in broad groups raise base risk.
    for obj in service.objects.values():
        if obj.object_type == "service" and len(obj.members) > 5:
            score += 10.0
            factors.append("broad-service-group")
            break
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return DirectoryRisk(score, level, factors)
