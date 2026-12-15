"""UAV / drone security (S133): fleet modeling, geofencing,
command-link security, and UAV-risk scoring.

A dependency-free reference model of the UAV-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- UAV fleet: drones with identity, capability, and link posture
- Geofencing: allowed-airspace zones with boundary checks
- Command links: C2 link encryption/authentication modeling
- Flight anomalies: altitude, speed, and position anomalies
- Rogue-drone detection: unauthorized-fleet detection
- UAV risk scoring: link, flight, and rogue factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "UAVSecurityError",
    "UAV",
    "UAVFleet",
    "Geofence",
    "GeofenceVerdict",
    "check_geofence",
    "CommandLink",
    "LinkVerdict",
    "check_link",
    "FlightTelemetry",
    "FlightVerdict",
    "detect_flight_anomalies",
    "RogueVerdict",
    "detect_rogue",
    "UAVRisk",
    "score_uav_risk",
]


class UAVSecurityError(Exception):
    """Raised on invalid UAV-security inputs."""


@dataclass
class UAV:
    """A drone in the fleet."""

    serial: str
    kind: str = "quadcopter"   # quadcopter, fixed-wing, swarm-node
    link_encrypted: bool = False
    link_authenticated: bool = False
    authorized: bool = False

    def __post_init__(self) -> None:
        if self.kind not in ("quadcopter", "fixed-wing", "swarm-node"):
            raise UAVSecurityError(f"unknown kind: {self.kind}")


@dataclass
class UAVFleet:
    """A fleet of UAVs."""

    drones: dict[str, UAV] = field(default_factory=dict)

    def add(self, drone: UAV) -> None:
        self.drones[drone.serial] = drone


@dataclass
class Geofence:
    """An allowed-airspace geofence."""

    name: str
    center: tuple[float, float]
    radius_m: float

    def __post_init__(self) -> None:
        if self.radius_m <= 0:
            raise UAVSecurityError("invalid geofence radius")


@dataclass
class GeofenceVerdict:
    """Result of a geofence check."""

    inside: bool
    reason: str


def check_geofence(position: tuple[float, float],
                   fence: Geofence) -> GeofenceVerdict:
    """Check whether a position is inside a geofence."""
    distance = ((position[0] - fence.center[0]) ** 2
                + (position[1] - fence.center[1]) ** 2) ** 0.5
    if distance <= fence.radius_m:
        return GeofenceVerdict(True, "inside-fence")
    return GeofenceVerdict(False, "outside-fence")


@dataclass
class CommandLink:
    """A UAV command-and-control link."""

    drone_serial: str
    encrypted: bool = False
    authenticated: bool = False


@dataclass
class LinkVerdict:
    """Result of a C2 link check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_link(link: CommandLink) -> LinkVerdict:
    """Check a C2 link for encryption and authentication."""
    reasons: list[str] = []
    if not link.encrypted:
        reasons.append("no-encryption")
    if not link.authenticated:
        reasons.append("no-authentication")
    return LinkVerdict(not reasons, reasons)


@dataclass
class FlightTelemetry:
    """UAV flight telemetry."""

    drone_serial: str
    timestamp: float
    altitude_m: float = 0.0
    speed_ms: float = 0.0
    position: tuple[float, float] = (0.0, 0.0)


@dataclass
class FlightVerdict:
    """Result of flight-anomaly detection."""

    anomalies: bool
    reasons: list[str] = field(default_factory=list)


def detect_flight_anomalies(telemetry: list[FlightTelemetry],
                            max_altitude_m: float = 120.0,
                            max_speed_ms: float = 20.0) -> FlightVerdict:
    """Detect flight anomalies: altitude and speed violations."""
    reasons: list[str] = []
    for sample in telemetry:
        if sample.altitude_m > max_altitude_m:
            reasons.append("altitude-violation")
            break
        if sample.speed_ms > max_speed_ms:
            reasons.append("speed-violation")
            break
    return FlightVerdict(bool(reasons), reasons)


@dataclass
class RogueVerdict:
    """Result of rogue-drone detection."""

    rogue: bool
    reasons: list[str] = field(default_factory=list)


def detect_rogue(fleet: UAVFleet) -> RogueVerdict:
    """Detect rogue drones: unauthorized or unauthenticated
    fleet members."""
    reasons: list[str] = []
    for drone in fleet.drones.values():
        if not drone.authorized:
            reasons.append(f"unauthorized:{drone.serial}")
        elif not drone.link_authenticated:
            reasons.append(f"unauthenticated:{drone.serial}")
    return RogueVerdict(bool(reasons), reasons)


@dataclass
class UAVRisk:
    """A UAV-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_uav_risk(drone: UAV,
                   link: CommandLink | None = None,
                   flight: FlightVerdict | None = None) -> UAVRisk:
    """Score a drone's risk from posture, link, and flight
    signals."""
    score = 0.0
    factors: list[str] = []
    if not drone.link_encrypted:
        score += 25.0
        factors.append("link-unencrypted")
    if not drone.link_authenticated:
        score += 25.0
        factors.append("link-unauthenticated")
    if not drone.authorized:
        score += 30.0
        factors.append("unauthorized")
    if link is not None:
        verdict = check_link(link)
        if not verdict.safe:
            score += 10.0
            factors.extend(verdict.reasons)
    if flight is not None and flight.anomalies:
        score += 20.0
        factors.extend(flight.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return UAVRisk(score, level, factors)
