"""Cloud security (S51): IAM, resource policy, encryption, misconfiguration.

A dependency-free reference model of the cloud-security layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- IAM policy model: Effect (Allow/Deny), Actions, Resources, Conditions
- Policy evaluation: does the policy set permit an action on a resource
  (deny overrides, explicit allow required)
- Resource policy: public-access detection (bucket-style)
- Encryption model: at-rest, in-transit, encryption context
- Misconfiguration detection: public resources, wildcard actions,
  missing encryption
"""

from __future__ import annotations

from dataclasses import dataclass, field


class CloudSecurityError(ValueError):
    """Raised for invalid cloud-security inputs."""


# ---------------------------------------------------------------------------
# IAM policy
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IAMStatement:
    """One IAM policy statement: effect + actions + resources + conditions."""

    effect: str  # "allow" | "deny"
    actions: frozenset[str]
    resources: frozenset[str]
    conditions: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.effect not in ("allow", "deny"):
            raise CloudSecurityError(f"unknown effect: {self.effect!r}")


@dataclass
class IAMPolicy:
    """A set of IAM statements."""

    statements: list[IAMStatement] = field(default_factory=list)

    def add(self, statement: IAMStatement) -> None:
        self.statements.append(statement)

    def evaluate(self, action: str, resource: str, context: dict[str, str] | None = None) -> str:
        """Evaluate an action on a resource: "allow" or "deny".

        A statement matches when the action is listed (or the wildcard
        ``*`` / prefix wildcard like ``s3:*`` is present) and the resource
        matches. Deny statements always win (explicit deny overrides
        allow). If no statement matches, the default is deny (least
        privilege).
        """
        context = context or {}
        allowed = False
        for statement in self.statements:
            if not _action_matches(statement.actions, action):
                continue
            if resource not in statement.resources and "*" not in statement.resources:
                continue
            if not _conditions_match(statement.conditions, context):
                continue
            if statement.effect == "deny":
                return "deny"
            allowed = True
        return "allow" if allowed else "deny"


def _action_matches(actions: frozenset[str], action: str) -> bool:
    """True if the action is listed, or covered by a wildcard (``*`` or
    a prefix wildcard such as ``s3:*``)."""
    if "*" in actions:
        return True
    for listed in actions:
        if listed == action:
            return True
        if listed.endswith(":*") and action.startswith(listed[:-1]):
            return True
    return False


def _conditions_match(conditions: dict[str, str], context: dict[str, str]) -> bool:
    """All conditions must hold for the statement to match."""
    return all(context.get(key) == value for key, value in conditions.items())


# ---------------------------------------------------------------------------
# Resource policy and public access
# ---------------------------------------------------------------------------

@dataclass
class ResourcePolicy:
    """A cloud resource policy (e.g., an S3 bucket policy)."""

    name: str
    public: bool = False
    encryption_at_rest: bool = False
    encryption_in_transit: bool = False
    versioning: bool = False

    @property
    def is_secure(self) -> bool:
        """A resource is secure: not public, encrypted at rest and in transit."""
        return not self.public and self.encryption_at_rest and self.encryption_in_transit


def audit_resource(resource: ResourcePolicy) -> list[str]:
    """Return the misconfigurations found on a resource."""
    issues: list[str] = []
    if resource.public:
        issues.append("publicly accessible")
    if not resource.encryption_at_rest:
        issues.append("missing encryption at rest")
    if not resource.encryption_in_transit:
        issues.append("missing encryption in transit")
    return issues


# ---------------------------------------------------------------------------
# Misconfiguration detection
# ---------------------------------------------------------------------------

# Wildcard actions indicate over-permissive IAM (least-privilege violation).
WILDCARD_ACTION = "*"


def find_wildcard_statements(policy: IAMPolicy) -> list[IAMStatement]:
    """Statements granting the wildcard action (over-permissive risk).

    Matches ``*`` and prefix wildcards such as ``s3:*``.
    """
    return [
        s for s in policy.statements
        if "*" in s.actions or any(a.endswith(":*") for a in s.actions)
    ]


@dataclass
class CloudAudit:
    """Result of auditing a cloud environment."""

    policies: dict[str, IAMPolicy] = field(default_factory=dict)
    resources: dict[str, ResourcePolicy] = field(default_factory=dict)

    def add_policy(self, name: str, policy: IAMPolicy) -> None:
        self.policies[name] = policy

    def add_resource(self, resource: ResourcePolicy) -> None:
        self.resources[resource.name] = resource

    def findings(self) -> list[str]:
        """All security findings across policies and resources."""
        issues: list[str] = []
        for name, policy in self.policies.items():
            wildcards = find_wildcard_statements(policy)
            if wildcards:
                issues.append(f"policy {name}: wildcard action grants")
        for name, resource in self.resources.items():
            for issue in audit_resource(resource):
                issues.append(f"resource {name}: {issue}")
        return issues

    def is_clean(self) -> bool:
        return not self.findings()


# ---------------------------------------------------------------------------
# Encryption context
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EncryptionContext:
    """The encryption context: what the data is, who may access it."""

    purpose: str
    tenant: str
    key_scope: str = "tenant"  # "tenant" | "global" | "per_object"

    def matches(self, required: dict[str, str]) -> bool:
        """True if the context satisfies the required conditions."""
        values = {"purpose": self.purpose, "tenant": self.tenant, "key_scope": self.key_scope}
        return all(values.get(k) == v for k, v in required.items())
