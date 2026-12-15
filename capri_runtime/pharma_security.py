"""
S215 — Pharmaceutical and drug-supply security.

Pharmaceutical operations span drug manufacturing, the distribution
supply chain, and the cold-chain for temperature-sensitive biologics
and vaccines. Their integrity affects patient safety and public health,
and is exposed to diversion, counterfeiting, and cold-chain failure.
This module models the security posture of a pharmaceutical operation,
the verification surfaces of manufacturing, distribution, and cold
chain, and a composite pharma-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class PharmaError(Exception):
    """Raised for invalid pharmaceutical-security inputs."""


@dataclass(frozen=True)
class ManufacturingSite:
    """A pharmaceutical manufacturing site with its integrity posture."""
    site_id: str
    access_controlled: bool
    batch_integrity_verified: bool
    quality_systems_active: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.site_id or not self.site_id.strip():
            raise PharmaError("ManufacturingSite requires a site_id")


@dataclass(frozen=True)
class ColdChainShipment:
    """A temperature-sensitive drug shipment with its cold-chain posture."""
    shipment_id: str
    temperature_maintained: bool
    integrity_verified: bool
    tamper_evident: bool
    custody_audited: bool


    def __post_init__(self) -> None:
        if not self.shipment_id or not self.shipment_id.strip():
            raise PharmaError("ColdChainShipment requires a shipment_id")


@dataclass(frozen=True)
class PharmaOperation:
    """A pharmaceutical workflow combining a site and a shipment."""
    operation_id: str
    site: ManufacturingSite
    shipment: ColdChainShipment
    distribution_secured: bool
    provenance_tracked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise PharmaError("PharmaOperation requires an operation_id")


@dataclass(frozen=True)
class SiteVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ShipmentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PharmaRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_site(site: ManufacturingSite) -> SiteVerdict:
    reasons: List[str] = []
    if not site.access_controlled:
        reasons.append("site-access-uncontrolled")
    if not site.batch_integrity_verified:
        reasons.append("batch-integrity-unverified")
    if not site.quality_systems_active:
        reasons.append("quality-systems-inactive")
    if not site.audit_logged:
        reasons.append("site-not-audited")
    return SiteVerdict(not reasons, reasons)


def check_shipment(shipment: ColdChainShipment) -> ShipmentVerdict:
    reasons: List[str] = []
    if not shipment.temperature_maintained:
        reasons.append("cold-chain-temperature-breach")
    if not shipment.integrity_verified:
        reasons.append("shipment-integrity-unverified")
    if not shipment.tamper_evident:
        reasons.append("shipment-tamper-not-evident")
    if not shipment.custody_audited:
        reasons.append("shipment-custody-unaudited")
    return ShipmentVerdict(not reasons, reasons)


def score_pharma_risk(
    operation: PharmaOperation, site_verdict: SiteVerdict,
    shipment_verdict: ShipmentVerdict, diversion: bool = False,
) -> PharmaRisk:
    """Score a pharmaceutical operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if diversion:
        score += 30.0
        factors.append("drug-diversion")
    for reason in site_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in shipment_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.distribution_secured:
        score += 15.0
        factors.append("distribution-unsecured")
    if not operation.provenance_tracked:
        score += 10.0
        factors.append("provenance-untracked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return PharmaRisk(score, level, factors)


__all__ = [
    "ManufacturingSite",
    "ColdChainShipment",
    "PharmaOperation",
    "PharmaError",
    "SiteVerdict",
    "ShipmentVerdict",
    "PharmaRisk",
    "check_site",
    "check_shipment",
    "score_pharma_risk",
]
