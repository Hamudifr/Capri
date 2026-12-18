"""Physical security (S110): access zones, badge credentials,
tailgating detection, and environmental monitoring.

A dependency-free reference model of the physical-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Access zones: secured areas with access requirements
- Badge credentials: badges with permissions and expiry
- Access events: door events and access decisions
- Tailgating: piggyback detection from event sequences
- Environmental monitoring: sensor readings (temperature, humidity,
  power) and threshold alerts
- Physical risk scoring
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "PhysicalSecurityError",
    "AccessZone",
    "Badge",
    "AccessEvent",
    "AccessDecision",
    "ZoneGuard",
    "TailgatingVerdict",
    "detect_tailgating",
    "EnvironmentalSensor",
    "EnvironmentalMonitor",
    "PhysicalRiskAssessment",
    "score_physical_risk",
]


class PhysicalSecurityError(Exception):
    """Raised on invalid physical-security inputs."""


@dataclass
class AccessZone:
    """A secured physical zone."""

    name: str
    sensitivity: str = "standard"   # standard, restricted, sensitive
    requires_badge: bool = True

    def __post_init__(self) -> None:
        if self.sensitivity not in ("standard", "restricted", "sensitive"):
            raise PhysicalSecurityError(
                f"unknown sensitivity: {self.sensitivity}")


@dataclass
class Badge:
    """A physical access badge."""

    badge_id: str
    holder: str
    zones: frozenset[str] = frozenset()
    expires_at: float = 0.0        # 0.0 = never expires

    def is_valid_at(self, now: float) -> bool:
        return self.expires_at == 0.0 or now <= self.expires_at


@dataclass
class AccessEvent:
    """A physical access event at a door."""

    timestamp: float
    zone: str
    badge_id: str
    granted: bool = True
    door_open_seconds: float = 0.0


@dataclass
class AccessDecision:
    """Result of an access decision."""

    allowed: bool
    reason: str


@dataclass
class ZoneGuard:
    """A zone access guard."""

    zones: dict[str, AccessZone] = field(default_factory=dict)
    badges: dict[str, Badge] = field(default_factory=dict)

    def add_zone(self, zone: AccessZone) -> None:
        self.zones[zone.name] = zone

    def add_badge(self, badge: Badge) -> None:
        self.badges[badge.badge_id] = badge

    def check(self, badge_id: str, zone: str, now: float
              ) -> AccessDecision:
        """Check a badge against a zone."""
        zone_obj = self.zones.get(zone)
        if zone_obj is None:
            return AccessDecision(False, "unknown-zone")
        if not zone_obj.requires_badge:
            return AccessDecision(True, "zone-open")
        badge = self.badges.get(badge_id)
        if badge is None:
            return AccessDecision(False, "unknown-badge")
        if not badge.is_valid_at(now):
            return AccessDecision(False, "expired-badge")
        if zone not in badge.zones:
            return AccessDecision(False, "badge-not-authorized")
        return AccessDecision(True, "badge-authorized")


@dataclass
class TailgatingVerdict:
    """Result of a tailgating detection check."""

    tailgating: bool
    reason: str


def detect_tailgating(events: list[AccessEvent],
                      max_gap: float = 5.0) -> TailgatingVerdict:
    """Detect tailgating from access events.

    A successful entry followed by another entry within ``max_gap``
    seconds with no separate authorization is flagged as tailgating.
    """
    if not events:
        return TailgatingVerdict(False, "no-events")
    ordered = sorted(events, key=lambda e: e.timestamp)
    for index in range(1, len(ordered)):
        previous, current = ordered[index - 1], ordered[index]
        if previous.granted and current.granted \
                and current.timestamp - previous.timestamp <= max_gap:
            return TailgatingVerdict(
                True,
                f"entry-at-{current.timestamp:.1f} within {max_gap}s "
                f"of prior entry")
    return TailgatingVerdict(False, "no-tailgating")


@dataclass
class EnvironmentalSensor:
    """An environmental sensor reading."""

    name: str
    kind: str            # temperature, humidity, power
    value: float
    threshold: float
    unit: str = ""

    def is_alert(self) -> bool:
        return abs(self.value - self.threshold) > 0.0 and \
            self.value > self.threshold


@dataclass
class EnvironmentalMonitor:
    """Monitors environmental sensors."""

    sensors: list[EnvironmentalSensor] = field(default_factory=list)

    def add(self, sensor: EnvironmentalSensor) -> None:
        self.sensors.append(sensor)

    def alerts(self) -> list[EnvironmentalSensor]:
        return [s for s in self.sensors if s.is_alert()]


@dataclass
class PhysicalRiskAssessment:
    """A physical-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_physical_risk(tailgating: TailgatingVerdict,
                        monitor: EnvironmentalMonitor,
                        expired_badges: int = 0) -> PhysicalRiskAssessment:
    """Score physical risk from tailgating, environmental alerts,
    and expired badges."""
    score = 0.0
    factors: list[str] = []
    if tailgating.tailgating:
        score += 40.0
        factors.append("tailgating")
    score += min(len(monitor.alerts()) * 15.0, 40.0)
    if monitor.alerts():
        factors.append("environmental-alerts")
    score += min(expired_badges * 10.0, 20.0)
    if expired_badges:
        factors.append("expired-badges")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return PhysicalRiskAssessment(score, level, factors)
