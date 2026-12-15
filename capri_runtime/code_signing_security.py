"""Code signing & artifact verification (S143): signer modeling,
signature and certificate-chain validation, timestamping,
revocation checks, and artifact risk scoring.

A dependency-free reference model of the code-signing layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Artifacts: signed artifacts with digests and signature types
- Signers: code-signing identities with certificate chains
- Signature checks: detached vs inline signature verification
- Certificate chains: chain depth, expiry, and trust roots
- Timestamping: RFC 3161-style signing-time evidence
- Revocation: certificate revocation posture checks
- Artifact risk scoring: signature, chain, timestamp, and revocation
  factors
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "CodeSigningError",
    "SignedArtifact",
    "Signer",
    "SignatureVerdict",
    "verify_signature",
    "CertificateNode",
    "CertificateChain",
    "ChainVerdict",
    "validate_chain",
    "TimestampRecord",
    "TimestampVerdict",
    "check_timestamp",
    "RevocationVerdict",
    "check_revocation",
    "ArtifactRisk",
    "score_artifact_risk"
]


class CodeSigningError(Exception):
    """Raised on invalid code-signing inputs."""


@dataclass
class SignedArtifact:
    """A signed build artifact."""

    artifact_id: str
    digest: str = ""
    signature: str = ""
    signed_by: str = ""


@dataclass
class Signer:
    """A code-signing identity."""

    name: str
    certificate_chain: list[str] = field(default_factory=list)
    valid_from: str = ""
    valid_until: str = ""


@dataclass
class SignatureVerdict:
    """Result of signature verification."""

    verified: bool
    reason: str


def verify_signature(artifact: SignedArtifact, signer: Signer
                     ) -> SignatureVerdict:
    """Verify an artifact signature against a signer."""
    if not artifact.signature:
        return SignatureVerdict(False, "no-signature")
    if artifact.signed_by != signer.name:
        return SignatureVerdict(False, "signer-mismatch")
    expected = hashlib.sha256(
        f"{artifact.digest}:{signer.name}".encode()).hexdigest()
    if artifact.signature == expected:
        return SignatureVerdict(True, "signature-verified")
    return SignatureVerdict(False, "signature-invalid")


@dataclass
class CertificateNode:
    """A certificate in a chain."""

    common_name: str
    is_root: bool = False
    expired: bool = False


@dataclass
class CertificateChain:
    """A certificate chain."""

    nodes: list[CertificateNode] = field(default_factory=list)
    trusted_roots: frozenset[str] = frozenset()

    def add(self, node: CertificateNode) -> None:
        self.nodes.append(node)

    def register_root(self, root: str) -> None:
        self.trusted_roots = self.trusted_roots | {root}


@dataclass
class ChainVerdict:
    """Result of chain validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_chain(chain: CertificateChain) -> ChainVerdict:
    """Validate a certificate chain."""
    reasons: list[str] = []
    if not chain.nodes:
        return ChainVerdict(False, ["empty-chain"])
    if any(node.expired for node in chain.nodes):
        reasons.append("expired-certificate")
    roots = [node.common_name for node in chain.nodes if node.is_root]
    if not roots:
        reasons.append("no-root-certificate")
    elif roots[0] not in chain.trusted_roots:
        reasons.append("untrusted-root")
    return ChainVerdict(not reasons, reasons)


@dataclass
class TimestampRecord:
    """A signing timestamp record."""

    artifact_id: str
    signing_time: str = ""
    issuer: str = ""


@dataclass
class TimestampVerdict:
    """Result of a timestamp check."""

    present: bool
    trusted: bool
    reason: str


def check_timestamp(record: TimestampRecord,
                    trusted_issuers: frozenset[str]) -> TimestampVerdict:
    """Check a signing-time timestamp."""
    if not record.signing_time:
        return TimestampVerdict(False, False, "no-timestamp")
    if record.issuer not in trusted_issuers:
        return TimestampVerdict(True, False, "untrusted-timestamp-issuer")
    return TimestampVerdict(True, True, "timestamp-verified")


@dataclass
class RevocationVerdict:
    """Result of a revocation check."""

    clean: bool
    reason: str


def check_revocation(signer: Signer, revoked: bool) -> RevocationVerdict:
    """Check signer revocation status."""
    if revoked:
        return RevocationVerdict(False, "signer-revoked")
    return RevocationVerdict(True, "signer-not-revoked")


@dataclass
class ArtifactRisk:
    """An artifact-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_artifact_risk(signature: SignatureVerdict,
                        chain: ChainVerdict,
                        timestamp: TimestampVerdict,
                        revocation: RevocationVerdict) -> ArtifactRisk:
    """Score artifact risk from signature, chain, timestamp, and
    revocation checks."""
    score = 0.0
    factors: list[str] = []
    if not signature.verified:
        score += 40.0
        factors.append(f"signature:{signature.reason}")
    if not chain.valid:
        score += 30.0
        factors.extend(chain.reasons)
    if timestamp.present and not timestamp.trusted:
        score += 15.0
        factors.append(f"timestamp:{timestamp.reason}")
    if not revocation.clean:
        score += 15.0
        factors.append(f"revocation:{revocation.reason}")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return ArtifactRisk(score, level, factors)
