"""S165: SIEM and detection-engineering security.

Encodes the detection-engineering object model: log sources,
detection rules, alert quality, coverage posture, and SIEM risk
scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "LogSource",
    "DetectionRule",
    "Alert",
    "SIEMError",
    "SourceVerdict",
    "RuleVerdict",
    "AlertVerdict",
    "SIEMRisk",
    "check_source",
    "check_rule",
    "check_alert",
    "score_siem_risk",
]


class SIEMError(ValueError):
    """Raised on invalid SIEM model input."""


@dataclass(frozen=True)
class LogSource:
    source_id: str
    kind: str
    forwarding_encrypted: bool
    retention_days: float
    covers_critical: bool

    def __post_init__(self) -> None:
        if not self.source_id:
            raise SIEMError("source_id is required")
        if self.kind not in ("firewall", "endpoint", "auth", "app",
                             "network", "cloud", "ot"):
            raise SIEMError("invalid log source kind")


@dataclass(frozen=True)
class DetectionRule:
    rule_id: str
    name: str
    covers_mitre: bool
    tested: bool
    tuning_level: float = 0.0

    def __post_init__(self) -> None:
        if not self.rule_id or not self.name:
            raise SIEMError("rule_id and name are required")
        if not 0.0 <= self.tuning_level <= 1.0:
            raise SIEMError("tuning_level must be in [0, 1]")


@dataclass(frozen=True)
class Alert:
    alert_id: str
    rule_id: str
    severity: str
    acknowledged: bool
    age_minutes: float = 0.0

    def __post_init__(self) -> None:
        if self.severity not in ("low", "medium", "high", "critical"):
            raise SIEMError("invalid alert severity")


@dataclass(frozen=True)
class SourceVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RuleVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AlertVerdict:
    healthy: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SIEMRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_source(source: LogSource) -> SourceVerdict:
    """Check a log source's forwarding, retention, and coverage."""
    reasons: List[str] = []
    if not source.forwarding_encrypted:
        reasons.append("log-forwarding-unencrypted")
    if source.retention_days < 30.0:
        reasons.append("log-retention-short")
    return SourceVerdict(safe=not reasons, reasons=tuple(reasons))


def check_rule(rule: DetectionRule) -> RuleVerdict:
    """Check a detection rule's coverage, testing, and tuning."""
    reasons: List[str] = []
    if not rule.covers_mitre:
        reasons.append("rule-no-mitre-coverage")
    if not rule.tested:
        reasons.append("rule-not-tested")
    if rule.tuning_level < 0.7:
        reasons.append("rule-tuning-weak")
    return RuleVerdict(safe=not reasons, reasons=tuple(reasons))


def check_alert(alert: Alert) -> AlertVerdict:
    """Check alert handling: acknowledgement and age."""
    reasons: List[str] = []
    if not alert.acknowledged:
        reasons.append("alert-unacknowledged")
    if alert.severity in ("high", "critical") and \
            alert.age_minutes > 60.0:
        reasons.append("alert-stale")
    return AlertVerdict(healthy=not reasons, reasons=tuple(reasons))


def score_siem_risk(sources: Tuple[SourceVerdict, ...],
                    rules: Tuple[RuleVerdict, ...],
                    alerts: Tuple[AlertVerdict, ...],
                    coverage_complete: bool) -> SIEMRisk:
    """Score SIEM risk from log-source, rule, alert, and coverage
    posture."""
    score = 0.0
    factors: List[str] = []
    if not coverage_complete:
        score += 30.0
        factors.append("coverage-incomplete")
    for sv in sources:
        if not sv.safe:
            score += 25.0
            factors.extend(sv.reasons)
            break
    for rv in rules:
        if not rv.safe:
            score += 20.0
            factors.extend(rv.reasons)
            break
    for av in alerts:
        if not av.healthy:
            score += 15.0
            factors.extend(av.reasons)
            break
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SIEMRisk(score, level, tuple(factors))
