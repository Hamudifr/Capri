"""
S205 — Military and defense-operations security.

Military and defense operations manage combat systems, bases, and
command-and-control whose integrity affects national defense, force
protection, and mission success. This module models the security
posture of a military operation, the verification surfaces of base,
system, and command handling, and a composite military-security risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MilitaryError(Exception):
    """Raised for invalid military-security inputs."""


@dataclass(frozen=True)
class MilitaryBase:
    """A military base with its physical and systems posture."""
    base_id: str
    perimeter_secured: bool
    access_controlled: bool
    surveillance_active: bool
    systems_access_controlled: bool


    def __post_init__(self) -> None:
        if not self.base_id or not self.base_id.strip():
            raise MilitaryError("MilitaryBase requires a base_id")


@dataclass(frozen=True)
class CombatSystem:
    """A combat/weapon system with its control and integrity posture."""
    system_id: str
    command_authorization_verified: bool
    systems_secured: bool
    integrity_checked: bool
    access_controlled: bool


    def __post_init__(self) -> None:
        if not self.system_id or not self.system_id.strip():
            raise MilitaryError("CombatSystem requires a system_id")


@dataclass(frozen=True)
class MilitaryOperation:
    """A military workflow combining a base and a combat system."""
    operation_id: str
    base: MilitaryBase
    system: CombatSystem
    command_and_control_secured: bool
    personnel_credentials_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MilitaryError("MilitaryOperation requires an operation_id")


@dataclass(frozen=True)
class BaseVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SystemVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MilitaryRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_base(base: MilitaryBase) -> BaseVerdict:
    reasons: List[str] = []
    if not base.perimeter_secured:
        reasons.append("base-perimeter-unsecured")
    if not base.access_controlled:
        reasons.append("base-access-uncontrolled")
    if not base.surveillance_active:
        reasons.append("base-surveillance-inactive")
    if not base.systems_access_controlled:
        reasons.append("base-systems-uncontrolled")
    return BaseVerdict(not reasons, reasons)


def check_system(system: CombatSystem) -> SystemVerdict:
    reasons: List[str] = []
    if not system.command_authorization_verified:
        reasons.append("system-command-unauthorized")
    if not system.systems_secured:
        reasons.append("system-unsecured")
    if not system.integrity_checked:
        reasons.append("system-integrity-unchecked")
    if not system.access_controlled:
        reasons.append("system-access-uncontrolled")
    return SystemVerdict(not reasons, reasons)


def score_military_risk(
    operation: MilitaryOperation, base_verdict: BaseVerdict,
    system_verdict: SystemVerdict, compromise: bool = False,
) -> MilitaryRisk:
    """Score a military operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if compromise:
        score += 30.0
        factors.append("system-compromise")
    for reason in base_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in system_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.command_and_control_secured:
        score += 15.0
        factors.append("command-control-unsecured")
    if not operation.personnel_credentials_verified:
        score += 10.0
        factors.append("personnel-credentials-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MilitaryRisk(score, level, factors)


__all__ = [
    "MilitaryBase",
    "CombatSystem",
    "MilitaryOperation",
    "MilitaryError",
    "BaseVerdict",
    "SystemVerdict",
    "MilitaryRisk",
    "check_base",
    "check_system",
    "score_military_risk",
]
