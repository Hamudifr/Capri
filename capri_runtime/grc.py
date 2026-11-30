"""Governance, risk, and compliance (GRC) workflows (S79).

A dependency-free reference model of the GRC layer, encoded as tested
primitives (stdlib only) so it can be trained against offline.

Covers:
- Risk register: risk identification, scoring (likelihood × impact),
  treatment plans and owners
- Control testing: test executions against controls with results
- Audit calendar: evidence deadlines and SLA tracking
- Policy management: policy versions, review cycles, attestation
- Issue remediation: issue lifecycle, ownership, due dates
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "GRCError",
    "Risk",
    "RiskScore",
    "RiskRegister",
    "Treatment",
    "ControlTest",
    "TestResult",
    "ControlTesting",
    "AuditEvent",
    "AuditCalendar",
    "Policy",
    "PolicyRegistry",
    "Issue",
    "IssueTracker",
    "risk_score",
]


class GRCError(Exception):
    """Raised on invalid GRC inputs."""


LIKELIHOOD_LEVELS = ("low", "medium", "high", "very-high")
IMPACT_LEVELS = ("low", "medium", "high", "very-high")

_LEVEL_WEIGHT = {"low": 1, "medium": 2, "high": 3, "very-high": 4}


@dataclass
class RiskScore:
    """A computed risk score."""

    score: int
    level: str  # low, medium, high, critical

    @property
    def numeric(self) -> int:
        return self.score


def risk_score(likelihood: str, impact: str) -> RiskScore:
    """Score a risk as likelihood × impact (1..16)."""
    if likelihood not in _LEVEL_WEIGHT:
        raise GRCError(f"unknown likelihood: {likelihood}")
    if impact not in _LEVEL_WEIGHT:
        raise GRCError(f"unknown impact: {impact}")
    score = _LEVEL_WEIGHT[likelihood] * _LEVEL_WEIGHT[impact]
    if score >= 12:
        level = "critical"
    elif score >= 6:
        level = "high"
    elif score >= 3:
        level = "medium"
    else:
        level = "low"
    return RiskScore(score, level)


class Treatment:
    """Risk treatment options."""

    ACCEPT = "accept"
    MITIGATE = "mitigate"
    TRANSFER = "transfer"
    AVOID = "avoid"


@dataclass
class Risk:
    """A risk record in the register."""

    risk_id: str
    title: str
    likelihood: str
    impact: str
    treatment: str = Treatment.MITIGATE
    owner: str = ""
    status: str = "identified"  # identified, treated, closed

    def score(self) -> RiskScore:
        return risk_score(self.likelihood, self.impact)

    def update_treatment(self, treatment: str, owner: str) -> None:
        if treatment not in (Treatment.ACCEPT, Treatment.MITIGATE,
                             Treatment.TRANSFER, Treatment.AVOID):
            raise GRCError(f"unknown treatment: {treatment}")
        self.treatment = treatment
        self.owner = owner
        self.status = "treated"

    def close(self) -> None:
        self.status = "closed"


@dataclass
class RiskRegister:
    """A register of risks with scoring and reporting."""

    risks: dict[str, Risk] = field(default_factory=dict)

    def add(self, risk: Risk) -> None:
        self.risks[risk.risk_id] = risk

    def get(self, risk_id: str) -> Risk | None:
        return self.risks.get(risk_id)

    def highest(self) -> Risk | None:
        """The highest-scored open risk."""
        open_risks = [r for r in self.risks.values() if r.status != "closed"]
        if not open_risks:
            return None
        return max(open_risks, key=lambda r: r.score().score)

    def by_level(self, level: str) -> list[Risk]:
        return [r for r in self.risks.values() if r.score().level == level]

    def summary(self) -> dict[str, int]:
        return {
            "total": len(self.risks),
            "open": sum(1 for r in self.risks.values()
                        if r.status != "closed"),
            "critical": sum(1 for r in self.risks.values()
                            if r.score().level == "critical"),
        }


class TestResult:
    """Outcome of a control test."""

    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"
    NOT_TESTED = "not-tested"


@dataclass
class ControlTest:
    """A single control test execution."""

    control_id: str
    test_id: str
    result: str
    evidence: str = ""
    timestamp: float = 0.0


@dataclass
class ControlTesting:
    """Control testing over a period."""

    tests: list[ControlTest] = field(default_factory=list)

    def add(self, test: ControlTest) -> None:
        self.tests.append(test)

    def results_for(self, control_id: str) -> list[ControlTest]:
        return [t for t in self.tests if t.control_id == control_id]

    def coverage(self, control_ids: list[str]) -> float:
        """Fraction of the control set that has at least one test."""
        tested = {t.control_id for t in self.tests}
        if not control_ids:
            return 0.0
        covered = sum(1 for c in control_ids if c in tested)
        return covered / len(control_ids)

    def failing_controls(self) -> list[str]:
        """Controls whose most recent test failed."""
        latest: dict[str, ControlTest] = {}
        for test in self.tests:
            latest[test.control_id] = test  # later entries win
        return sorted(
            c for c, t in latest.items() if t.result == TestResult.FAIL)


@dataclass
class AuditEvent:
    """A scheduled audit event with an evidence deadline."""

    event_id: str
    title: str
    due: float
    status: str = "scheduled"  # scheduled, evidence-due, complete
    evidence: str = ""

    @property
    def evidence_due(self) -> bool:
        return self.status == "evidence-due" or (
            self.status == "scheduled" and not self.evidence)

    def submit(self, evidence: str) -> None:
        self.evidence = evidence
        self.status = "complete"


@dataclass
class AuditCalendar:
    """A calendar of audit events with SLA tracking."""

    events: dict[str, AuditEvent] = field(default_factory=dict)
    now: float = 0.0

    def add(self, event: AuditEvent) -> None:
        self.events[event.event_id] = event

    def overdue(self) -> list[AuditEvent]:
        """Events past their due date without evidence."""
        return [
            e for e in self.events.values()
            if e.status != "complete" and e.due < self.now
        ]

    def evidence_due_now(self) -> list[AuditEvent]:
        """Events whose due date is now and evidence is missing."""
        return [
            e for e in self.events.values()
            if e.status != "complete" and e.due == self.now
        ]

    def completion_rate(self) -> float:
        if not self.events:
            return 0.0
        done = sum(1 for e in self.events.values() if e.status == "complete")
        return done / len(self.events)


@dataclass
class Policy:
    """A governing policy with a review cycle."""

    policy_id: str
    title: str
    version: str = "1.0"
    review_cycle_days: int = 365
    last_review: float = 0.0
    status: str = "active"  # active, due-review, archived

    def days_since_review(self, now: float) -> int:
        return int(now - self.last_review)

    def review_status(self, now: float) -> str:
        if self.status == "archived":
            return "archived"
        if self.days_since_review(now) > self.review_cycle_days:
            return "due-review"
        return "active"


@dataclass
class PolicyRegistry:
    """A registry of policies with review tracking."""

    policies: dict[str, Policy] = field(default_factory=dict)

    def add(self, policy: Policy) -> None:
        self.policies[policy.policy_id] = policy

    def due_for_review(self, now: float) -> list[Policy]:
        return [
            p for p in self.policies.values()
            if p.review_status(now) == "due-review"
        ]

    def all_active(self, now: float) -> list[Policy]:
        return [
            p for p in self.policies.values()
            if p.review_status(now) == "active"
        ]


@dataclass
class Issue:
    """A remediation issue."""

    issue_id: str
    description: str
    severity: str
    owner: str = ""
    due: float = 0.0
    status: str = "open"  # open, in-progress, resolved, waived

    def resolve(self) -> None:
        self.status = "resolved"

    def waive(self) -> None:
        self.status = "waived"

    @property
    def open(self) -> bool:
        return self.status in ("open", "in-progress")


@dataclass
class IssueTracker:
    """A remediation issue tracker."""

    issues: dict[str, Issue] = field(default_factory=dict)

    def add(self, issue: Issue) -> None:
        self.issues[issue.issue_id] = issue

    def open_issues(self) -> list[Issue]:
        return [i for i in self.issues.values() if i.open]

    def overdue(self, now: float) -> list[Issue]:
        return [
            i for i in self.issues.values()
            if i.open and i.due and i.due < now
        ]

    def resolution_rate(self) -> float:
        if not self.issues:
            return 0.0
        resolved = sum(1 for i in self.issues.values()
                       if i.status in ("resolved", "waived"))
        return resolved / len(self.issues)
