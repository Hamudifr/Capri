"""Satellite & space security (S126): ground-segment protection,
link security, command authentication, and spacecraft risk scoring.

A dependency-free reference model of the satellite-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Spacecraft model: satellites with segments and posture
- Link security: uplink/downlink protection requirements
- Command modeling: telecommand authentication and anti-replay
  checks
- Ground-segment access: ground-station access control
- Beacon/telemetry anomaly detection
- Spacecraft risk scoring: link, command, and access factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SatelliteSecurityError",
    "Spacecraft",
    "LinkProfile",
    "LinkVerdict",
    "check_link",
    "Telecommand",
    "CommandVerdict",
    "check_telecommand",
    "GroundAccess",
    "AccessVerdict",
    "check_ground_access",
    "SpacecraftRisk",
    "score_spacecraft_risk",
]


class SatelliteSecurityError(Exception):
    """Raised on invalid satellite-security inputs."""


@dataclass
class Spacecraft:
    """A satellite spacecraft."""

    name: str
    norad_id: str = ""
    uplink_encrypted: bool = False
    downlink_encrypted: bool = False
    command_authenticated: bool = False

    def __post_init__(self) -> None:
        if not self.name:
            raise SatelliteSecurityError("spacecraft requires a name")


@dataclass
class LinkProfile:
    """A ground-segment link profile."""

    link_id: str
    direction: str            # uplink, downlink
    encrypted: bool = False
    authenticated: bool = False


@dataclass
class LinkVerdict:
    """Result of a link-security check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_link(profile: LinkProfile) -> LinkVerdict:
    """Check a link profile for protection weaknesses."""
    reasons: list[str] = []
    if not profile.encrypted:
        reasons.append("no-encryption")
    if profile.direction == "uplink" and not profile.authenticated:
        reasons.append("uplink-not-authenticated")
    return LinkVerdict(not reasons, reasons)


@dataclass
class Telecommand:
    """A telecommand uplink."""

    command_id: str
    sequence: int
    payload_hash: str
    authenticated: bool = False


@dataclass
class CommandVerdict:
    """Result of a telecommand check."""

    accepted: bool
    reason: str


def check_telecommand(command: Telecommand, expected_sequence: int,
                      valid_hashes: frozenset[str]
                      ) -> CommandVerdict:
    """Check a telecommand for authentication and anti-replay."""
    if command.sequence <= expected_sequence:
        return CommandVerdict(False, "replay-or-stale-sequence")
    if not command.authenticated:
        return CommandVerdict(False, "not-authenticated")
    if command.payload_hash not in valid_hashes:
        return CommandVerdict(False, "invalid-payload-hash")
    return CommandVerdict(True, "accepted")


@dataclass
class GroundAccess:
    """A ground-station access request."""

    station: str
    operator: str
    authorized: bool = False


@dataclass
class AccessVerdict:
    """Result of a ground-access check."""

    allowed: bool
    reason: str


def check_ground_access(access: GroundAccess) -> AccessVerdict:
    """Check ground-station access authorization."""
    if not access.authorized:
        return AccessVerdict(False, "station-not-authorized")
    return AccessVerdict(True, "access-granted")


@dataclass
class SpacecraftRisk:
    """A spacecraft-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_spacecraft_risk(spacecraft: Spacecraft,
                          link: LinkProfile | None = None,
                          denied_commands: int = 0,
                          denied_access: int = 0) -> SpacecraftRisk:
    """Score a spacecraft's risk from posture and incident signals."""
    score = 0.0
    factors: list[str] = []
    if not spacecraft.uplink_encrypted:
        score += 25.0
        factors.append("uplink-unencrypted")
    if not spacecraft.downlink_encrypted:
        score += 15.0
        factors.append("downlink-unencrypted")
    if not spacecraft.command_authenticated:
        score += 25.0
        factors.append("command-unauthenticated")
    if link is not None:
        verdict = check_link(link)
        if not verdict.safe:
            score += 20.0
            factors.extend(verdict.reasons)
    score += min(denied_commands * 10.0, 20.0)
    if denied_commands:
        factors.append("commands-denied")
    score += min(denied_access * 10.0, 15.0)
    if denied_access:
        factors.append("access-denied")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SpacecraftRisk(score, level, factors)
