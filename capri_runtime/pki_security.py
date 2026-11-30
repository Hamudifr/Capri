"""PKI & certificate management (S87): chains, revocation, expiry,
pinning, trust stores.

A dependency-free reference model of the PKI layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Certificate model: subject, issuer, validity, key usage
- Chain building: assembling a certificate chain to a trust anchor
- Chain validation: issuer matching, validity windows, signature
  checks (HMAC model)
- Revocation: CRL and OCSP-style checks
- Pinning: SPKI/public-key pinning validation
- Trust-store management: trusted roots and trust decisions
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field

__all__ = [
    "PKIError",
    "Certificate",
    "TrustAnchor",
    "TrustStore",
    "ChainVerdict",
    "build_chain",
    "validate_chain",
    "RevocationStatus",
    "RevocationChecker",
    "PinVerdict",
    "check_pinning",
]


class PKIError(Exception):
    """Raised on invalid PKI inputs."""


def _digest(name: str, value: str) -> str:
    return hmac.new(
        name.encode(), value.encode(), hashlib.sha256
    ).hexdigest()


@dataclass
class Certificate:
    """A digital certificate."""

    cert_id: str
    subject: str
    issuer: str
    not_before: float = 0.0
    not_after: float = 0.0
    key_usage: str = "digitalSignature"
    public_key_hash: str = ""
    signature: str = ""       # issuer's HMAC signature over the cert
    revoked: bool = False

    def __post_init__(self) -> None:
        if not self.public_key_hash:
            self.public_key_hash = hashlib.sha256(
                f"{self.subject}:{self.cert_id}".encode()
            ).hexdigest()
        if not self.signature:
            # A self-signed cert signs with its own id as the key.
            self.signature = _digest(self.issuer, self.cert_id)

    def is_valid_at(self, now: float) -> bool:
        return self.not_before <= now <= self.not_after and not self.revoked

    def expired(self, now: float) -> bool:
        return now > self.not_after


@dataclass
class TrustAnchor:
    """A trusted root certificate."""

    name: str
    public_key_hash: str

    def matches(self, cert: Certificate) -> bool:
        return self.public_key_hash == cert.public_key_hash


@dataclass
class TrustStore:
    """A store of trusted anchors."""

    anchors: list[TrustAnchor] = field(default_factory=list)

    def add(self, anchor: TrustAnchor) -> None:
        self.anchors.append(anchor)

    def find(self, public_key_hash: str) -> TrustAnchor | None:
        for anchor in self.anchors:
            if anchor.public_key_hash == public_key_hash:
                return anchor
        return None


@dataclass
class ChainVerdict:
    """Result of chain validation."""

    valid: bool
    reason: str
    chain: list[Certificate] = field(default_factory=list)


def build_chain(leaf: Certificate,
                intermediates: list[Certificate],
                anchors: list[Certificate]) -> list[Certificate]:
    """Assemble a chain from a leaf to a self-signed anchor.

    Greedy issuer matching: each step finds the certificate whose
    subject matches the current issuer. Returns the chain leaf→anchor,
    or [] if no anchor is reached.
    """
    pool = list(intermediates) + list(anchors)
    chain = [leaf]
    current = leaf
    visited = {leaf.cert_id}
    while current.issuer != current.subject:
        next_cert = None
        for candidate in pool:
            if candidate.subject == current.issuer \
                    and candidate.cert_id not in visited:
                next_cert = candidate
                break
        if next_cert is None:
            return []
        chain.append(next_cert)
        visited.add(next_cert.cert_id)
        current = next_cert
    return chain


def validate_chain(chain: list[Certificate], store: TrustStore,
                   now: float = 0.0) -> ChainVerdict:
    """Validate a certificate chain.

    Checks:
    - the chain is non-empty and reaches a self-signed anchor;
    - the anchor is in the trust store;
    - each link's issuer signature verifies against the issuer's key;
    - every certificate is within its validity window and not revoked.
    """
    if not chain:
        return ChainVerdict(False, "empty-chain")
    anchor = chain[-1]
    if anchor.issuer != anchor.subject:
        return ChainVerdict(False, "chain-does-not-reach-anchor")
    if store.find(anchor.public_key_hash) is None:
        return ChainVerdict(False, "anchor-not-trusted")
    # Signature check: each cert is signed by its issuer's key; the
    # chain is leaf -> anchor, so the issuer is the next element.
    for index, cert in enumerate(chain):
        if cert.revoked:
            return ChainVerdict(False, f"revoked:{cert.cert_id}")
        if not cert.is_valid_at(now):
            return ChainVerdict(False, f"expired:{cert.cert_id}")
        if index < len(chain) - 1:
            issuer = chain[index + 1]
            if cert.signature != _digest(issuer.subject, cert.cert_id):
                return ChainVerdict(False, f"bad-signature:{cert.cert_id}")
    return ChainVerdict(True, "chain-valid", chain)


class RevocationStatus:
    GOOD = "good"
    REVOKED = "revoked"
    UNKNOWN = "unknown"


@dataclass
class RevocationChecker:
    """Revocation checking via CRL and OCSP-style lookups."""

    crl_serials: frozenset[str] = frozenset()  # serials on the CRL
    ocsp_revoked: frozenset[str] = frozenset()

    def check(self, cert: Certificate) -> str:
        """Return the revocation status for a certificate."""
        if cert.revoked or cert.cert_id in self.crl_serials \
                or cert.cert_id in self.ocsp_revoked:
            return RevocationStatus.REVOKED
        return RevocationStatus.GOOD


@dataclass
class PinVerdict:
    """Result of a pinning check."""

    matched: bool
    reason: str


def check_pinning(cert: Certificate,
                  expected_pins: frozenset[str]) -> PinVerdict:
    """Check a certificate against expected public-key pins.

    Pins are public-key hashes; a match means the pinning policy is
    satisfied.
    """
    if not expected_pins:
        return PinVerdict(False, "no-pins-configured")
    if cert.public_key_hash in expected_pins:
        return PinVerdict(True, "pin-matched")
    return PinVerdict(False, "pin-mismatch")
