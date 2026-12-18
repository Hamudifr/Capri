"""
S212 — Humanitarian, peacekeeping, and relief-operation security.

Humanitarian and peacekeeping operations deliver aid and protection in
contested and fragile environments where convoy security, aid
diversion, and personnel safety dominate the risk picture. This module
models the security posture of a humanitarian operation, the
verification surfaces of convoys, aid distribution, and field
presence, and a composite humanitarian-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class HumanitarianError(Exception):
    """Raised for invalid humanitarian-security inputs."""


@dataclass(frozen=True)
class ConvoyMission:
    """A aid-convoy mission with its security and integrity posture."""
    mission_id: str
    route_security_verified: bool
    convoy_escort_provided: bool
    cargo_integrity_verified: bool
    communication_secured: bool


    def __post_init__(self) -> None:
        if not self.mission_id or not self.mission_id.strip():
            raise HumanitarianError("ConvoyMission requires a mission_id")


@dataclass(frozen=True)
class AidDistribution:
    """An aid-distribution point with its controls and audit posture."""
    distribution_id: str
    access_controlled: bool
    beneficiary_identity_verified: bool
    diversion_prevented: bool
    distribution_audited: bool


    def __post_init__(self) -> None:
        if not self.distribution_id or not self.distribution_id.strip():
            raise HumanitarianError("AidDistribution requires a distribution_id")


@dataclass(frozen=True)
class HumanitarianOperation:
    """A humanitarian workflow combining a convoy and a distribution."""
    operation_id: str
    convoy: ConvoyMission
    distribution: AidDistribution
    personnel_protection_active: bool
    neutrality_maintained: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise HumanitarianError("HumanitarianOperation requires an operation_id")


@dataclass(frozen=True)
class ConvoyVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DistributionVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class HumanitarianRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_convoy(convoy: ConvoyMission) -> ConvoyVerdict:
    reasons: List[str] = []
    if not convoy.route_security_verified:
        reasons.append("route-security-unverified")
    if not convoy.convoy_escort_provided:
        reasons.append("convoy-escort-absent")
    if not convoy.cargo_integrity_verified:
        reasons.append("cargo-integrity-unverified")
    if not convoy.communication_secured:
        reasons.append("communication-unsecured")
    return ConvoyVerdict(not reasons, reasons)


def check_distribution(distribution: AidDistribution) -> DistributionVerdict:
    reasons: List[str] = []
    if not distribution.access_controlled:
        reasons.append("distribution-access-uncontrolled")
    if not distribution.beneficiary_identity_verified:
        reasons.append("beneficiary-identity-unverified")
    if not distribution.diversion_prevented:
        reasons.append("aid-diversion-possible")
    if not distribution.distribution_audited:
        reasons.append("distribution-not-audited")
    return DistributionVerdict(not reasons, reasons)


def score_humanitarian_risk(
    operation: HumanitarianOperation, convoy_verdict: ConvoyVerdict,
    distribution_verdict: DistributionVerdict, attack: bool = False,
) -> HumanitarianRisk:
    """Score a humanitarian operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if attack:
        score += 30.0
        factors.append("operation-attack")
    for reason in convoy_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in distribution_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.personnel_protection_active:
        score += 15.0
        factors.append("personnel-protection-inactive")
    if not operation.neutrality_maintained:
        score += 10.0
        factors.append("neutrality-not-maintained")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return HumanitarianRisk(score, level, factors)


__all__ = [
    "ConvoyMission",
    "AidDistribution",
    "HumanitarianOperation",
    "HumanitarianError",
    "ConvoyVerdict",
    "DistributionVerdict",
    "HumanitarianRisk",
    "check_convoy",
    "check_distribution",
    "score_humanitarian_risk",
]
