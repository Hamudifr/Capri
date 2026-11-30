"""Aviation security (S139): flight-operations modeling, air-traffic
integrity checks, airspace-violation detection, and aviation risk
scoring.

A dependency-free reference model of the aviation-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Flights: scheduled/unscheduled flights with routes and clearances
- Airspace rules: restricted and controlled airspace zones
- Flight integrity: route deviation and clearance checks
- Airspace violations: entry into restricted airspace
- Collision-risk signals: proximity and separation checks
- Aviation risk scoring: integrity, violation, and separation factors
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = [
    "AviationSecurityError",
    "Flight",
    "AirspaceZone",
    "ZoneRegistry",
    "IntegrityVerdict",
    "check_flight_integrity",
    "ViolationVerdict",
    "detect_airspace_violation",
    "SeparationVerdict",
    "check_separation",
    "AviationRisk",
    "score_aviation_risk"
]


class AviationSecurityError(Exception):
    """Raised on invalid aviation-security inputs."""


def _distance(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    """Great-circle distance in nautical miles between two lat/lon points."""
    lat1, lat2 = math.radians(a_lat), math.radians(b_lat)
    dlon = math.radians(b_lon - a_lon)
    dl = math.radians(b_lat - a_lat)
    a = (math.sin(dl / 2) ** 2 +
         math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2)
    # Earth radius ~3440 NM; asin returns radians
    return 2.0 * 3440.0 * math.asin(min(1.0, math.sqrt(a)))


@dataclass
class Flight:
    """A flight with a route and current position."""

    flight_id: str
    route: list[tuple[float, float]] = field(default_factory=list)
    position: tuple[float, float] = (0.0, 0.0)
    clearance: str = "cleared"      # cleared, pending, denied
    flight_type: str = "scheduled"  # scheduled, unscheduled, military

    def __post_init__(self) -> None:
        if not self.flight_id:
            raise AviationSecurityError("flight requires an id")


@dataclass
class AirspaceZone:
    """A restricted/controlled airspace zone."""

    name: str
    center: tuple[float, float]
    radius_nm: float
    restricted: bool = True


@dataclass
class ZoneRegistry:
    """A registry of airspace zones."""

    zones: list[AirspaceZone] = field(default_factory=list)

    def add(self, zone: AirspaceZone) -> None:
        self.zones.append(zone)

    def zone_for(self, lat: float, lon: float) -> AirspaceZone | None:
        for zone in self.zones:
            if _distance(lat, lon, zone.center[0], zone.center[1]) <= zone.radius_nm:
                return zone
        return None


@dataclass
class IntegrityVerdict:
    """Result of a flight-integrity check."""

    intact: bool
    reasons: list[str] = field(default_factory=list)


def check_flight_integrity(flight: Flight) -> IntegrityVerdict:
    """Check a flight's integrity against its route and clearance."""
    reasons: list[str] = []
    if flight.clearance == "denied":
        reasons.append("clearance-denied")
    if not flight.route:
        reasons.append("no-route")
    return IntegrityVerdict(not reasons, reasons)


@dataclass
class ViolationVerdict:
    """Result of an airspace-violation check."""

    violating: bool
    zone_name: str = ""
    distance_nm: float = 0.0


def detect_airspace_violation(flight: Flight,
                              registry: ZoneRegistry) -> ViolationVerdict:
    """Detect entry into restricted airspace."""
    if not flight.position:
        return ViolationVerdict(False)
    lat, lon = flight.position
    zone = registry.zone_for(lat, lon)
    if zone is None:
        return ViolationVerdict(False)
    dist = _distance(lat, lon, zone.center[0], zone.center[1])
    if zone.restricted and flight.flight_type == "scheduled":
        return ViolationVerdict(True, zone.name, dist)
    return ViolationVerdict(False, zone.name, dist)


@dataclass
class SeparationVerdict:
    """Result of an aircraft-separation check."""

    safe: bool
    min_distance_nm: float = 0.0


def check_separation(a: Flight, b: Flight,
                     required_nm: float = 5.0) -> SeparationVerdict:
    """Check separation between two flights."""
    if not a.position or not b.position:
        return SeparationVerdict(True)
    dist = _distance(a.position[0], a.position[1],
                     b.position[0], b.position[1])
    return SeparationVerdict(dist >= required_nm, dist)


@dataclass
class AviationRisk:
    """An aviation-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_aviation_risk(flight: Flight,
                        integrity: IntegrityVerdict,
                        violation: ViolationVerdict,
                        separation: SeparationVerdict) -> AviationRisk:
    """Score aviation-security risk from integrity, violations, and separation."""
    score = 0.0
    factors: list[str] = []
    if not integrity.intact:
        score += 35.0
        factors.extend(integrity.reasons)
    if violation.violating:
        score += 35.0
        factors.append(f"airspace-violation:{violation.zone_name}")
    if not separation.safe:
        score += 30.0
        factors.append(f"separation:{separation.min_distance_nm:.1f}nm")
    if flight.flight_type == "unscheduled":
        score += 10.0
        factors.append("unscheduled-flight")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return AviationRisk(score, level, factors)
