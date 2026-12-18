"""Rail & train-control security (S150): signaling-system modeling,
train-position integrity, interlocking and CBTC checks, wayside
device posture, and rail risk scoring.

A dependency-free reference model of the rail-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Rail systems: rail lines with signaling technology
- Trains: trains with position, speed, and movement authority
- Movement authorities: granted authority scopes and validity
- Interlockings: route-setting and signal-state integrity
- CBTC checks: moving-block position reports and authority checks
- Rail risk scoring: authority, position, and interlocking factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "RailSecurityError",
    "RailLine",
    "RailTrain",
    "MovementAuthority",
    "AuthorityVerdict",
    "check_authority",
    "Interlocking",
    "InterlockingVerdict",
    "check_interlocking",
    "CBTCReport",
    "CBTCVerdict",
    "validate_cbtc_report",
    "RailRisk",
    "score_rail_risk"
]


class RailSecurityError(Exception):
    """Raised on invalid rail-security inputs."""


@dataclass
class RailLine:
    """A rail line."""

    line_id: str
    signaling: str = "fixed-block"   # fixed-block, moving-block (CBTC)
    speed_limit_kmh: float = 160.0

    def __post_init__(self) -> None:
        if self.signaling not in ("fixed-block", "moving-block"):
            raise RailSecurityError(f"unknown signaling: {self.signaling}")


@dataclass
class RailTrain:
    """A train on a rail line."""

    train_id: str
    line_id: str
    position_km: float = 0.0
    speed_kmh: float = 0.0
    authority_km: float = 0.0


@dataclass
class MovementAuthority:
    """A movement authority granted to a train."""

    train_id: str
    start_km: float = 0.0
    end_km: float = 0.0
    valid: bool = True

    def __post_init__(self) -> None:
        if self.end_km < self.start_km:
            raise RailSecurityError("authority end before start")


@dataclass
class AuthorityVerdict:
    """Result of an authority check."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def check_authority(train: RailTrain,
                    authority: MovementAuthority) -> AuthorityVerdict:
    """Check a train's movement authority."""
    reasons: list[str] = []
    if train.train_id != authority.train_id:
        reasons.append("train-mismatch")
    if not authority.valid:
        reasons.append("authority-invalid")
    if not (authority.start_km <= train.position_km <= authority.end_km):
        reasons.append("authority-bounds-violation")
    return AuthorityVerdict(not reasons, reasons)


@dataclass
class Interlocking:
    """An interlocking (route-setting) system."""

    name: str
    routes_locked: bool = False
    signal_states_consistent: bool = True
    fail_safe: bool = True


@dataclass
class InterlockingVerdict:
    """Result of an interlocking check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_interlocking(interlocking: Interlocking) -> InterlockingVerdict:
    """Check an interlocking's safety posture."""
    reasons: list[str] = []
    if not interlocking.routes_locked:
        reasons.append("routes-not-locked")
    if not interlocking.signal_states_consistent:
        reasons.append("signal-state-inconsistent")
    if not interlocking.fail_safe:
        reasons.append("fail-safe-disabled")
    return InterlockingVerdict(not reasons, reasons)


@dataclass
class CBTCReport:
    """A CBTC position report."""

    train_id: str
    reported_km: float = 0.0
    timestamp: float = 0.0


@dataclass
class CBTCVerdict:
    """Result of a CBTC report validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_cbtc_report(report: CBTCReport,
                         train: RailTrain,
                         max_jump_km: float = 1.0) -> CBTCVerdict:
    """Validate a CBTC position report against the train."""
    reasons: list[str] = []
    if report.train_id != train.train_id:
        reasons.append("train-mismatch")
    if report.timestamp <= 0:
        reasons.append("missing-timestamp")
    if abs(report.reported_km - train.position_km) > max_jump_km:
        reasons.append("position-jump")
    return CBTCVerdict(not reasons, reasons)


@dataclass
class RailRisk:
    """A rail-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_rail_risk(train: RailTrain,
                    line: RailLine,
                    authority: AuthorityVerdict,
                    interlocking: InterlockingVerdict,
                    cbtc: CBTCVerdict) -> RailRisk:
    """Score rail risk from authority, interlocking, and position."""
    score = 0.0
    factors: list[str] = []
    if not authority.valid:
        score += 35.0
        factors.extend(authority.reasons)
    if not interlocking.safe:
        score += 30.0
        factors.extend(interlocking.reasons)
    if not cbtc.valid:
        score += 25.0
        factors.extend(cbtc.reasons)
    if train.speed_kmh > line.speed_limit_kmh:
        score += 10.0
        factors.append("speed-limit-exceeded")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return RailRisk(score, level, factors)
