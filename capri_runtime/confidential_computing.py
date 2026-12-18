"""Confidential computing & TEE security (S138): enclave modeling,
attestation, key-seal protection, and confidential-computing risk
scoring.

A dependency-free reference model of the confidential-computing
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Enclaves: TEE/enclaves with measurement and capabilities
- Attestation: attestation quotes and verification
- Sealed keys: keys sealed to enclave measurements
- Remote attestation flow: prove-and-connect modeling
- Side-channel signals: co-tenancy and configuration risks
- Confidential-computing risk scoring: measurement, attestation,
  and side-channel factors
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

__all__ = [
    "ConfidentialComputingError",
    "Enclave",
    "EnclaveRegistry",
    "AttestationQuote",
    "AttestationVerdict",
    "verify_attestation",
    "SealedKey",
    "SealVerdict",
    "seal_key",
    "unseal_key",
    "AttestationFlow",
    "FlowVerdict",
    "run_attestation_flow",
    "ConfidentialRisk",
    "score_confidential_risk"
]


class ConfidentialComputingError(Exception):
    """Raised on invalid confidential-computing inputs."""


@dataclass
class Enclave:
    """A TEE enclave."""

    name: str
    measurement: str = ""       # enclave measurement hash
    secure_debug: bool = False
    memory_encrypted: bool = True

    def __post_init__(self) -> None:
        if not self.name:
            raise ConfidentialComputingError("enclave requires a name")


@dataclass
class EnclaveRegistry:
    """A registry of enclaves with trusted measurements."""

    enclaves: dict[str, Enclave] = field(default_factory=dict)
    trusted_measurements: frozenset[str] = frozenset()

    def add(self, enclave: Enclave) -> None:
        self.enclaves[enclave.name] = enclave

    def register_measurement(self, measurement: str) -> None:
        self.trusted_measurements = self.trusted_measurements | {measurement}


@dataclass
class AttestationQuote:
    """An attestation quote over an enclave measurement."""

    enclave_name: str
    measurement: str
    nonce: str


@dataclass
class AttestationVerdict:
    """Result of attestation verification."""

    verified: bool
    reason: str


def verify_attestation(quote: AttestationQuote,
                       registry: EnclaveRegistry) -> AttestationVerdict:
    """Verify an attestation quote against trusted measurements."""
    enclave = registry.enclaves.get(quote.enclave_name)
    if enclave is None:
        return AttestationVerdict(False, "unknown-enclave")
    if quote.measurement != enclave.measurement:
        return AttestationVerdict(False, "measurement-mismatch")
    if quote.measurement not in registry.trusted_measurements:
        return AttestationVerdict(False, "untrusted-measurement")
    return AttestationVerdict(True, "attestation-verified")


@dataclass
class SealedKey:
    """A key sealed to an enclave measurement."""

    key_id: str
    sealed_value: str
    measurement: str


@dataclass
class SealVerdict:
    """Result of a seal/unseal operation."""

    ok: bool
    reason: str


def seal_key(key_id: str, key_value: str, measurement: str) -> SealedKey:
    """Seal a key to an enclave measurement."""
    sealed = hashlib.sha256(
        f"{key_id}:{key_value}:{measurement}".encode()).hexdigest()
    return SealedKey(key_id, sealed, measurement)


def unseal_key(sealed: SealedKey, key_value: str,
               measurement: str) -> SealVerdict:
    """Unseal a key, verifying the measurement matches."""
    if sealed.measurement != measurement:
        return SealVerdict(False, "measurement-mismatch")
    expected = hashlib.sha256(
        f"{sealed.key_id}:{key_value}:{measurement}".encode()).hexdigest()
    if expected != sealed.sealed_value:
        return SealVerdict(False, "seal-invalid")
    return SealVerdict(True, "unsealed")


@dataclass
class AttestationFlow:
    """A remote-attestation connect flow."""

    enclave_name: str
    quote: AttestationQuote
    secret: str = ""


@dataclass
class FlowVerdict:
    """Result of an attestation flow."""

    connected: bool
    reason: str


def run_attestation_flow(flow: AttestationFlow,
                         registry: EnclaveRegistry
                         ) -> FlowVerdict:
    """Run a prove-and-connect attestation flow."""
    verdict = verify_attestation(flow.quote, registry)
    if not verdict.verified:
        return FlowVerdict(False, verdict.reason)
    if not flow.secret:
        return FlowVerdict(False, "no-shared-secret")
    return FlowVerdict(True, "attested-and-connected")


@dataclass
class ConfidentialRisk:
    """A confidential-computing risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_confidential_risk(enclave: Enclave,
                            verdict: AttestationVerdict,
                            side_channel_signals: int = 0) -> ConfidentialRisk:
    """Score confidential-computing risk from posture and signals."""
    score = 0.0
    factors: list[str] = []
    if enclave.secure_debug:
        score += 30.0
        factors.append("secure-debug-enabled")
    if not enclave.memory_encrypted:
        score += 30.0
        factors.append("memory-unencrypted")
    if not verdict.verified:
        score += 25.0
        factors.append(f"attestation:{verdict.reason}")
    score += min(side_channel_signals * 10.0, 15.0)
    if side_channel_signals:
        factors.append("side-channel-signals")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return ConfidentialRisk(score, level, factors)
