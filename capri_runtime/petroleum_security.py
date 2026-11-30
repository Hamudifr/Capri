"""
S201 — Petroleum, oil/gas, and refining security.

Oil and gas extraction, refining, and pipeline operations are
safety-critical, high-consequence infrastructure whose integrity
affects energy supply, worker safety, and environmental compliance.
This module models the security posture of a petroleum/refining
operation, the verification surfaces of extraction, refining, and
transport handling, and a composite petroleum-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class PetroleumError(Exception):
    """Raised for invalid petroleum-security inputs."""


@dataclass(frozen=True)
class ExtractionFacility:
    """An oil/gas extraction site with its operational posture."""
    facility_id: str
    access_controlled: bool
    safety_systems_verified: bool
    environmental_controls_verified: bool
    systems_access_controlled: bool


    def __post_init__(self) -> None:
        if not self.facility_id or not self.facility_id.strip():
            raise PetroleumError("ExtractionFacility requires a facility_id")


@dataclass(frozen=True)
class RefineryOperation:
    """A refining operation with its process and control posture."""
    refinery_id: str
    process_control_secured: bool
    safety_interlocks_verified: bool
    product_integrity_checked: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.refinery_id or not self.refinery_id.strip():
            raise PetroleumError("RefineryOperation requires a refinery_id")


@dataclass(frozen=True)
class PetroleumOperation:
    """A petroleum workflow combining extraction and refining."""
    operation_id: str
    extraction: ExtractionFacility
    refinery: RefineryOperation
    pipeline_integrity_checked: bool
    compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise PetroleumError("PetroleumOperation requires an operation_id")


@dataclass(frozen=True)
class FacilityVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RefineryVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PetroleumRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_facility(facility: ExtractionFacility) -> FacilityVerdict:
    reasons: List[str] = []
    if not facility.access_controlled:
        reasons.append("facility-access-uncontrolled")
    if not facility.safety_systems_verified:
        reasons.append("safety-systems-unverified")
    if not facility.environmental_controls_verified:
        reasons.append("environmental-controls-unverified")
    if not facility.systems_access_controlled:
        reasons.append("systems-access-uncontrolled")
    return FacilityVerdict(not reasons, reasons)


def check_refinery(refinery: RefineryOperation) -> RefineryVerdict:
    reasons: List[str] = []
    if not refinery.process_control_secured:
        reasons.append("process-control-unsecured")
    if not refinery.safety_interlocks_verified:
        reasons.append("safety-interlocks-unverified")
    if not refinery.product_integrity_checked:
        reasons.append("product-integrity-unchecked")
    if not refinery.audit_logged:
        reasons.append("refinery-not-audited")
    return RefineryVerdict(not reasons, reasons)


def score_petroleum_risk(
    operation: PetroleumOperation, facility_verdict: FacilityVerdict,
    refinery_verdict: RefineryVerdict, incident: bool = False,
) -> PetroleumRisk:
    """Score a petroleum operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if incident:
        score += 30.0
        factors.append("operational-incident")
    for reason in facility_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in refinery_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.pipeline_integrity_checked:
        score += 15.0
        factors.append("pipeline-integrity-unchecked")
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
    return PetroleumRisk(score, level, factors)


__all__ = [
    "ExtractionFacility",
    "RefineryOperation",
    "PetroleumOperation",
    "PetroleumError",
    "FacilityVerdict",
    "RefineryVerdict",
    "PetroleumRisk",
    "check_facility",
    "check_refinery",
    "score_petroleum_risk",
]
