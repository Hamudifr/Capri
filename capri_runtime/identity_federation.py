"""Identity federation & SSO (S62): SAML-style assertions, OIDC-style
token flows, cross-domain trust.

A dependency-free reference model of the identity-federation layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Identity providers (IdP) and service providers (SP) with trust
  relationships
- Assertion model: subject, conditions (audience, validity window),
  authentication context
- SSO flow: authentication at the IdP, assertion issued to the SP,
  assertion validation at the SP (audience, expiry, signature)
- Session federation: cross-SP session propagation and single logout
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field


class FederationError(ValueError):
    """Raised for invalid federation inputs."""


# ---------------------------------------------------------------------------
# Providers and trust
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Provider:
    """An identity provider or service provider with a realm."""

    entity_id: str
    realm: str
    kind: str  # "idp" | "sp"


@dataclass
class TrustRegistry:
    """Trust relationships between IdPs and SPs (which SPs trust which
    IdPs)."""

    _trusts: set[tuple[str, str]] = field(default_factory=set)

    def add_trust(self, idp: str, sp: str) -> None:
        self._trusts.add((idp, sp))

    def is_trusted(self, idp: str, sp: str) -> bool:
        """True if the SP trusts the IdP (cross-domain trust gate)."""
        return (idp, sp) in self._trusts


# ---------------------------------------------------------------------------
# Assertions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Assertion:
    """A signed identity assertion issued by an IdP for a subject."""

    issuer: str            # IdP entity id
    subject: str
    audience: str          # the SP the assertion is for
    issued_at: float
    expires_at: float
    signature: str         # HMAC over the assertion fields

    def is_valid(self, now: float) -> bool:
        """Validity window check."""
        return self.issued_at <= now <= self.expires_at


def issue_assertion(idp: str, subject: str, audience: str, now: float,
                    valid_for: float, secret: str) -> Assertion:
    """Issue a signed assertion."""
    expires_at = now + valid_for
    payload = f"{idp}|{subject}|{audience}|{now}|{expires_at}"
    signature = hmac.new(secret.encode(), payload.encode(),
                         hashlib.sha256).hexdigest()
    return Assertion(idp, subject, audience, now, expires_at, signature)


def validate_assertion(assertion: Assertion, now: float, secret: str,
                       expected_audience: str,
                       trust: TrustRegistry) -> str:
    """Validate an assertion at the SP: signature, trust, audience, and
    expiry. Returns the subject on success; raises otherwise."""
    payload = f"{assertion.issuer}|{assertion.subject}|{assertion.audience}" \
              f"|{assertion.issued_at}|{assertion.expires_at}"
    expected_sig = hmac.new(secret.encode(), payload.encode(),
                            hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, assertion.signature):
        raise FederationError("assertion signature invalid")
    if not trust.is_trusted(assertion.issuer, expected_audience):
        raise FederationError(f"issuer {assertion.issuer!r} not trusted by "
                              f"{expected_audience!r}")
    if assertion.audience != expected_audience:
        raise FederationError("audience mismatch")
    if not assertion.is_valid(now):
        raise FederationError("assertion expired or not yet valid")
    return assertion.subject


# ---------------------------------------------------------------------------
# SSO session
# ---------------------------------------------------------------------------

@dataclass
class SSOSession:
    """A federated single sign-on session at the IdP."""

    subject: str
    idp: str
    authenticated_at: float
    active: bool = True

    def logout(self) -> None:
        """Single logout: end the session."""
        self.active = False


@dataclass
class SSOService:
    """The SSO coordination service: IdP-side sessions and SP-side
    session mappings."""

    idp_sessions: dict[str, SSOSession] = field(default_factory=dict)
    sp_sessions: dict[tuple[str, str], str] = field(default_factory=dict)

    def login(self, subject: str, idp: str, now: float) -> SSOSession:
        """Authenticate at the IdP and open an SSO session."""
        session = SSOSession(subject, idp, authenticated_at=now)
        self.idp_sessions[subject] = session
        return session

    def propagate(self, subject: str, sp: str) -> str:
        """Propagate the IdP session to an SP (session federation).

        Returns the SP-side session id."""
        if subject not in self.idp_sessions:
            raise FederationError("no IdP session for subject")
        session = self.idp_sessions[subject]
        if not session.active:
            raise FederationError("IdP session is logged out")
        session_id = hashlib.sha256(f"{subject}:{sp}".encode()).hexdigest()[:16]
        self.sp_sessions[(sp, session_id)] = subject
        return session_id

    def sp_subject(self, sp: str, session_id: str) -> str:
        """Resolve an SP session to the federated subject."""
        subject = self.sp_sessions.get((sp, session_id))
        if subject is None:
            raise FederationError("unknown SP session")
        return subject

    def single_logout(self, subject: str) -> None:
        """Single logout: end the IdP session and drop all SP sessions."""
        session = self.idp_sessions.get(subject)
        if session is not None:
            session.logout()
        self.sp_sessions = {
            pair: sub for pair, sub in self.sp_sessions.items() if sub != subject
        }
