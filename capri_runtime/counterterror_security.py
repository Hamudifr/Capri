"""
S213 — Counterterrorism and violent-extremism security.

Counterterrorism addresses the full threat lifecycle of terrorism and
violent extremism: radicalization pathways, plot detection, target
hardening, and post-incident disruption. This module models the security
posture of a counterterrorism operation, the verification surfaces of
threat monitoring, plot interdiction, and target protection, and a
composite counterterrorism risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class CounterterrorError(Exception):
    """Raised for invalid counterterrorism-security inputs."""


@dataclass(frozen=True)
class ThreatProfile:
    """A monitored extremist-threat profile with its assessment posture."""
    profile_id: str
    monitoring_active: bool
    radicalization_assessed: bool
    threat_identified: bool
    reporting_channels_secured: bool


    def __post_init__(self) -> None:
        if not self.profile_id or not self.profile_id.strip():
            raise CounterterrorError("ThreatProfile requires a profile_id")


@dataclass(frozen=True)
class PlotInterdiction:
    """A plot-interdiction action with its execution and integrity posture."""
    action_id: str
    plot_detected: bool
    interdiction_authorized: bool
    operational_integrity_verified: bool
    evidence_preserved: bool


    def __post_init__(self) -> None:
        if not self.action_id or not self.action_id.strip():
            raise CounterterrorError("PlotInterdiction requires an action_id")


@dataclass(frozen=True)
class CounterterrorOperation:
    """A counterterrorism workflow combining a threat profile and action."""
    operation_id: str
    threat: ThreatProfile
    interdiction: PlotInterdiction
    target_hardening_active: bool
    intelligence_fusion_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise CounterterrorError("CounterterrorOperation requires an operation_id")


@dataclass(frozen=True)
class ThreatVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class InterdictionVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CounterterrorRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_threat(threat: ThreatProfile) -> ThreatVerdict:
    reasons: List[str] = []
    if not threat.monitoring_active:
        reasons.append("threat-monitoring-inactive")
    if not threat.radicalization_assessed:
        reasons.append("radicalization-unassessed")
    if not threat.threat_identified:
        reasons.append("threat-unidentified")
    if not threat.reporting_channels_secured:
        reasons.append("reporting-channels-unsecured")
    return ThreatVerdict(not reasons, reasons)


def check_interdiction(interdiction: PlotInterdiction) -> InterdictionVerdict:
    reasons: List[str] = []
    if not interdiction.plot_detected:
        reasons.append("plot-undetected")
    if not interdiction.interdiction_authorized:
        reasons.append("interdiction-unauthorized")
    if not interdiction.operational_integrity_verified:
        reasons.append("operational-integrity-unverified")
    if not interdiction.evidence_preserved:
        reasons.append("evidence-not-preserved")
    return InterdictionVerdict(not reasons, reasons)


def score_counterterror_risk(
    operation: CounterterrorOperation, threat_verdict: ThreatVerdict,
    interdiction_verdict: InterdictionVerdict, attack: bool = False,
) -> CounterterrorRisk:
    """Score a counterterrorism operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if attack:
        score += 30.0
        factors.append("attack-occurred")
    for reason in threat_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in interdiction_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.target_hardening_active:
        score += 15.0
        factors.append("target-hardening-inactive")
    if not operation.intelligence_fusion_active:
        score += 10.0
        factors.append("intelligence-fusion-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return CounterterrorRisk(score, level, factors)


__all__ = [
    "ThreatProfile",
    "PlotInterdiction",
    "CounterterrorOperation",
    "CounterterrorError",
    "ThreatVerdict",
    "InterdictionVerdict",
    "CounterterrorRisk",
    "check_threat",
    "check_interdiction",
    "score_counterterror_risk",
]
