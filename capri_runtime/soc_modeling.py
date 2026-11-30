"""SOC modeling & escalation (S115): staffing coverage, shift
schedules, escalation tiers, and alert routing.

A dependency-free reference model of the security-operations-center
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Shifts: shift schedules with coverage windows
- Analysts: SOC analysts with skills and availability
- Coverage: shift-coverage analysis (who is on duty per window)
- Alerts: alerts with severity and required skill
- Escalation tiers: L1 triage → L2 → L3 escalation paths
- Routing: alert-to-analyst routing with skill matching
- SOC metrics: coverage gaps, escalation latency, load balance
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SOCModelingError",
    "Analyst",
    "Shift",
    "SOCSchedule",
    "CoverageGap",
    "analyze_coverage",
    "Alert",
    "EscalationTier",
    "EscalationPolicy",
    "RoutingVerdict",
    "route_alert",
    "SOCMetrics",
    "compute_metrics",
]


class SOCModelingError(Exception):
    """Raised on invalid SOC-modeling inputs."""


@dataclass
class Analyst:
    """A SOC analyst."""

    name: str
    skills: frozenset[str] = frozenset()
    tier: int = 1


@dataclass
class Shift:
    """A shift assignment."""

    analyst: str
    start_hour: float
    end_hour: float

    def covers(self, hour: float) -> bool:
        return self.start_hour <= hour < self.end_hour


@dataclass
class SOCSchedule:
    """A SOC shift schedule."""

    shifts: list[Shift] = field(default_factory=list)

    def add(self, shift: Shift) -> None:
        self.shifts.append(shift)

    def on_duty(self, hour: float) -> list[str]:
        return [s.analyst for s in self.shifts if s.covers(hour)]


@dataclass
class CoverageGap:
    """A coverage gap: a window with no analyst on duty."""

    start_hour: float
    end_hour: float


def analyze_coverage(schedule: SOCSchedule,
                     hours: tuple[float, float] = (0.0, 24.0)
                     ) -> list[CoverageGap]:
    """Find windows with no analyst on duty."""
    gaps: list[CoverageGap] = []
    current = hours[0]
    step = 1.0
    while current < hours[1]:
        if not schedule.on_duty(current):
            gap_start = current
            while current < hours[1] and not schedule.on_duty(current):
                current += step
            gaps.append(CoverageGap(gap_start, current))
        else:
            current += step
    return gaps


@dataclass
class Alert:
    """A SOC alert."""

    alert_id: str
    severity: str        # low, medium, high, critical
    skill: str = ""
    escalation_level: int = 1

    def __post_init__(self) -> None:
        if self.severity not in ("low", "medium", "high", "critical"):
            raise SOCModelingError(f"unknown severity: {self.severity}")


@dataclass
class EscalationTier:
    """An escalation tier: the level that handles it."""

    level: int
    name: str
    max_severity: str = "low"

    def handles(self, severity: str) -> bool:
        order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        return order[severity] <= order[self.max_severity]


@dataclass
class EscalationPolicy:
    """An escalation policy: tiers ordered by level."""

    tiers: list[EscalationTier] = field(default_factory=list)

    def add_tier(self, tier: EscalationTier) -> None:
        self.tiers.append(tier)

    def tier_for(self, severity: str) -> EscalationTier | None:
        """The lowest tier that handles a severity."""
        for tier in sorted(self.tiers, key=lambda t: t.level):
            if tier.handles(severity):
                return tier
        return None


@dataclass
class RoutingVerdict:
    """Result of alert routing."""

    routed: bool
    reason: str
    analyst: str = ""


def route_alert(alert: Alert, analysts: list[Analyst],
                policy: EscalationPolicy) -> RoutingVerdict:
    """Route an alert to an available analyst with matching skill at
    the right escalation tier."""
    tier = policy.tier_for(alert.severity)
    if tier is None:
        return RoutingVerdict(False, "no-tier-handles-severity")
    candidates = [a for a in analysts
                  if a.tier >= tier.level
                  and (not alert.skill or alert.skill in a.skills)]
    if not candidates:
        return RoutingVerdict(
            False, f"no-analyst-at-tier-{tier.level}")
    # Prefer exact skill match, then lowest tier above required.
    skilled = [a for a in candidates if alert.skill and alert.skill
               in a.skills]
    pool = skilled or candidates
    chosen = min(pool, key=lambda a: a.tier)
    return RoutingVerdict(True, f"routed-to-{chosen.name}",
                          chosen.name)


@dataclass
class SOCMetrics:
    """SOC operational metrics."""

    coverage_ratio: float
    escalations: int
    max_analyst_load: int


def compute_metrics(schedule: SOCSchedule, alerts: list[Alert],
                    analysts: list[Analyst],
                    hour: float = 12.0) -> SOCMetrics:
    """Compute SOC metrics: coverage ratio, escalations needed, and
    analyst load."""
    gaps = analyze_coverage(schedule)
    covered = 24.0 - sum(g.end_hour - g.start_hour for g in gaps)
    coverage_ratio = covered / 24.0 if covered else 0.0
    escalations = sum(1 for a in alerts if a.escalation_level > 1)
    on_duty = schedule.on_duty(hour)
    loads = {name: 0 for name in on_duty}
    for alert in alerts:
        verdict = route_alert(alert, analysts, EscalationPolicy(
            [EscalationTier(1, "L1", "medium"),
             EscalationTier(2, "L2", "high"),
             EscalationTier(3, "L3", "critical")]))
        if verdict.routed and verdict.analyst in loads:
            loads[verdict.analyst] += 1
    max_load = max(loads.values()) if loads else 0
    return SOCMetrics(coverage_ratio, escalations, max_load)
