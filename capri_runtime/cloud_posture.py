"""Cloud posture management (S118): baseline drift, misconfiguration
detection, and posture scoring across cloud resources.

A dependency-free reference model of the CSPM layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Cloud resources: named resources with configuration state
- Baselines: the expected secure configuration per resource
- Configuration drift: comparison of live config against baseline
- Findings: drifted or misconfigured resources with severity
- Posture scoring: aggregate posture across resources
- Drift suppression: exceptions and accepted risks
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "CloudPostureError",
    "CloudResource",
    "Baseline",
    "DriftFinding",
    "PostureFinding",
    "evaluate_resource",
    "PostureScore",
    "CloudPostureManager",
    "apply_exception",
]


class CloudPostureError(Exception):
    """Raised on invalid cloud-posture inputs."""


@dataclass
class CloudResource:
    """A cloud resource with its live configuration."""

    name: str
    kind: str = "bucket"        # bucket, vm, db, function
    config: dict[str, object] = field(default_factory=dict)


@dataclass
class Baseline:
    """The expected secure configuration for a resource kind."""

    kind: str
    required: dict[str, object] = field(default_factory=dict)
    forbidden: dict[str, object] = field(default_factory=dict)

    def evaluate(self, resource: CloudResource) -> list[str]:
        """Return the list of drift descriptions for a resource."""
        drifts: list[str] = []
        for key, expected in self.required.items():
            if resource.config.get(key) != expected:
                drifts.append(f"required:{key}={resource.config.get(key)}"
                              f"!={expected}")
        for key, forbidden in self.forbidden.items():
            if resource.config.get(key) == forbidden:
                drifts.append(f"forbidden:{key}={forbidden}")
        return drifts


@dataclass
class DriftFinding:
    """A drift finding for a single resource."""

    resource: str
    kind: str
    drifts: list[str]
    severity: str = "medium"


@dataclass
class PostureFinding:
    """A posture finding (drifted resource)."""

    resource: str
    kind: str
    drifts: list[str]
    severity: str


def evaluate_resource(resource: CloudResource,
                      baseline: Baseline) -> PostureFinding | None:
    """Evaluate a resource against a baseline.

    Returns a finding when drifted, None when compliant.
    """
    drifts = baseline.evaluate(resource)
    if not drifts:
        return None
    severity = "high" if any(d.startswith("forbidden:")
                             for d in drifts) else "medium"
    return PostureFinding(resource.name, resource.kind, drifts, severity)


@dataclass
class PostureScore:
    """An aggregate posture score."""

    score: float
    level: str
    compliant: int
    drifted: int
    findings: list[PostureFinding] = field(default_factory=list)


@dataclass
class CloudPostureManager:
    """Manages cloud posture across resources and baselines."""

    resources: dict[str, CloudResource] = field(default_factory=dict)
    baselines: dict[str, Baseline] = field(default_factory=dict)
    exceptions: set[str] = field(default_factory=set)

    def add_resource(self, resource: CloudResource) -> None:
        self.resources[resource.name] = resource

    def add_baseline(self, baseline: Baseline) -> None:
        self.baselines[baseline.kind] = baseline

    def check(self, resource_name: str) -> PostureFinding | None:
        resource = self.resources[resource_name]
        baseline = self.baselines.get(resource.kind)
        if baseline is None or resource_name in self.exceptions:
            return None
        return evaluate_resource(resource, baseline)

    def evaluate(self) -> PostureScore:
        """Evaluate all resources and produce an aggregate score."""
        findings: list[PostureFinding] = []
        for name in self.resources:
            finding = self.check(name)
            if finding is not None:
                findings.append(finding)
        total = len(self.resources)
        drifted = len(findings)
        compliant = total - drifted
        # High-severity findings weigh double.
        penalty = sum(30.0 if f.severity == "high" else 25.0
                      for f in findings)
        score = 100.0 - min(penalty, 100.0)
        if total == 0:
            score = 100.0
        if score >= 80:
            level = "healthy"
        elif score >= 60:
            level = "at-risk"
        elif score >= 40:
            level = "poor"
        else:
            level = "critical"
        return PostureScore(score, level, compliant, drifted, findings)


def apply_exception(manager: CloudPostureManager,
                    resource_name: str) -> None:
    """Suppress posture findings for a resource (accepted risk)."""
    manager.exceptions.add(resource_name)
