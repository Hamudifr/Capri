"""S159: identity and access management (IAM) security.

Encodes the identity / federation / session object model: identities,
federated providers (OAuth/OIDC/SAML), MFA/WebAuthn/passkey posture,
authorization grants, session binding, and IAM risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, List, Tuple

__all__ = [
    "Identity",
    "FederatedProvider",
    "MFAMethod",
    "AuthSession",
    "IAMError",
    "ProviderVerdict",
    "MFAVerdict",
    "SessionVerdict",
    "GrantVerdict",
    "check_provider",
    "check_mfa",
    "check_session",
    "check_grant",
    "score_iam_risk",
]


class IAMError(ValueError):
    """Raised on invalid IAM model input."""


@dataclass(frozen=True)
class Identity:
    identity_id: str
    subject: str
    privilege_level: str = "standard"

    def __post_init__(self) -> None:
        if not self.identity_id or not self.subject:
            raise IAMError("identity_id and subject are required")
        if self.privilege_level not in ("standard", "privileged",
                                        "admin", "root"):
            raise IAMError("invalid privilege_level")


@dataclass(frozen=True)
class FederatedProvider:
    provider_id: str
    protocol: str
    supports_mfa: bool
    validates_metadata: bool
    require_https: bool

    def __post_init__(self) -> None:
        if not self.provider_id:
            raise IAMError("provider_id is required")
        if self.protocol not in ("oauth2", "oidc", "saml", "ldap"):
            raise IAMError("invalid federation protocol")


@dataclass(frozen=True)
class MFAMethod:
    method: str
    enabled: bool
    verified: bool = True

    def __post_init__(self) -> None:
        if self.method not in ("totp", "webauthn", "passkey", "sms",
                               "email", "push"):
            raise IAMError("invalid MFA method")


@dataclass(frozen=True)
class AuthSession:
    session_id: str
    identity: Identity
    mfa_verified: bool
    bound_to_device: bool
    max_lifetime_minutes: float = 60.0

    def __post_init__(self) -> None:
        if not self.session_id:
            raise IAMError("session_id is required")


@dataclass(frozen=True)
class Grant:
    grant_id: str
    identity: Identity
    resource: str
    permissions: Tuple[str, ...]
    approved: bool


@dataclass(frozen=True)
class ProviderVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class MFAVerdict:
    enforced: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SessionVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class GrantVerdict:
    allowed: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class IAMRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_provider(provider: FederatedProvider) -> ProviderVerdict:
    """Check a federated identity provider's trust posture."""
    reasons: List[str] = []
    if not provider.require_https:
        reasons.append("provider-no-https")
    if provider.protocol in ("oauth2", "oidc") and not \
            provider.validates_metadata:
        reasons.append("metadata-not-validated")
    if not provider.supports_mfa:
        reasons.append("provider-no-mfa-support")
    return ProviderVerdict(safe=not reasons, reasons=tuple(reasons))


def check_mfa(methods: Tuple[MFAMethod, ...]) -> MFAVerdict:
    """Check MFA posture: at least one enabled, verified method."""
    reasons: List[str] = []
    if not methods:
        reasons.append("no-mfa-methods")
    enabled = [m for m in methods if m.enabled]
    if not enabled:
        reasons.append("mfa-disabled")
    verified = [m for m in enabled if m.verified]
    if not verified:
        reasons.append("mfa-not-verified")
    weak = {"sms", "email"}
    if all(m.method in weak for m in verified):
        reasons.append("mfa-only-weak-channels")
    return MFAVerdict(enforced=not reasons, reasons=tuple(reasons))


def check_session(session: AuthSession) -> SessionVerdict:
    """Check session binding and lifetime posture."""
    reasons: List[str] = []
    if not session.mfa_verified:
        reasons.append("session-mfa-missing")
    if not session.bound_to_device:
        reasons.append("session-unbound-device")
    if session.max_lifetime_minutes > 240.0:
        reasons.append("session-lifetime-too-long")
    return SessionVerdict(safe=not reasons, reasons=tuple(reasons))


def check_grant(grant: Grant,
                allowed_permissions: FrozenSet[str]) -> GrantVerdict:
    """Check a permission grant against the allowed set and approval."""
    reasons: List[str] = []
    if not grant.approved:
        reasons.append("grant-unapproved")
    for perm in grant.permissions:
        if perm not in allowed_permissions:
            reasons.append("grant-permission-not-allowed")
            break
    if grant.identity.privilege_level in ("admin", "root") and \
            not grant.approved:
        reasons.append("privileged-grant-unapproved")
    return GrantVerdict(allowed=not reasons, reasons=tuple(reasons))


def score_iam_risk(identity: Identity,
                   provider: ProviderVerdict,
                   mfa: MFAVerdict,
                   session: SessionVerdict,
                   grants: Tuple[GrantVerdict, ...]) -> IAMRisk:
    """Score IAM risk from provider, MFA, session, and grant posture."""
    score = 0.0
    factors: List[str] = []
    if not provider.safe:
        score += 25.0
        factors.extend(provider.reasons)
    if not mfa.enforced:
        score += 25.0
        factors.extend(mfa.reasons)
    if not session.safe:
        score += 20.0
        factors.extend(session.reasons)
    for gv in grants:
        if not gv.allowed:
            score += 15.0
            factors.extend(gv.reasons)
            break
    if identity.privilege_level in ("admin", "root") and \
            not mfa.enforced:
        score += 10.0
        factors.append("privileged-no-mfa")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return IAMRisk(score, level, tuple(factors))
