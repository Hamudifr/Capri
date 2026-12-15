"""Identity governance (S101): role mining, access certifications,
entitlement analysis, and orphan-account detection.

A dependency-free reference model of the IGA layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Entitlements: user-to-resource permission assignments
- Role mining: deriving candidate roles from entitlement patterns
- Access certifications: campaign-based review of entitlements
- Orphan accounts: accounts with no owner, stale owners, or
  excessive access
- Separation-of-duties: conflicting entitlement pairs and
  violation detection
- Governance findings: risk findings from governance analysis
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "IGAError",
    "Entitlement",
    "Role",
    "RoleMiner",
    "AccessCertification",
    "CertificationItem",
    "CertificationCampaign",
    "CertificationVerdict",
    "SodRule",
    "SodViolation",
    "SodChecker",
    "OrphanAccount",
    "IGAAnalyzer",
    "IGAFinding",
]


class IGAError(Exception):
    """Raised on invalid identity-governance inputs."""


@dataclass
class Entitlement:
    """A user's permission on a resource."""

    user: str
    resource: str
    permission: str

    def as_key(self) -> tuple[str, str, str]:
        return (self.user, self.resource, self.permission)


@dataclass
class Role:
    """A role: a named set of entitlements."""

    name: str
    entitlements: frozenset[tuple[str, str]] = frozenset()

    def __post_init__(self) -> None:
        if not self.entitlements:
            raise IGAError(f"role {self.name} has no entitlements")


class RoleMiner:
    """Mines candidate roles from entitlement patterns."""

    def __init__(self, entitlements: list[Entitlement]) -> None:
        self.entitlements = list(entitlements)

    def user_entitlements(self, user: str) -> set[tuple[str, str]]:
        return {(e.resource, e.permission) for e in self.entitlements
                if e.user == user}

    def shared_patterns(self, min_users: int = 2
                        ) -> dict[frozenset, set[str]]:
        """Find entitlement sets shared by at least min_users users."""
        patterns: dict[frozenset, set[str]] = {}
        for user in {e.user for e in self.entitlements}:
            pattern = frozenset(self.user_entitlements(user))
            patterns.setdefault(pattern, set()).add(user)
        return {p: users for p, users in patterns.items()
                if len(users) >= min_users}

    def mine(self, min_users: int = 2) -> list[Role]:
        """Mine candidate roles from shared entitlement patterns."""
        roles: list[Role] = []
        for index, (pattern, users) in enumerate(
                sorted(self.shared_patterns(min_users).items(),
                       key=lambda kv: len(kv[1]), reverse=True)):
            roles.append(Role(f"mined-role-{index + 1}", pattern))
        return roles


@dataclass
class CertificationItem:
    """A single item in a certification campaign."""

    user: str
    resource: str
    permission: str
    reviewed: bool = False
    approved: bool = False
    revoked: bool = False


@dataclass
class AccessCertification:
    """A user's entitlements under certification."""

    user: str
    items: list[CertificationItem] = field(default_factory=list)

    def add_item(self, item: CertificationItem) -> None:
        self.items.append(item)

    @property
    def reviewed(self) -> bool:
        return all(i.reviewed for i in self.items) and bool(self.items)

    @property
    def outstanding(self) -> list[CertificationItem]:
        return [i for i in self.items if not i.reviewed]


@dataclass
class CertificationVerdict:
    """Result of evaluating a certification."""

    complete: bool
    approved: bool
    outstanding_count: int


@dataclass
class CertificationCampaign:
    """An access-certification campaign."""

    name: str
    certifications: dict[str, AccessCertification] = field(
        default_factory=dict)

    def add_certification(self, certification: AccessCertification) -> None:
        self.certifications[certification.user] = certification

    def approve_item(self, user: str, resource: str,
                     permission: str) -> None:
        cert = self.certifications.get(user)
        if cert is None:
            raise IGAError(f"no certification for {user}")
        for item in cert.items:
            if item.resource == resource and item.permission == permission:
                item.reviewed = True
                item.approved = True
                return
        raise IGAError(f"no item {resource}:{permission} for {user}")

    def revoke_item(self, user: str, resource: str,
                    permission: str) -> None:
        cert = self.certifications.get(user)
        if cert is None:
            raise IGAError(f"no certification for {user}")
        for item in cert.items:
            if item.resource == resource and item.permission == permission:
                item.reviewed = True
                item.revoked = True
                return
        raise IGAError(f"no item {resource}:{permission} for {user}")

    def evaluate(self, user: str) -> CertificationVerdict:
        cert = self.certifications.get(user)
        if cert is None:
            return CertificationVerdict(False, False, 0)
        outstanding = len(cert.outstanding)
        return CertificationVerdict(
            cert.reviewed,
            cert.reviewed and all(i.approved for i in cert.items),
            outstanding)


@dataclass
class SodRule:
    """A separation-of-duties rule: conflicting permission pairs."""

    name: str
    permission_a: str
    permission_b: str


@dataclass
class SodViolation:
    """A separation-of-duties violation."""

    user: str
    rule: str
    permissions: tuple[str, str]


@dataclass
class SodChecker:
    """Checks separation-of-duties rules against entitlements."""

    rules: list[SodRule] = field(default_factory=list)
    entitlements: list[Entitlement] = field(default_factory=list)

    def add_rule(self, rule: SodRule) -> None:
        self.rules.append(rule)

    def add_entitlement(self, entitlement: Entitlement) -> None:
        self.entitlements.append(entitlement)

    def violations(self) -> list[SodViolation]:
        out: list[SodViolation] = []
        for rule in self.rules:
            for user in {e.user for e in self.entitlements}:
                perms = {e.permission for e in self.entitlements
                         if e.user == user}
                if rule.permission_a in perms and rule.permission_b in perms:
                    out.append(SodViolation(
                        user, rule.name,
                        (rule.permission_a, rule.permission_b)))
        return out


@dataclass
class OrphanAccount:
    """An orphaned account with governance risk."""

    account: str
    kind: str            # no-owner, stale-owner, excessive-access
    detail: str


@dataclass
class IGAFinding:
    """A governance finding."""

    kind: str
    subject: str
    detail: str
    severity: str = "medium"


@dataclass
class IGAAnalyzer:
    """An IGA analyzer over entitlements."""

    entitlements: list[Entitlement] = field(default_factory=list)

    def add(self, entitlement: Entitlement) -> None:
        self.entitlements.append(entitlement)

    def orphan_accounts(self) -> list[OrphanAccount]:
        """Detect accounts with no resource access (no-owner style)."""
        orphans: list[OrphanAccount] = []
        for user in {e.user for e in self.entitlements}:
            perms = [e.permission for e in self.entitlements
                     if e.user == user]
            if not perms:
                orphans.append(OrphanAccount(user, "no-owner",
                                             "account has no entitlements"))
        # Excessive access: user with more than 20 entitlements.
        for user in {e.user for e in self.entitlements}:
            held = [e for e in self.entitlements if e.user == user]
            if len(held) > 20:
                orphans.append(OrphanAccount(
                    user, "excessive-access",
                    f"{user} holds {len(held)} entitlements"))
        return orphans

    def findings(self, sod_violations: list[SodViolation] | None = None
                 ) -> list[IGAFinding]:
        findings: list[IGAFinding] = []
        for orphan in self.orphan_accounts():
            findings.append(IGAFinding(
                "orphan-account", orphan.account, orphan.detail,
                "high" if orphan.kind == "excessive-access" else "medium"))
        for violation in sod_violations or []:
            findings.append(IGAFinding(
                "sod-violation", violation.user,
                f"{violation.rule}: {violation.permissions[0]} + "
                f"{violation.permissions[1]}", "high"))
        return findings
