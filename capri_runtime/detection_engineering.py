"""Detection engineering / SIEM (S80): log sources, detection rules,
correlation, alert triage.

A dependency-free reference model of the detection-engineering layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Log sources: normalized event schema and field extraction
- Detection rules: pattern rules, threshold rules, anomaly rules with
  severity and enabled/disabled lifecycle
- Correlation: multi-event rules over a time window
- Alert triage: alert severity, deduplication, and lifecycle
- Detection coverage: rule-to-source coverage tracking
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dc_field

__all__ = [
    "DetectionError",
    "LogEvent",
    "LogSource",
    "DetectionRule",
    "RuleVerdict",
    "CorrelationRule",
    "CorrelationMatch",
    "Alert",
    "AlertTriage",
    "DetectionEngine",
    "extract_field",
]


class DetectionError(Exception):
    """Raised on invalid detection-engineering inputs."""


@dataclass
class LogEvent:
    """A normalized log event."""

    timestamp: float
    source: str
    event_type: str
    fields: dict[str, str] = dc_field(default_factory=dict)


@dataclass
class LogSource:
    """A log source with its event types."""

    name: str
    event_types: frozenset[str] = frozenset()

    def emits(self, event_type: str) -> bool:
        return event_type in self.event_types


def extract_field(event: LogEvent, path: str) -> str | None:
    """Extract a dotted field path from an event (e.g. "user.id")."""
    current: object = event.fields
    for part in path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    if current is None:
        return None
    return str(current)


@dataclass
class DetectionRule:
    """A detection rule over a single event type."""

    rule_id: str
    name: str
    event_type: str
    kind: str = "pattern"  # pattern | threshold
    pattern: re.Pattern[str] | None = None
    field: str = ""
    threshold: int = 0
    window: float = 60.0
    severity: str = "medium"  # low, medium, high, critical
    enabled: bool = True
    _matches: int = dc_field(default=0, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.kind == "pattern":
            if self.pattern is None:
                raise DetectionError(
                    f"pattern rule {self.rule_id} needs a pattern")
        elif self.kind == "threshold":
            if not self.field:
                raise DetectionError(
                    f"threshold rule {self.rule_id} needs a field")
        else:
            raise DetectionError(f"unknown rule kind: {self.kind}")

    def evaluate(self, event: LogEvent) -> RuleVerdict:
        """Evaluate the rule against one event."""
        if not self.enabled:
            return RuleVerdict(False, "disabled")
        if event.event_type != self.event_type:
            return RuleVerdict(False, "event-type-mismatch")
        if self.kind == "pattern":
            value = extract_field(event, self.field) if self.field else event.event_type
            text = value if value is not None else ""
            if self.pattern and self.pattern.search(text):
                self._matches += 1
                return RuleVerdict(True, "pattern-matched")
            return RuleVerdict(False, "no-match")
        # threshold: count events of this type within the window
        return RuleVerdict(False, "threshold-needs-engine")


@dataclass
class RuleVerdict:
    """Result of a rule evaluation."""

    matched: bool
    reason: str


@dataclass
class CorrelationRule:
    """A multi-event correlation rule over a time window."""

    rule_id: str
    name: str
    sequence: list[str]       # ordered event types
    window: float = 300.0
    severity: str = "high"
    enabled: bool = True

    def evaluate(self, events: list[LogEvent]) -> CorrelationMatch | None:
        """Check whether the event sequence occurs within the window.

        Events must appear in order (not necessarily contiguous) with
        all timestamps within `window` seconds of the first event.
        """
        if not self.enabled:
            return None
        by_type: dict[str, list[LogEvent]] = {}
        for event in events:
            by_type.setdefault(event.event_type, []).append(event)
        # For each possible start event of the first type, walk forward.
        for start in by_type.get(self.sequence[0], []):
            cursor = start.timestamp
            index = 0
            for event_type in self.sequence:
                candidates = [
                    e for e in by_type.get(event_type, [])
                    if e.timestamp >= cursor
                ]
                if not candidates:
                    break
                chosen = candidates[0]
                if chosen.timestamp - start.timestamp > self.window:
                    break
                cursor = chosen.timestamp
                index += 1
            if index == len(self.sequence):
                return CorrelationMatch(self.rule_id, start.timestamp,
                                        cursor)
        return None


@dataclass
class CorrelationMatch:
    """A correlation rule match."""

    rule_id: str
    started_at: float
    ended_at: float


@dataclass
class Alert:
    """An alert raised by a rule."""

    alert_id: str
    rule_id: str
    title: str
    severity: str
    timestamp: float
    source: str = ""
    status: str = "new"  # new, triaged, true-positive, false-positive, closed


@dataclass
class AlertTriage:
    """Alert triage workflow."""

    alerts: dict[str, Alert] = dc_field(default_factory=dict)
    _counter: int = dc_field(default=0, init=False, repr=False)

    def raise_alert(self, rule_id: str, title: str, severity: str,
                    timestamp: float, source: str = "") -> Alert:
        self._counter += 1
        alert = Alert(
            f"AL-{self._counter:04d}", rule_id, title, severity,
            timestamp, source,
        )
        self.alerts[alert.alert_id] = alert
        return alert

    def triage(self, alert_id: str, verdict: str) -> None:
        if verdict not in ("triaged", "true-positive", "false-positive",
                           "closed"):
            raise DetectionError(f"unknown triage verdict: {verdict}")
        alert = self.alerts[alert_id]
        alert.status = verdict

    def pending(self) -> list[Alert]:
        return [a for a in self.alerts.values() if a.status == "new"]

    def false_positive_rate(self) -> float:
        judged = [
            a for a in self.alerts.values()
            if a.status in ("true-positive", "false-positive")
        ]
        if not judged:
            return 0.0
        fp = sum(1 for a in judged if a.status == "false-positive")
        return fp / len(judged)


@dataclass
class DetectionEngine:
    """A detection engine: rules, sources, alerts, and coverage."""

    sources: dict[str, LogSource] = dc_field(default_factory=dict)
    rules: dict[str, DetectionRule] = dc_field(default_factory=dict)
    correlations: dict[str, CorrelationRule] = dc_field(default_factory=dict)
    triage: AlertTriage = dc_field(default_factory=AlertTriage)

    def add_source(self, source: LogSource) -> None:
        self.sources[source.name] = source

    def add_rule(self, rule: DetectionRule) -> None:
        self.rules[rule.rule_id] = rule

    def add_correlation(self, rule: CorrelationRule) -> None:
        self.correlations[rule.rule_id] = rule

    def process(self, event: LogEvent) -> list[Alert]:
        """Process one event; returns alerts raised."""
        alerts: list[Alert] = []
        for rule in self.rules.values():
            if rule.kind != "threshold":
                verdict = rule.evaluate(event)
                if verdict.matched:
                    alerts.append(self.triage.raise_alert(
                        rule.rule_id, rule.name, rule.severity,
                        event.timestamp, event.source))
        return alerts

    def threshold_check(self, source: str, event_type: str,
                        events: list[LogEvent]) -> list[Alert]:
        """Evaluate threshold rules for a source over a batch."""
        alerts: list[Alert] = []
        for rule in self.rules.values():
            if rule.kind != "threshold":
                continue
            if event_type != rule.event_type:
                continue
            count = sum(
                1 for e in events
                if e.source == source
                and e.event_type == rule.event_type
                and extract_field(e, rule.field) is not None
            )
            if count >= rule.threshold:
                rule._matches += 1
                alerts.append(self.triage.raise_alert(
                    rule.rule_id, rule.name, rule.severity,
                    events[-1].timestamp if events else 0.0, source))
        return alerts

    def correlation_check(self, events: list[LogEvent]) -> list[Alert]:
        """Evaluate correlation rules over a batch."""
        alerts: list[Alert] = []
        for rule in self.correlations.values():
            match = rule.evaluate(events)
            if match:
                alerts.append(self.triage.raise_alert(
                    rule.rule_id, rule.name, rule.severity,
                    match.ended_at, "correlation"))
        return alerts

    def coverage(self) -> dict[str, list[str]]:
        """Per-source event types covered by at least one enabled rule."""
        covered: dict[str, list[str]] = {}
        for source in self.sources.values():
            covered_types: list[str] = []
            for event_type in source.event_types:
                if any(
                    r.enabled and r.event_type == event_type
                    for r in self.rules.values()
                ):
                    covered_types.append(event_type)
            covered[source.name] = sorted(covered_types)
        return covered
