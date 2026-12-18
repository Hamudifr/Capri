"""Secure SDLC (S111): phase gates, security review coverage, and
vulnerability exit criteria.

A dependency-free reference model of secure software development,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- SDLC phases: requirement, design, development, testing, release
- Phase gates: security checks required to pass each phase
- Security reviews: review records with findings and resolution
- Vulnerability exit criteria: vulnerabilities tracked to resolution
  before release
- Security debt: carried-over findings and their risk
- Release readiness: gating decision from gate and criteria state
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SDLCError",
    "SDLCPhase",
    "SecurityCheck",
    "PhaseGate",
    "SDLCProject",
    "ReviewFinding",
    "SecurityReview",
    "VulnerabilityRecord",
    "ReleaseReadiness",
    "evaluate_release",
]


class SDLCError(Exception):
    """Raised on invalid SDLC inputs."""


@dataclass
class SDLCPhase:
    """An SDLC phase."""

    name: str
    order: int

    def __post_init__(self) -> None:
        valid = {"requirement", "design", "development", "testing",
                 "release"}
        if self.name not in valid:
            raise SDLCError(f"unknown phase: {self.name}")


@dataclass
class SecurityCheck:
    """A security check required at a phase gate."""

    name: str
    phase: str
    required: bool = True

    def __post_init__(self) -> None:
        valid = {"requirement", "design", "development", "testing",
                 "release"}
        if self.phase not in valid:
            raise SDLCError(f"unknown phase: {self.phase}")


@dataclass
class PhaseGate:
    """A phase gate: the checks required to pass a phase."""

    phase: SDLCPhase
    checks: list[SecurityCheck] = field(default_factory=list)

    def add_check(self, check: SecurityCheck) -> None:
        self.checks.append(check)

    def passed(self, completed: set[str]) -> bool:
        """The gate passes if every required check is completed."""
        return all(c.name in completed
                   for c in self.checks if c.required)


@dataclass
class SDLCProject:
    """An SDLC project with phases, gates, reviews, and vulns."""

    name: str
    gates: list[PhaseGate] = field(default_factory=list)
    reviews: list[SecurityReview] = field(default_factory=list)
    vulnerabilities: list[VulnerabilityRecord] = field(default_factory=list)
    completed_checks: set[str] = field(default_factory=set)

    def add_gate(self, gate: PhaseGate) -> None:
        self.gates.append(gate)

    def complete_check(self, check_name: str) -> None:
        self.completed_checks.add(check_name)

    def gate_status(self, phase_name: str) -> bool:
        for gate in self.gates:
            if gate.phase.name == phase_name:
                return gate.passed(self.completed_checks)
        return False


@dataclass
class ReviewFinding:
    """A finding from a security review."""

    finding_id: str
    severity: str        # low, medium, high, critical
    description: str
    resolved: bool = False


@dataclass
class SecurityReview:
    """A security review record."""

    review_id: str
    phase: str
    findings: list[ReviewFinding] = field(default_factory=list)

    def add_finding(self, finding: ReviewFinding) -> None:
        self.findings.append(finding)

    @property
    def open_findings(self) -> list[ReviewFinding]:
        return [f for f in self.findings if not f.resolved]


@dataclass
class VulnerabilityRecord:
    """A vulnerability tracked against a project."""

    vuln_id: str
    severity: str
    status: str = "open"    # open, fixed, accepted, deferred
    phase_found: str = "development"

    def resolve(self, status: str = "fixed") -> None:
        if status not in ("fixed", "accepted", "deferred"):
            raise SDLCError(f"unknown status: {status}")
        self.status = status


@dataclass
class ReleaseReadiness:
    """A release-readiness evaluation."""

    ready: bool
    gates_passed: bool
    open_critical: int
    blocking_findings: list[str] = field(default_factory=list)


def evaluate_release(project: SDLCProject) -> ReleaseReadiness:
    """Evaluate release readiness from gates, findings, and vulns.

    Release is blocked by: any failed gate, any unresolved critical
    finding, or any open critical/high vulnerability.
    """
    gates_passed = all(
        project.gate_status(gate.phase.name)
        for gate in project.gates
        if gate.phase.order < 5)
    blocking: list[str] = []
    if not gates_passed:
        blocking.append("gate-failure")
    open_critical = 0
    for review in project.reviews:
        for finding in review.open_findings:
            if finding.severity == "critical":
                open_critical += 1
                blocking.append(f"critical-finding:{finding.finding_id}")
    for vuln in project.vulnerabilities:
        if vuln.status == "open" and vuln.severity in ("critical", "high"):
            open_critical += 1
            blocking.append(f"open-vuln:{vuln.vuln_id}")
    return ReleaseReadiness(
        not blocking, gates_passed, open_critical, blocking)
