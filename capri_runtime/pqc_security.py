"""S161: post-quantum cryptography (PQC) security.

Encodes the post-quantum key-exchange / signature object model:
NIST PQC algorithm families (Kyber, Dilithium, Falcon, SPHINCS+),
hybrid key-exchange composition, crypto-agility posture, parameter
sanity, and PQC risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "PQCAlgorithm",
    "HybridKeyExchange",
    "HybridSignature",
    "PQCError",
    "AlgorithmVerdict",
    "HybridVerdict",
    "AgilityVerdict",
    "PQCRisk",
    "check_algorithm",
    "check_hybrid_key_exchange",
    "check_hybrid_signature",
    "check_crypto_agility",
    "score_pqc_risk",
]

_KNOWN_ALGORITHMS = {
    "kyber": ("kyber", "lattice", "kem"),
    "dilithium": ("dilithium", "lattice", "signature"),
    "falcon": ("falcon", "lattice", "signature"),
    "sphincs": ("sphincs", "hash", "signature"),
    "classic-ml": ("classic-ml", "code", "kem"),
    "snova": ("snova", "multivariate", "signature"),
    "hqc": ("hqc", "code", "kem"),
}


class PQCError(ValueError):
    """Raised on invalid PQC model input."""


@dataclass(frozen=True)
class PQCAlgorithm:
    name: str
    family: str
    kind: str
    parameter_set: str
    standardized: bool = True

    def __post_init__(self) -> None:
        if not self.name:
            raise PQCError("algorithm name is required")
        if self.kind not in ("kem", "signature"):
            raise PQCError("algorithm kind must be kem or signature")


@dataclass(frozen=True)
class HybridKeyExchange:
    exchange_id: str
    classical: str
    post_quantum: str
    both_parties_agree: bool
    downgrade_resistant: bool


@dataclass(frozen=True)
class HybridSignature:
    signature_id: str
    classical: str
    post_quantum: str
    combined_verified: bool


@dataclass(frozen=True)
class AlgorithmVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class HybridVerdict:
    secure: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AgilityVerdict:
    agile: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class PQCRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_algorithm(algo: PQCAlgorithm) -> AlgorithmVerdict:
    """Check a PQC algorithm's family, kind, and standardization."""
    reasons: List[str] = []
    if algo.name not in _KNOWN_ALGORITHMS:
        reasons.append("unknown-pqc-algorithm")
    _expected_name, family, kind = _KNOWN_ALGORITHMS.get(
        algo.name, ("unknown", "unknown", "unknown"))
    if family != algo.family:
        reasons.append("family-mismatch")
    if kind != algo.kind:
        reasons.append("kind-mismatch")
    if not algo.standardized:
        reasons.append("algorithm-not-standardized")
    if not algo.parameter_set:
        reasons.append("parameter-set-missing")
    return AlgorithmVerdict(safe=not reasons, reasons=tuple(reasons))


def check_hybrid_key_exchange(exchange: HybridKeyExchange) -> HybridVerdict:
    """Check a hybrid (classical + post-quantum) key exchange."""
    reasons: List[str] = []
    if not exchange.both_parties_agree:
        reasons.append("hybrid-not-negotiated")
    if not exchange.downgrade_resistant:
        reasons.append("hybrid-downgrade-vulnerable")
    if not exchange.classical:
        reasons.append("classical-fallback-missing")
    if not exchange.post_quantum:
        reasons.append("pqc-component-missing")
    return HybridVerdict(secure=not reasons, reasons=tuple(reasons))


def check_hybrid_signature(sig: HybridSignature) -> HybridVerdict:
    """Check a hybrid (classical + post-quantum) signature scheme."""
    reasons: List[str] = []
    if not sig.combined_verified:
        reasons.append("hybrid-signature-not-verified")
    if not sig.classical:
        reasons.append("classical-signature-missing")
    if not sig.post_quantum:
        reasons.append("pqc-signature-missing")
    return HybridVerdict(secure=not reasons, reasons=tuple(reasons))


def check_crypto_agility(supports_switch: bool,
                         tested_migration: bool,
                         fallback_disabled: bool) -> AgilityVerdict:
    """Check crypto-agility: algorithm switching, migration testing,
    and legacy fallback control."""
    reasons: List[str] = []
    if not supports_switch:
        reasons.append("no-algorithm-switching")
    if not tested_migration:
        reasons.append("migration-not-tested")
    if not fallback_disabled:
        reasons.append("legacy-fallback-enabled")
    return AgilityVerdict(agile=not reasons, reasons=tuple(reasons))


def score_pqc_risk(algo: AlgorithmVerdict,
                   key_exchange: HybridVerdict,
                   signature: HybridVerdict,
                   agility: AgilityVerdict) -> PQCRisk:
    """Score PQC risk from algorithm, hybrid exchange, hybrid
    signature, and crypto-agility posture."""
    score = 0.0
    factors: List[str] = []
    if not agility.agile:
        score += 30.0
        factors.extend(agility.reasons)
    if not key_exchange.secure:
        score += 25.0
        factors.extend(key_exchange.reasons)
    if not signature.secure:
        score += 20.0
        factors.extend(signature.reasons)
    if not algo.safe:
        score += 15.0
        factors.extend(algo.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return PQCRisk(score, level, tuple(factors))
