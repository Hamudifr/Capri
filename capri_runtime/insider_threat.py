"""Insider threat (S95): behavioral baselines, anomaly scoring,
risk factors, and insider-risk levels.

A dependency-free reference model of the insider-threat layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Behavior baselines: per-user baseline activity profiles
- Anomaly scoring: deviations from baseline (volume, time, access)
- Risk factors: access patterns, data access, policy violations,
  behavioral signals
- Insider personas: disgruntled, negligent, compromised, malicious
- Risk levels: low/medium/high/critical insider risk
- Detection signals: data staging, off-hours access, mass downloads
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "InsiderError",
    "UserBaseline",
    "ActivityEvent",
    "BehaviorAnomaly",
    "RiskFactor",
    "InsiderProfile",
    "InsiderThreatAnalyzer",
    "InsiderRiskLevel",
    "InsiderRiskAssessment",
]


class InsiderError(Exception):
    """Raised on invalid insider-threat inputs."""


@dataclass
class UserBaseline:
    """A user's baseline activity profile."""

    username: str
    typical_hours: tuple[float, float] = (9.0, 17.0)   # work hours
    typical_data_volume: float = 10_000.0              # bytes/day
    typical_access_count: int = 20                      # per day
    sensitive_access: bool = False

    def within_hours(self, hour: float) -> bool:
        start, end = self.typical_hours
        return start <= hour < end


@dataclass
class ActivityEvent:
    """A single user activity event."""

    username: str
    kind: str             # data_access, download, login, email, web
    volume: float = 0.0
    hour: float = 12.0
    detail: str = ""


@dataclass
class BehaviorAnomaly:
    """A detected behavioral anomaly for a user."""

    username: str
    kind: str            # off-hours, volume-spike, sensitive-access,
                         # mass-download, unusual-pattern
    detail: str
    score: float


@dataclass
class RiskFactor:
    """A weighted insider risk factor."""

    name: str
    weight: float
    present: bool = False
    detail: str = ""


@dataclass
class InsiderProfile:
    """A user's insider-threat profile."""

    username: str
    anomalies: list[BehaviorAnomaly] = field(default_factory=list)
    factors: list[RiskFactor] = field(default_factory=list)
    persona: str = "unknown"    # disgruntled, negligent, compromised, malicious


@dataclass
class InsiderThreatAnalyzer:
    """Analyzes activity against baselines and scores risk."""

    baselines: dict[str, UserBaseline] = field(default_factory=dict)
    profiles: dict[str, InsiderProfile] = field(default_factory=dict)

    def add_baseline(self, baseline: UserBaseline) -> None:
        self.baselines[baseline.username] = baseline

    def analyze(self, event: ActivityEvent) -> BehaviorAnomaly | None:
        """Analyze an event against the user's baseline."""
        baseline = self.baselines.get(event.username)
        if baseline is None:
            return None
        if event.kind == "data_access" and baseline.sensitive_access is False:
            return BehaviorAnomaly(
                event.username, "sensitive-access",
                f"{event.username} accessed sensitive data", 30.0)
        if not baseline.within_hours(event.hour):
            return BehaviorAnomaly(
                event.username, "off-hours",
                f"{event.username} active at hour {event.hour:.1f}", 20.0)
        if event.kind == "download" and \
                event.volume > baseline.typical_data_volume * 10:
            return BehaviorAnomaly(
                event.username, "mass-download",
                f"{event.username} mass download of {event.volume:.0f} bytes",
                50.0)
        if event.kind == "download" and \
                event.volume > baseline.typical_data_volume * 3:
            return BehaviorAnomaly(
                event.username, "volume-spike",
                f"{event.username} downloaded {event.volume:.0f} bytes "
                f"(baseline {baseline.typical_data_volume:.0f})", 35.0)
        return None

    def observe(self, event: ActivityEvent) -> BehaviorAnomaly | None:
        """Record an event and its anomaly in the user's profile."""
        anomaly = self.analyze(event)
        profile = self.profiles.setdefault(event.username,
                                           InsiderProfile(event.username))
        if anomaly is not None:
            profile.anomalies.append(anomaly)
        return anomaly

    def update_factors(self, username: str, factors: list[RiskFactor]) -> None:
        profile = self.profiles.setdefault(username,
                                           InsiderProfile(username))
        profile.factors.extend(factors)

    def risk_score(self, username: str) -> float:
        """Compute an insider risk score from anomalies and factors."""
        profile = self.profiles.get(username)
        if profile is None:
            return 0.0
        score = sum(a.score for a in profile.anomalies)
        score += sum(f.weight for f in profile.factors if f.present)
        return min(score, 100.0)

    def risk_level(self, username: str) -> str:
        score = self.risk_score(username)
        if score >= 70:
            return "critical"
        if score >= 40:
            return "high"
        if score >= 15:
            return "medium"
        return "low"


@dataclass
class InsiderRiskLevel:
    """Risk level thresholds."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class InsiderRiskAssessment:
    """A full insider-risk assessment for a user."""

    username: str
    score: float
    level: str
    anomaly_count: int
    persona: str
    top_anomalies: list[str] = field(default_factory=list)


def assess_insider(username: str, analyzer: InsiderThreatAnalyzer
                   ) -> InsiderRiskAssessment:
    """Produce a full insider-risk assessment for a user."""
    profile = analyzer.profiles.get(username)
    score = analyzer.risk_score(username)
    anomalies = profile.anomalies if profile else []
    top = sorted(anomalies, key=lambda a: a.score, reverse=True)[:3]
    return InsiderRiskAssessment(
        username, score, analyzer.risk_level(username),
        len(anomalies), profile.persona if profile else "unknown",
        [a.kind for a in top])
