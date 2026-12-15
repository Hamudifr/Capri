"""
S176 — Emergency services and public-safety-answering-point security.

Public-safety call taking, dispatch, and response systems carry extreme
integrity requirements: a spoofed emergency call or a corrupted dispatch
record can redirect a life-saving response. This module models the
security posture of emergency operations, the verification and audit
surfaces of each phase of an emergency response, and a composite
emergency-services risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class EmergencyError(Exception):
    """Raised for invalid emergency-services inputs."""


@dataclass(frozen=True)
class EmergencyCall:
    """A single 911/emergency call incoming to a public-safety system."""
    call_id: str
    caller_authenticated: bool
    call_recorded: bool
    location_verified: bool
    automatically_prioritized: bool


    def __post_init__(self) -> None:
        if not self.call_id or not self.call_id.strip():
            raise EmergencyError("EmergencyCall requires a call_id")


@dataclass(frozen=True)
class DispatchRecord:
    """A dispatch decision for a dispatched emergency response unit."""
    dispatch_id: str
    call_linked: bool
    responder_credentialed: bool
    audit_logged: bool
    acknowledged: bool


    def __post_init__(self) -> None:
        if not self.dispatch_id or not self.dispatch_id.strip():
            raise EmergencyError("DispatchRecord requires a dispatch_id")


@dataclass(frozen=True)
class EmergencyOperation:
    """A full emergency operation from call through response."""
    operation_id: str
    call: EmergencyCall
    dispatch: DispatchRecord
    response_tracked: bool
    responder_identity_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise EmergencyError("EmergencyOperation requires an operation_id")


@dataclass(frozen=True)
class CallVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DispatchVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EmergencyRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_call(call: EmergencyCall) -> CallVerdict:
    reasons: List[str] = []
    if not call.caller_authenticated:
        reasons.append("caller-unauthenticated")
    if not call.call_recorded:
        reasons.append("call-not-recorded")
    if not call.location_verified:
        reasons.append("location-unverified")
    if not call.automatically_prioritized:
        reasons.append("prioritization-manual")
    return CallVerdict(not reasons, reasons)


def check_dispatch(dispatch: DispatchRecord) -> DispatchVerdict:
    reasons: List[str] = []
    if not dispatch.call_linked:
        reasons.append("dispatch-unlinked-call")
    if not dispatch.responder_credentialed:
        reasons.append("responder-uncredentialed")
    if not dispatch.audit_logged:
        reasons.append("dispatch-not-audited")
    if not dispatch.acknowledged:
        reasons.append("dispatch-unacknowledged")
    return DispatchVerdict(not reasons, reasons)


def score_emergency_risk(
    operation: EmergencyOperation, call_verdict: CallVerdict,
    dispatch_verdict: DispatchVerdict, dispatch_compromised: bool = False,
) -> EmergencyRisk:
    """Score an emergency operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if dispatch_compromised:
        score += 30.0
        factors.append("dispatch-compromised")
    for reason in call_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in dispatch_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.response_tracked:
        score += 15.0
        factors.append("response-untracked")
    if not operation.responder_identity_verified:
        score += 10.0
        factors.append("responder-identity-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return EmergencyRisk(score, level, factors)


__all__ = [
    "EmergencyCall",
    "DispatchRecord",
    "EmergencyOperation",
    "EmergencyError",
    "CallVerdict",
    "DispatchVerdict",
    "EmergencyRisk",
    "check_call",
    "check_dispatch",
    "score_emergency_risk",
]
