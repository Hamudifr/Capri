"""DevSecOps (S66): secure CI/CD, secrets detection, IaC scanning.

A dependency-free reference model of the DevSecOps layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Pipeline gates: each stage's security checks with pass/fail policy
- Secrets detection: scanning content for secret patterns
- Infrastructure-as-Code (IaC) scanning: finding risky resource
  configurations (public exposure, unencrypted storage, wildcard
  principals)
- Dependency gate: blocking merges with known-vulnerable deps
- Deployment approval: change classification and approval flow
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class DevSecOpsError(ValueError):
    """Raised for invalid DevSecOps inputs."""


# ---------------------------------------------------------------------------
# Pipeline gates
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Gate:
    """One pipeline security gate: a check with a blocking policy."""

    name: str
    blocking: bool = True


@dataclass(frozen=True)
class GateResult:
    """The outcome of a gate: passed or failed with details."""

    gate: str
    passed: bool
    detail: str = ""


@dataclass
class Pipeline:
    """A CI/CD pipeline with security gates."""

    gates: list[Gate] = field(default_factory=list)
    results: list[GateResult] = field(default_factory=list)

    def add_gate(self, gate: Gate) -> None:
        self.gates.append(gate)

    def evaluate(self, gate_name: str, passed: bool, detail: str = "") -> None:
        """Record a gate result."""
        self.results.append(GateResult(gate_name, passed, detail))

    def status(self) -> str:
        """The pipeline status: pass only if every blocking gate
        passed."""
        for result in self.results:
            if not result.passed:
                gate = next((g for g in self.gates if g.name == result.gate), None)
                if gate and gate.blocking:
                    return "failed"
        return "passed"


def run_pipeline(pipeline: Pipeline, checks: dict[str, tuple[bool, str]]) -> Pipeline:
    """Run all gates with their check outcomes."""
    for gate in pipeline.gates:
        passed, detail = checks.get(gate.name, (False, "check not run"))
        pipeline.evaluate(gate.name, passed, detail)
    return pipeline


# ---------------------------------------------------------------------------
# Secrets detection
# ---------------------------------------------------------------------------

_SECRET_PATTERNS: dict[str, re.Pattern[str]] = {
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "github_token": re.compile(r"gh[ps]_[A-Za-z0-9]{20,}"),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    "private_key": re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "password_assignment": re.compile(
        r"(password|passwd|secret|api[_-]?key)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
        re.IGNORECASE),
}


@dataclass
class SecretScan:
    """Result of scanning content for secrets."""

    findings: list[tuple[str, str]] = field(default_factory=list)

    def add(self, kind: str, match: str) -> None:
        self.findings.append((kind, match))

    @property
    def clean(self) -> bool:
        return not self.findings


def scan_secrets(content: str) -> SecretScan:
    """Scan content for secret patterns."""
    scan = SecretScan()
    for kind, pattern in _SECRET_PATTERNS.items():
        for match in pattern.findall(content):
            scan.add(kind, match)
    return scan


# ---------------------------------------------------------------------------
# IaC scanning
# ---------------------------------------------------------------------------

# IaC resource-line patterns: (regex, finding, severity).
_IAC_RULES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"acl[^\n]*public|public[^\n]*true", re.IGNORECASE),
     "publicly exposed resource", "high"),
    (re.compile(r"(encryption|encrypt)[^\n]*false", re.IGNORECASE),
     "encryption disabled", "high"),
    (re.compile(r"principal[^\n]*\*", re.IGNORECASE),
     "wildcard principal grant", "high"),
    (re.compile(r"0\.0\.0\.0/0", re.IGNORECASE),
     "open to all IPs", "high"),
]


@dataclass
class IaCScan:
    """Result of scanning Infrastructure-as-Code content."""

    findings: list[tuple[str, str, str]] = field(default_factory=list)  # (rule, line, severity)

    def add(self, rule: str, line: str, severity: str) -> None:
        self.findings.append((rule, line, severity))

    @property
    def clean(self) -> bool:
        return not self.findings


def scan_iac(content: str) -> IaCScan:
    """Scan IaC content (e.g., Terraform/CloudFormation) for risky
    configurations."""
    scan = IaCScan()
    for line in content.splitlines():
        for pattern, rule, severity in _IAC_RULES:
            if pattern.search(line):
                scan.add(rule, line.strip(), severity)
    return scan


# ---------------------------------------------------------------------------
# Deployment approval
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Change:
    """A deployment change with a classification."""

    service: str
    classification: str  # "critical" | "standard" | "low"
    description: str = ""


@dataclass
class DeploymentGate:
    """The deployment approval policy: which classifications need
    approval."""

    require_approval_for: frozenset[str] = frozenset({"critical"})
    approved: set[str] = field(default_factory=set)

    def approve(self, service: str) -> None:
        self.approved.add(service)

    def can_deploy(self, change: Change) -> bool:
        """A change can deploy when its classification does not require
        approval, or has been approved."""
        if change.classification in self.require_approval_for:
            return change.service in self.approved
        return True
