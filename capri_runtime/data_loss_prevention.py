"""Data loss prevention (S93): content classification, DLP rules,
exfiltration channel detection, and incidents.

A dependency-free reference model of the DLP layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Content classification: sensitive data types (PII, PCI, secrets,
  source code, financial)
- DLP policies: rules with scope, channels, and actions
- Rule matching: pattern-based sensitive-data detection over text
- Channels: email, web, removable media, cloud-upload, print
- Exfiltration detection: volume and channel heuristics
- Incidents: violations with severity and triage state
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "DLPError",
    "DataClass",
    "classify_text",
    "DLPPolicy",
    "DLPRule",
    "PolicyEngine",
    "PolicyVerdict",
    "ExfiltrationEvent",
    "ExfiltrationDetector",
    "DLPIncident",
    "DLPIncidentTracker",
]


class DLPError(Exception):
    """Raised on invalid DLP inputs."""


# Sensitive data types with their detection patterns.
_DATA_PATTERNS: dict[str, tuple[re.Pattern[str], str]] = {
    "email": (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
              "personal-data"),
    "credit_card": (re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
                    "pci-data"),
    "ssn": (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "personal-data"),
    "api_key": (re.compile(r"(?:sk|pk|AKIA)[-_A-Za-z0-9]{12,}"),
                "secrets"),
    "jwt": (re.compile(r"\bey[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
            "secrets"),
    "private_key": (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
                    "secrets"),
    "credit_card_v2": (re.compile(r"\b4[0-9]{12}(?:[0-9]{3})?\b"),
                       "pci-data"),
}


@dataclass
class DataClass:
    """A classified data classification."""

    name: str          # e.g. pii, pci, secrets, public
    sensitivity: int   # 0 (public) .. 3 (restricted)


def classify_text(text: str) -> list[DataClass]:
    """Classify text by the sensitive data types it contains."""
    found: list[DataClass] = []
    for pattern_name, (pattern, classification) in _DATA_PATTERNS.items():
        if pattern.search(text):
            sens = {"personal-data": 2, "pci-data": 3, "secrets": 3}
            found.append(DataClass(classification, sens[classification]))
    return found


@dataclass
class DLPRule:
    """A DLP rule: match a data class on a channel with an action."""

    name: str
    data_class: str          # data class name to match
    channel: str            # email, web, removable, cloud, print
    action: str             # block, encrypt, warn, log

    def __post_init__(self) -> None:
        valid_actions = {"block", "encrypt", "warn", "log"}
        if self.action not in valid_actions:
            raise DLPError(f"unknown action: {self.action}")
        valid_channels = {"email", "web", "removable", "cloud", "print"}
        if self.channel not in valid_channels:
            raise DLPError(f"unknown channel: {self.channel}")


@dataclass
class DLPPolicy:
    """A DLP policy: a set of rules."""

    name: str
    rules: list[DLPRule] = field(default_factory=list)

    def add_rule(self, rule: DLPRule) -> None:
        self.rules.append(rule)


@dataclass
class PolicyVerdict:
    """Result of evaluating content against a DLP policy."""

    action: str            # block, encrypt, warn, log, none
    matched_rules: list[str] = field(default_factory=list)
    classifications: list[str] = field(default_factory=list)


class PolicyEngine:
    """Evaluates content against DLP policies."""

    def __init__(self, policies: list[DLPPolicy] | None = None) -> None:
        self.policies = list(policies or [])

    def add_policy(self, policy: DLPPolicy) -> None:
        self.policies.append(policy)

    def evaluate(self, text: str, channel: str) -> PolicyVerdict:
        """Evaluate content for a channel against all policies."""
        classifications = classify_text(text)
        matched_rules: list[str] = []
        best_action = "none"
        action_rank = {"none": -1, "log": 0, "warn": 1, "encrypt": 2,
                       "block": 3}
        for policy in self.policies:
            for rule in policy.rules:
                if rule.channel != channel:
                    continue
                if any(c.name == rule.data_class for c in classifications):
                    matched_rules.append(rule.name)
                    if action_rank[rule.action] > action_rank[best_action]:
                        best_action = rule.action
        return PolicyVerdict(best_action, matched_rules,
                             [c.name for c in classifications])


@dataclass
class ExfiltrationEvent:
    """A potential data-exfiltration event."""

    channel: str
    volume_bytes: int
    destination: str
    timestamp: float

    def is_suspicious(self, volume_threshold: int = 1_000_000) -> bool:
        return self.volume_bytes >= volume_threshold


@dataclass
class ExfiltrationDetector:
    """Detects exfiltration patterns across channels."""

    events: list[ExfiltrationEvent] = field(default_factory=list)
    volume_threshold: int = 1_000_000

    def observe(self, event: ExfiltrationEvent) -> None:
        self.events.append(event)

    def suspicious_events(self) -> list[ExfiltrationEvent]:
        return [e for e in self.events if e.is_suspicious(self.volume_threshold)]

    def total_exfiltrated(self) -> int:
        return sum(e.volume_bytes for e in self.suspicious_events())


@dataclass
class DLPIncident:
    """A DLP policy violation incident."""

    incident_id: str
    channel: str
    action: str
    content_preview: str
    severity: str = "medium"   # low, medium, high, critical
    status: str = "open"       # open, investigating, resolved


@dataclass
class DLPIncidentTracker:
    """Tracks and triages DLP incidents."""

    incidents: dict[str, DLPIncident] = field(default_factory=dict)
    _counter: int = field(default=0, init=False, repr=False)

    def report(self, channel: str, action: str,
               content_preview: str) -> DLPIncident:
        """Create an incident from a policy verdict."""
        severity = "high" if action == "block" else (
            "medium" if action == "encrypt" else "low")
        self._counter += 1
        incident = DLPIncident(
            f"DLP-{self._counter:04d}", channel, action,
            content_preview[:120], severity)
        self.incidents[incident.incident_id] = incident
        return incident

    def resolve(self, incident_id: str) -> None:
        if incident_id not in self.incidents:
            raise DLPError(f"unknown incident: {incident_id}")
        self.incidents[incident_id].status = "resolved"

    def open_incidents(self) -> list[DLPIncident]:
        return [i for i in self.incidents.values()
                if i.status != "resolved"]

    def report_from_verdict(self, verdict: PolicyVerdict,
                            channel: str, content_preview: str) -> DLPIncident | None:
        if verdict.action == "none":
            return None
        return self.report(channel, verdict.action, content_preview)
