"""Incident response and digital forensics (S44).

A dependency-free reference model of the response layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Incident severity levels with response SLAs (P1–P4)
- The incident lifecycle state machine (detected -> triaged -> contained ->
  eradicated -> recovered -> closed -> lessons learned)
- Response playbooks (per incident type: data breach, phishing, intrusion,
  DDoS, insider threat)
- Forensic timelines with hash-chained evidence (tamper-evident)
- Containment actions that compose with S40 (quarantine, block, revoke)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


class IncidentError(ValueError):
    """Raised for invalid incident structures or transitions."""


# ---------------------------------------------------------------------------
# Severity and SLAs
# ---------------------------------------------------------------------------

INCIDENT_SEVERITIES: dict[str, dict[str, float]] = {
    "P1": {"description": "critical — active data loss or outage", "sla_hours": 1.0},
    "P2": {"description": "high — significant impact", "sla_hours": 4.0},
    "P3": {"description": "medium — limited impact", "sla_hours": 24.0},
    "P4": {"description": "low — minimal impact", "sla_hours": 72.0},
}


def severity_sla(severity: str) -> float:
    """The response SLA in hours for a severity level."""
    try:
        return INCIDENT_SEVERITIES[severity]["sla_hours"]
    except KeyError:
        raise IncidentError(f"unknown severity: {severity!r}") from None


def severity_rank(severity: str) -> int:
    """Numeric rank of a severity (P1 = 0, highest urgency)."""
    if severity not in INCIDENT_SEVERITIES:
        raise IncidentError(f"unknown severity: {severity!r}")
    return list(INCIDENT_SEVERITIES).index(severity)


# ---------------------------------------------------------------------------
# Incident lifecycle
# ---------------------------------------------------------------------------

INCIDENT_STATES: tuple[str, ...] = (
    "NEW", "TRIAGED", "CONTAINED", "ERADICATED", "RECOVERED", "CLOSED",
    "LESSONS_LEARNED",
)

_INCIDENT_TRANSITIONS: dict[str, frozenset[str]] = {
    "NEW": frozenset({"TRIAGED", "CLOSED"}),
    "TRIAGED": frozenset({"CONTAINED", "CLOSED"}),
    "CONTAINED": frozenset({"ERADICATED"}),
    "ERADICATED": frozenset({"RECOVERED"}),
    "RECOVERED": frozenset({"CLOSED"}),
    "CLOSED": frozenset({"LESSONS_LEARNED"}),
    "LESSONS_LEARNED": frozenset(),
}


def incident_transition(current: str, next_state: str) -> bool:
    """True if ``current -> next_state`` is a legal incident transition."""
    if current not in INCIDENT_STATES:
        raise IncidentError(f"unknown incident state: {current!r}")
    if next_state not in INCIDENT_STATES:
        raise IncidentError(f"unknown incident state: {next_state!r}")
    return next_state in _INCIDENT_TRANSITIONS[current]


@dataclass
class Incident:
    """A security incident with severity and lifecycle state."""

    id: str
    title: str
    severity: str
    state: str = "NEW"
    created_at: float = 0.0
    updated_at: float = 0.0
    notes: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.severity not in INCIDENT_SEVERITIES:
            raise IncidentError(f"unknown severity: {self.severity!r}")
        if self.state not in INCIDENT_STATES:
            raise IncidentError(f"unknown incident state: {self.state!r}")

    def advance(self, next_state: str, at: float) -> None:
        """Move to the next lifecycle state, if legal."""
        if not incident_transition(self.state, next_state):
            raise IncidentError(f"illegal transition {self.state} -> {next_state}")
        self.state = next_state
        self.updated_at = at

    def add_note(self, note: str) -> None:
        self.notes.append(note)

    @property
    def sla_hours(self) -> float:
        return severity_sla(self.severity)


# ---------------------------------------------------------------------------
# Response playbooks
# ---------------------------------------------------------------------------

PLAYBOOKS: dict[str, list[str]] = {
    "data_breach": [
        "confirm scope and affected data",
        "contain the breach (isolate systems, revoke access)",
        "preserve forensic evidence",
        "notify affected parties and regulators",
        "eradicate the root cause",
        "recover and monitor for recurrence",
    ],
    "phishing": [
        "identify the phishing message and recipients",
        "block the sender and malicious links",
        "reset credentials of affected users",
        "scan for follow-on compromise",
        "recover and educate",
    ],
    "intrusion": [
        "isolate compromised hosts",
        "collect and preserve evidence",
        "identify attacker persistence",
        "eradicate malware and backdoors",
        "rebuild from clean images",
    ],
    "ddos": [
        "verify the attack and its vector",
        "absorb traffic at the edge",
        "block malicious sources",
        "restore normal service",
    ],
    "insider_threat": [
        "preserve evidence without alerting the subject",
        "revoke access immediately",
        "contain and interview",
        "eradicate and review access controls",
    ],
}


def playbook_for(incident_type: str) -> list[str]:
    """The ordered response steps for an incident type."""
    try:
        return list(PLAYBOOKS[incident_type])
    except KeyError:
        raise IncidentError(f"no playbook for incident type: {incident_type!r}") from None


# ---------------------------------------------------------------------------
# Forensic timelines (hash-chained, tamper-evident)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ForensicEvent:
    """A forensic timeline event with a hash link to the previous event."""

    timestamp: float
    actor: str
    action: str
    detail: str = ""
    previous_hash: str = ""

    @property
    def event_hash(self) -> str:
        payload = f"{self.timestamp}|{self.actor}|{self.action}|{self.detail}|{self.previous_hash}"
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass
class ForensicTimeline:
    """An append-only, hash-chained forensic timeline.

    Each event's hash incorporates the previous event's hash, so any
    modification or deletion of an earlier event breaks the chain
    (detectable tampering).
    """

    events: list[ForensicEvent] = field(default_factory=list)

    def append(self, timestamp: float, actor: str, action: str, detail: str = "") -> ForensicEvent:
        """Append an event, linking it to the previous event's hash."""
        previous_hash = self.events[-1].event_hash if self.events else ""
        event = ForensicEvent(timestamp, actor, action, detail, previous_hash)
        self.events.append(event)
        return event

    def chain_valid(self) -> bool:
        """True if the hash chain is intact (no tampering)."""
        previous = ""
        for event in self.events:
            if event.previous_hash != previous:
                return False
            if event.event_hash != hashlib.sha256(
                f"{event.timestamp}|{event.actor}|{event.action}|{event.detail}|{event.previous_hash}".encode()
            ).hexdigest():
                return False
            previous = event.event_hash
        return True

    def find_events(self, actor: str | None = None, action: str | None = None) -> list[ForensicEvent]:
        """Filter events by actor and/or action."""
        return [
            e for e in self.events
            if (actor is None or e.actor == actor)
            and (action is None or e.action == action)
        ]


# ---------------------------------------------------------------------------
# Containment actions
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ContainmentAction:
    """A containment action taken against a threat."""

    kind: str  # quarantine_host | revoke_tokens | block_ip | isolate_network
    target: str
    reason: str = ""


@dataclass
class ContainmentLog:
    """The ordered record of containment actions taken during response."""

    actions: list[ContainmentAction] = field(default_factory=list)

    def record(self, action: ContainmentAction) -> None:
        self.actions.append(action)

    def applied_kinds(self) -> set[str]:
        return {a.kind for a in self.actions}

    def has_action(self, kind: str, target: str | None = None) -> bool:
        return any(
            a.kind == kind and (target is None or a.target == target)
            for a in self.actions
        )
