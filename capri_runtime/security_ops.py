"""Security operations (S46): SIEM correlation, anomaly detection, metrics.

A dependency-free reference model of the operations layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Log events (timestamp, source, severity, fields)
- Rule-based event correlation (SIEM-style detection)
- Baseline anomaly detection (mean/stddev, z-score thresholds)
- Security metrics: MTTD, MTTR, MTTC from incident timelines
- Alert pipeline (dedupe, prioritize, escalate)
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field


class SecurityOpsError(ValueError):
    """Raised for invalid operations inputs."""


# ---------------------------------------------------------------------------
# Log events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LogEvent:
    """A structured log event from a source."""

    timestamp: float
    source: str
    severity: str  # INFO | WARNING | ERROR | CRITICAL
    message: str
    fields: dict[str, str] = field(default_factory=dict)


SEVERITY_RANK: dict[str, int] = {"INFO": 0, "WARNING": 1, "ERROR": 2, "CRITICAL": 3}


def severity_rank(severity: str) -> int:
    """The numeric rank of a log severity level."""
    try:
        return SEVERITY_RANK[severity.upper()]
    except KeyError:
        raise SecurityOpsError(f"unknown severity: {severity!r}") from None


# ---------------------------------------------------------------------------
# Rule-based correlation (SIEM-style)
# ---------------------------------------------------------------------------

@dataclass
class CorrelationRule:
    """A detection rule: name + predicate over events.

    ``matches(events)`` returns True when the rule's signature is present
    in the recent event stream (e.g., >= 5 failed logins from one source
    within a window = brute-force alert).
    """

    name: str
    description: str = ""

    def matches(self, events: list[LogEvent]) -> bool:
        raise NotImplementedError


@dataclass
class BruteForceRule(CorrelationRule):
    """Detects repeated failed authentications from one source."""

    threshold: int = 5
    window_seconds: float = 300.0

    def __init__(self, threshold: int = 5, window_seconds: float = 300.0) -> None:
        super().__init__(name="brute_force", description="repeated failed logins from one source")
        self.threshold = threshold
        self.window_seconds = window_seconds

    def matches(self, events: list[LogEvent]) -> bool:
        now = events[-1].timestamp if events else 0.0
        window_start = now - self.window_seconds
        failures = [
            e for e in events
            if e.message == "login_failed" and e.timestamp >= window_start
        ]
        # count distinct sources
        sources = {e.source for e in failures}
        return any(
            sum(1 for e in failures if e.source == src) >= self.threshold
            for src in sources
        )


@dataclass
class PortScanRule(CorrelationRule):
    """Detects connection attempts to many distinct ports on one host."""

    threshold: int = 10
    window_seconds: float = 300.0

    def __init__(self, threshold: int = 10, window_seconds: float = 300.0) -> None:
        super().__init__(name="port_scan", description="many distinct ports probed on one host")
        self.threshold = threshold
        self.window_seconds = window_seconds

    def matches(self, events: list[LogEvent]) -> bool:
        now = events[-1].timestamp if events else 0.0
        window_start = now - self.window_seconds
        probes = [e for e in events if e.message == "connect_attempt" and e.timestamp >= window_start]
        by_host: dict[str, set[str]] = {}
        for event in probes:
            by_host.setdefault(event.source, set()).add(event.fields.get("port", ""))
        return any(len(ports) >= self.threshold for ports in by_host.values())


@dataclass
class PrivilegeEscalationRule(CorrelationRule):
    """Detects a sequence of successful privilege-changing actions."""

    def __init__(self) -> None:
        super().__init__(name="privilege_escalation", description="successful privilege change")

    def matches(self, events: list[LogEvent]) -> bool:
        return any(e.message == "privilege_granted" and e.severity != "INFO" for e in events)


def evaluate_rules(rules: list[CorrelationRule], events: list[LogEvent]) -> list[CorrelationRule]:
    """Return the rules that match the event stream (in rule order)."""
    return [rule for rule in rules if rule.matches(events)]


# ---------------------------------------------------------------------------
# Anomaly detection
# ---------------------------------------------------------------------------

@dataclass
class Baseline:
    """A statistical baseline: mean and standard deviation of a metric."""

    mean: float
    stdev: float

    def z_score(self, value: float) -> float:
        """The z-score of a value relative to the baseline."""
        if self.stdev == 0:
            return 0.0
        return abs(value - self.mean) / self.stdev

    def is_anomaly(self, value: float, threshold: float = 3.0) -> bool:
        """True if the value is an outlier beyond the threshold."""
        return self.z_score(value) > threshold


def build_baseline(values: list[float]) -> Baseline:
    """Build a baseline from historical values."""
    if not values:
        raise SecurityOpsError("cannot build baseline from empty data")
    return Baseline(mean=statistics.fmean(values), stdev=statistics.pstdev(values))


# ---------------------------------------------------------------------------
# Security metrics (MTTD / MTTR / MTTC)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IncidentTiming:
    """Timing data for one incident: detected, contained, resolved."""

    id: str
    detected_at: float
    contained_at: float | None = None
    resolved_at: float | None = None


def mean_time_to_detect(incidents: list[IncidentTiming], detected_baseline: float) -> float:
    """MTTD: average time from occurrence (baseline) to detection."""
    if not incidents:
        return 0.0
    return statistics.fmean([i.detected_at - detected_baseline for i in incidents])


def mean_time_to_contain(incidents: list[IncidentTiming]) -> float:
    """MTTC: average time from detection to containment."""
    contained = [i for i in incidents if i.contained_at is not None]
    if not contained:
        return 0.0
    return statistics.fmean([i.contained_at - i.detected_at for i in contained])


def mean_time_to_resolve(incidents: list[IncidentTiming]) -> float:
    """MTTR: average time from detection to resolution."""
    resolved = [i for i in incidents if i.resolved_at is not None]
    if not resolved:
        return 0.0
    return statistics.fmean([i.resolved_at - i.detected_at for i in resolved])


# ---------------------------------------------------------------------------
# Alert pipeline
# ---------------------------------------------------------------------------

@dataclass
class Alert:
    """A security alert raised by a rule."""

    rule_name: str
    severity: str
    message: str
    timestamp: float
    fingerprint: str


def alert_fingerprint(rule_name: str, source: str, timestamp_window: float) -> str:
    """A dedupe fingerprint: rule + source + coarse time window."""
    return f"{rule_name}|{source}|{int(timestamp_window)}"


@dataclass
class AlertPipeline:
    """Correlates events into alerts, dedupes and prioritizes them."""

    rules: list[CorrelationRule] = field(default_factory=list)
    events: list[LogEvent] = field(default_factory=list)
    _seen_fingerprints: set[str] = field(default_factory=set)

    def add_rule(self, rule: CorrelationRule) -> None:
        self.rules.append(rule)

    def add_event(self, event: LogEvent) -> None:
        self.events.append(event)

    def process(self, now: float, window: float = 60.0) -> list[Alert]:
        """Correlate the current event stream into deduped, prioritized alerts."""
        alerts: list[Alert] = []
        for rule in evaluate_rules(self.rules, self.events):
            source = self.events[-1].source if self.events else "unknown"
            fingerprint = alert_fingerprint(rule.name, source, now - window)
            if fingerprint in self._seen_fingerprints:
                continue  # dedupe
            self._seen_fingerprints.add(fingerprint)
            alerts.append(Alert(
                rule_name=rule.name,
                severity="CRITICAL" if rule.name in ("brute_force", "privilege_escalation") else "WARNING",
                message=rule.description,
                timestamp=now,
                fingerprint=fingerprint,
            ))
        # prioritize by severity, then rule name
        alerts.sort(key=lambda a: (-severity_rank(a.severity), a.rule_name))
        return alerts
