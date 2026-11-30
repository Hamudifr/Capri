"""
S185 — Mining and extraction security.

Mining and extraction operations are heavy-industry, safety-critical
environments whose integrity affects worker safety, environmental
compliance, and resource provenance. This module models the security
posture of a mining/extraction operation, the verification surfaces of
extraction, processing, and transport handling, and a composite
mining-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MiningError(Exception):
    """Raised for invalid mining-security inputs."""


@dataclass(frozen=True)
class ExtractionSite:
    """A mine or extraction site with its operational posture."""
    site_id: str
    access_controlled: bool
    permit_verified: bool
    safety_monitoring_active: bool
    environmental_controls_verified: bool


    def __post_init__(self) -> None:
        if not self.site_id or not self.site_id.strip():
            raise MiningError("ExtractionSite requires a site_id")


@dataclass(frozen=True)
class MaterialBatch:
    """A batch of extracted material with its provenance posture."""
    batch_id: str
    origin_verified: bool
    quantity_recorded: bool
    composition_verified: bool
    transport_sealed: bool


    def __post_init__(self) -> None:
        if not self.batch_id or not self.batch_id.strip():
            raise MiningError("MaterialBatch requires a batch_id")


@dataclass(frozen=True)
class MiningOperation:
    """A mining workflow combining a site and a material batch."""
    operation_id: str
    site: ExtractionSite
    batch: MaterialBatch
    worker_training_verified: bool
    compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MiningError("MiningOperation requires an operation_id")


@dataclass(frozen=True)
class SiteVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class BatchVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MiningRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_site(site: ExtractionSite) -> SiteVerdict:
    reasons: List[str] = []
    if not site.access_controlled:
        reasons.append("site-access-uncontrolled")
    if not site.permit_verified:
        reasons.append("site-permit-unverified")
    if not site.safety_monitoring_active:
        reasons.append("safety-monitoring-inactive")
    if not site.environmental_controls_verified:
        reasons.append("environmental-controls-unverified")
    return SiteVerdict(not reasons, reasons)


def check_batch(batch: MaterialBatch) -> BatchVerdict:
    reasons: List[str] = []
    if not batch.origin_verified:
        reasons.append("batch-origin-unverified")
    if not batch.quantity_recorded:
        reasons.append("batch-quantity-unrecorded")
    if not batch.composition_verified:
        reasons.append("batch-composition-unverified")
    if not batch.transport_sealed:
        reasons.append("batch-transport-unsealed")
    return BatchVerdict(not reasons, reasons)


def score_mining_risk(
    operation: MiningOperation, site_verdict: SiteVerdict,
    batch_verdict: BatchVerdict, diversion: bool = False,
) -> MiningRisk:
    """Score a mining operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if diversion:
        score += 30.0
        factors.append("material-diversion")
    for reason in site_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in batch_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.worker_training_verified:
        score += 15.0
        factors.append("worker-training-unverified")
    if not operation.compliance_audited:
        score += 10.0
        factors.append("compliance-unaudited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MiningRisk(score, level, factors)


__all__ = [
    "ExtractionSite",
    "MaterialBatch",
    "MiningOperation",
    "MiningError",
    "SiteVerdict",
    "BatchVerdict",
    "MiningRisk",
    "check_site",
    "check_batch",
    "score_mining_risk",
]
