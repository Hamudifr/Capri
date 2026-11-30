"""
S211 — Marine and ocean-ecosystem security.

Ocean ecosystems and marine operations are exposed to overfishing,
poaching, pollution, and habitat destruction whose pressures are
monitored through vessel activity, catch accounting, and protected-area
integrity. This module models the security posture of a marine
operation, the verification surfaces of catch, vessel, and habitat
controls, and a composite marine-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MarineError(Exception):
    """Raised for invalid marine-security inputs."""


@dataclass(frozen=True)
class CatchRecord:
    """A catch record with its accounting and integrity posture."""
    record_id: str
    catch_accounted: bool
    quota_compliant: bool
    reporting_verified: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise MarineError("CatchRecord requires a record_id")


@dataclass(frozen=True)
class MarineVessel:
    """A marine vessel with its monitoring and compliance posture."""
    vessel_id: str
    tracking_active: bool
    identification_verified: bool
    activity_monitored: bool
    area_restrictions_respected: bool


    def __post_init__(self) -> None:
        if not self.vessel_id or not self.vessel_id.strip():
            raise MarineError("MarineVessel requires a vessel_id")


@dataclass(frozen=True)
class MarineOperation:
    """A marine workflow combining catch and vessel controls."""
    operation_id: str
    catch: CatchRecord
    vessel: MarineVessel
    protected_area_secured: bool
    pollution_controls_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MarineError("MarineOperation requires an operation_id")


@dataclass(frozen=True)
class CatchVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class VesselVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MarineRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_catch(catch: CatchRecord) -> CatchVerdict:
    reasons: List[str] = []
    if not catch.catch_accounted:
        reasons.append("catch-unaccounted")
    if not catch.quota_compliant:
        reasons.append("quota-noncompliant")
    if not catch.reporting_verified:
        reasons.append("reporting-unverified")
    if not catch.audit_logged:
        reasons.append("catch-not-audited")
    return CatchVerdict(not reasons, reasons)


def check_vessel(vessel: MarineVessel) -> VesselVerdict:
    reasons: List[str] = []
    if not vessel.tracking_active:
        reasons.append("vessel-tracking-inactive")
    if not vessel.identification_verified:
        reasons.append("vessel-identification-unverified")
    if not vessel.activity_monitored:
        reasons.append("vessel-activity-unmonitored")
    if not vessel.area_restrictions_respected:
        reasons.append("area-restrictions-violated")
    return VesselVerdict(not reasons, reasons)


def score_marine_risk(
    operation: MarineOperation, catch_verdict: CatchVerdict,
    vessel_verdict: VesselVerdict, poaching: bool = False,
) -> MarineRisk:
    """Score a marine operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if poaching:
        score += 30.0
        factors.append("illegal-poaching")
    for reason in catch_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in vessel_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.protected_area_secured:
        score += 15.0
        factors.append("protected-area-unsecured")
    if not operation.pollution_controls_active:
        score += 10.0
        factors.append("pollution-controls-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MarineRisk(score, level, factors)


__all__ = [
    "CatchRecord",
    "MarineVessel",
    "MarineOperation",
    "MarineError",
    "CatchVerdict",
    "VesselVerdict",
    "MarineRisk",
    "check_catch",
    "check_vessel",
    "score_marine_risk",
]
