"""S169: nuclear and radiation security.

Encodes the nuclear-facility object model: reactor-critical-system
posture, material accountancy, radiation-monitoring, access control,
and nuclear risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "ReactorSystem",
    "MaterialRecord",
    "RadiationMonitor",
    "NuclearError",
    "ReactorVerdict",
    "MaterialVerdict",
    "RadiationVerdict",
    "NuclearRisk",
    "check_reactor",
    "check_material",
    "check_radiation_monitor",
    "score_nuclear_risk",
]


class NuclearError(ValueError):
    """Raised on invalid nuclear-model input."""


@dataclass(frozen=True)
class ReactorSystem:
    reactor_id: str
    control_encrypted: bool
    control_authenticated: bool
    fail_safe_enabled: bool
    safety_systems_isolated: bool

    def __post_init__(self) -> None:
        if not self.reactor_id:
            raise NuclearError("reactor_id is required")


@dataclass(frozen=True)
class MaterialRecord:
    material_id: str
    category: str
    accounted: bool
    custody_chain_verified: bool
    inventory_matches: bool

    def __post_init__(self) -> None:
        if self.category not in ("special-nuclear", "regulated",
                                 "low-level"):
            raise NuclearError("invalid material category")


@dataclass(frozen=True)
class RadiationMonitor:
    monitor_id: str
    calibrated: bool
    reporting_encrypted: bool
    alarm_enabled: bool
    reading_stale: bool = False


@dataclass(frozen=True)
class ReactorVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class MaterialVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RadiationVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class NuclearRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_reactor(reactor: ReactorSystem) -> ReactorVerdict:
    """Check reactor control-channel and safety-system posture."""
    reasons: List[str] = []
    if not reactor.control_encrypted:
        reasons.append("reactor-control-unencrypted")
    if not reactor.control_authenticated:
        reasons.append("reactor-control-unauthenticated")
    if not reactor.fail_safe_enabled:
        reasons.append("fail-safe-disabled")
    if not reactor.safety_systems_isolated:
        reasons.append("safety-systems-not-isolated")
    return ReactorVerdict(safe=not reasons, reasons=tuple(reasons))


def check_material(material: MaterialRecord) -> MaterialVerdict:
    """Check nuclear-material accountancy and custody posture."""
    reasons: List[str] = []
    if not material.accounted:
        reasons.append("material-unaccounted")
    if not material.custody_chain_verified:
        reasons.append("custody-chain-unverified")
    if not material.inventory_matches:
        reasons.append("inventory-mismatch")
    return MaterialVerdict(safe=not reasons, reasons=tuple(reasons))


def check_radiation_monitor(monitor: RadiationMonitor) -> RadiationVerdict:
    """Check radiation-monitor calibration, reporting, and alarms."""
    reasons: List[str] = []
    if not monitor.calibrated:
        reasons.append("monitor-uncalibrated")
    if not monitor.reporting_encrypted:
        reasons.append("monitor-reporting-unencrypted")
    if not monitor.alarm_enabled:
        reasons.append("monitor-alarm-disabled")
    if monitor.reading_stale:
        reasons.append("monitor-reading-stale")
    return RadiationVerdict(safe=not reasons, reasons=tuple(reasons))


def score_nuclear_risk(reactor: ReactorVerdict,
                       material: MaterialVerdict,
                       radiation: RadiationVerdict) -> NuclearRisk:
    """Score nuclear risk from reactor, material, and radiation
    posture."""
    score = 0.0
    factors: List[str] = []
    if not reactor.safe:
        score += 40.0
        factors.extend(reactor.reasons)
    if not material.safe:
        score += 30.0
        factors.extend(material.reasons)
    if not radiation.safe:
        score += 30.0
        factors.extend(radiation.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return NuclearRisk(score, level, tuple(factors))
