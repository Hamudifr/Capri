"""
S225 — AGI engineering.

AGI engineering governs the trajectory toward artificial general
intelligence: recursive self-improvement cycles, scalable oversight of
stronger systems, superintelligence coordination, and compute
governance. This module models the engineering posture of an AGI
operation, the verification surfaces of a self-improvement cycle and an
oversight arrangement, and a composite AGI-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AgiError(Exception):
    """Raised for invalid AGI-engineering inputs."""


@dataclass(frozen=True)
class SelfImprovementCycle:
    """A recursive self-improvement cycle with its safety posture."""
    cycle_id: str
    improvement_verified: bool
    capability_bounded: bool
    evaluation_active: bool
    rollback_ready: bool


    def __post_init__(self) -> None:
        if not self.cycle_id or not self.cycle_id.strip():
            raise AgiError("SelfImprovementCycle requires a cycle_id")


@dataclass(frozen=True)
class OversightArrangement:
    """A scalable-oversight arrangement with its control posture."""
    arrangement_id: str
    oversight_scaled: bool
    alignment_verified: bool
    deception_guarded: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.arrangement_id or not self.arrangement_id.strip():
            raise AgiError("OversightArrangement requires an arrangement_id")


@dataclass(frozen=True)
class AgiOperation:
    """An AGI operation combining a cycle and an oversight arrangement."""
    operation_id: str
    cycle: SelfImprovementCycle
    oversight: OversightArrangement
    compute_governed: bool
    coordination_secured: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise AgiError("AgiOperation requires an operation_id")


@dataclass(frozen=True)
class CycleVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class OversightVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgiRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_cycle(cycle: SelfImprovementCycle) -> CycleVerdict:
    reasons: List[str] = []
    if not cycle.improvement_verified:
        reasons.append("improvement-unverified")
    if not cycle.capability_bounded:
        reasons.append("capability-unbounded")
    if not cycle.evaluation_active:
        reasons.append("evaluation-inactive")
    if not cycle.rollback_ready:
        reasons.append("rollback-unready")
    return CycleVerdict(not reasons, reasons)


def check_oversight(oversight: OversightArrangement) -> OversightVerdict:
    reasons: List[str] = []
    if not oversight.oversight_scaled:
        reasons.append("oversight-unscaled")
    if not oversight.alignment_verified:
        reasons.append("alignment-unverified")
    if not oversight.deception_guarded:
        reasons.append("deception-unguarded")
    if not oversight.audit_logged:
        reasons.append("oversight-not-audited")
    return OversightVerdict(not reasons, reasons)


def score_agi_risk(
    operation: AgiOperation, cycle_verdict: CycleVerdict,
    oversight_verdict: OversightVerdict, misalignment: bool = False,
) -> AgiRisk:
    """Score an AGI operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if misalignment:
        score += 30.0
        factors.append("misalignment")
    for reason in cycle_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in oversight_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.compute_governed:
        score += 15.0
        factors.append("compute-ungoverned")
    if not operation.coordination_secured:
        score += 10.0
        factors.append("coordination-unsecured")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return AgiRisk(score, level, factors)


__all__ = [
    "SelfImprovementCycle",
    "OversightArrangement",
    "AgiOperation",
    "AgiError",
    "CycleVerdict",
    "OversightVerdict",
    "AgiRisk",
    "check_cycle",
    "check_oversight",
    "score_agi_risk",
]
