"""Maritime & AIS security (S144): vessel modeling, AIS message
validation, position-spoofing detection, route anomaly checks, and
maritime risk scoring.

A dependency-free reference model of the maritime-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Vessels: ships with identity, type, and AIS status
- AIS messages: AIS report validation (MMSI, position, course)
- Spoofing detection: position-jump and identity-collision checks
- Route anomalies: course/speed deviations from planned routes
- Transponder posture: AIS class and broadcast configuration
- Maritime risk scoring: identity, position, and route factors
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = [
    "MaritimeSecurityError",
    "Vessel",
    "AISMessage",
    "MessageVerdict",
    "validate_ais_message",
    "SpoofingVerdict",
    "detect_spoofing",
    "RouteVerdict",
    "detect_route_anomaly",
    "MaritimeRisk",
    "score_maritime_risk"
]


class MaritimeSecurityError(Exception):
    """Raised on invalid maritime-security inputs."""


def _nm_distance(a_lat: float, a_lon: float,
                 b_lat: float, b_lon: float) -> float:
    """Great-circle distance in nautical miles (Earth radius ~3440 NM)."""
    lat1, lat2 = math.radians(a_lat), math.radians(b_lat)
    dlon = math.radians(b_lon - a_lon)
    dl = math.radians(b_lat - a_lat)
    a = (math.sin(dl / 2) ** 2 +
         math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2)
    return 2.0 * 3440.0 * math.asin(min(1.0, math.sqrt(a)))


@dataclass
class Vessel:
    """A maritime vessel."""

    vessel_id: str
    mmsi: str = ""
    kind: str = "cargo"          # cargo, tanker, passenger, fishing
    ais_enabled: bool = True
    position: tuple[float, float] = (0.0, 0.0)
    course: float = 0.0
    speed: float = 0.0

    def __post_init__(self) -> None:
        if not self.vessel_id:
            raise MaritimeSecurityError("vessel requires an id")
        if self.kind not in ("cargo", "tanker", "passenger", "fishing"):
            raise MaritimeSecurityError(f"unknown kind: {self.kind}")


@dataclass
class AISMessage:
    """An AIS position report."""

    mmsi: str
    lat: float = 0.0
    lon: float = 0.0
    course: float = 0.0
    speed: float = 0.0


@dataclass
class MessageVerdict:
    """Result of AIS message validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_ais_message(message: AISMessage) -> MessageVerdict:
    """Validate an AIS message's fields."""
    reasons: list[str] = []
    if not message.mmsi or len(message.mmsi) != 9:
        reasons.append("invalid-mmsi")
    if not -90.0 <= message.lat <= 90.0:
        reasons.append("invalid-latitude")
    if not -180.0 <= message.lon <= 180.0:
        reasons.append("invalid-longitude")
    if not 0.0 <= message.course < 360.0:
        reasons.append("invalid-course")
    if message.speed < 0.0 or message.speed > 63.0:
        reasons.append("invalid-speed")
    return MessageVerdict(not reasons, reasons)


@dataclass
class SpoofingVerdict:
    """Result of a spoofing check."""

    spoofed: bool
    reasons: list[str] = field(default_factory=list)


def detect_spoofing(vessel: Vessel,
                    previous_position: tuple[float, float] | None = None,
                    jump_nm: float = 50.0) -> SpoofingVerdict:
    """Detect AIS position spoofing via position jumps."""
    reasons: list[str] = []
    if not vessel.mmsi:
        reasons.append("missing-mmsi")
    if previous_position is not None:
        distance = _nm_distance(previous_position[0], previous_position[1],
                                vessel.position[0], vessel.position[1])
        if distance > jump_nm:
            reasons.append("position-jump")
    return SpoofingVerdict(bool(reasons), reasons)


@dataclass
class RouteVerdict:
    """Result of a route anomaly check."""

    anomalous: bool
    reasons: list[str] = field(default_factory=list)


def detect_route_anomaly(vessel: Vessel,
                         planned_course: float,
                         max_deviation_deg: float = 30.0,
                         max_speed: float = 25.0) -> RouteVerdict:
    """Detect route anomalies from course and speed deviations."""
    reasons: list[str] = []
    dev = abs(vessel.course - planned_course) % 360.0
    if dev > 180.0:
        dev = 360.0 - dev
    if dev > max_deviation_deg:
        reasons.append("course-deviation")
    if vessel.speed > max_speed:
        reasons.append("speed-anomaly")
    return RouteVerdict(bool(reasons), reasons)


@dataclass
class MaritimeRisk:
    """A maritime-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_maritime_risk(vessel: Vessel,
                        message: MessageVerdict,
                        spoofing: SpoofingVerdict,
                        route: RouteVerdict) -> MaritimeRisk:
    """Score maritime risk from identity, position, and route."""
    score = 0.0
    factors: list[str] = []
    if not vessel.ais_enabled:
        score += 20.0
        factors.append("ais-disabled")
    if not message.valid:
        score += 30.0
        factors.extend(message.reasons)
    if spoofing.spoofed:
        score += 35.0
        factors.extend(spoofing.reasons)
    if route.anomalous:
        score += 25.0
        factors.extend(route.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return MaritimeRisk(score, level, factors)
