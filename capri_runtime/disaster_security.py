"""
S203 — Natural-hazard and disaster-response security.

Wildfire, flood, drought, and other natural-hazard response operations
depend on alert integrity, resource coordination, and evacuation
systems whose integrity affects life-safety and response effectiveness.
This module models the security posture of a disaster-response
operation, the verification surfaces of alert, response, and
evacuation handling, and a composite disaster-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class DisasterError(Exception):
    """Raised for invalid disaster-security inputs."""


@dataclass(frozen=True)
class HazardAlert:
    """A natural-hazard alert with its integrity and distribution posture."""
    alert_id: str
    detection_verified: bool
    alert_authenticated: bool
    distribution_verified: bool
    public_communication_secured: bool


    def __post_init__(self) -> None:
        if not self.alert_id or not self.alert_id.strip():
            raise DisasterError("HazardAlert requires an alert_id")


@dataclass(frozen=True)
class ResponseResource:
    """A disaster-response resource with its coordination posture."""
    resource_id: str
    dispatch_verified: bool
    resource_integrity_checked: bool
    communications_secured: bool
    redeployment_audited: bool


    def __post_init__(self) -> None:
        if not self.resource_id or not self.resource_id.strip():
            raise DisasterError("ResponseResource requires a resource_id")


@dataclass(frozen=True)
class DisasterOperation:
    """A disaster workflow combining an alert and response resources."""
    operation_id: str
    alert: HazardAlert
    resource: ResponseResource
    evacuation_system_secured: bool
    situational_awareness_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise DisasterError("DisasterOperation requires an operation_id")


@dataclass(frozen=True)
class AlertVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ResourceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DisasterRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_alert(alert: HazardAlert) -> AlertVerdict:
    reasons: List[str] = []
    if not alert.detection_verified:
        reasons.append("hazard-detection-unverified")
    if not alert.alert_authenticated:
        reasons.append("alert-unauthenticated")
    if not alert.distribution_verified:
        reasons.append("alert-distribution-unverified")
    if not alert.public_communication_secured:
        reasons.append("public-communication-unsecured")
    return AlertVerdict(not reasons, reasons)


def check_resource(resource: ResponseResource) -> ResourceVerdict:
    reasons: List[str] = []
    if not resource.dispatch_verified:
        reasons.append("resource-dispatch-unverified")
    if not resource.resource_integrity_checked:
        reasons.append("resource-integrity-unchecked")
    if not resource.communications_secured:
        reasons.append("resource-communications-unsecured")
    if not resource.redeployment_audited:
        reasons.append("resource-redeployment-unaudited")
    return ResourceVerdict(not reasons, reasons)


def score_disaster_risk(
    operation: DisasterOperation, alert_verdict: AlertVerdict,
    resource_verdict: ResourceVerdict, spoofing: bool = False,
) -> DisasterRisk:
    """Score a disaster operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if spoofing:
        score += 30.0
        factors.append("alert-spoofing")
    for reason in alert_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in resource_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.evacuation_system_secured:
        score += 15.0
        factors.append("evacuation-system-unsecured")
    if not operation.situational_awareness_verified:
        score += 10.0
        factors.append("situational-awareness-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return DisasterRisk(score, level, factors)


__all__ = [
    "HazardAlert",
    "ResponseResource",
    "DisasterOperation",
    "DisasterError",
    "AlertVerdict",
    "ResourceVerdict",
    "DisasterRisk",
    "check_alert",
    "check_resource",
    "score_disaster_risk",
]
