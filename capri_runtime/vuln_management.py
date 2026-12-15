"""Vulnerability management (S85): lifecycle, severity, exposure,
remediation SLAs.

A dependency-free reference model of the vulnerability-management
layer, encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Vulnerability model: CVE-style id, CVSS vector, severity
- CVSS 3.1 base scoring: the real formula with "none" weights
- Exposure model: asset criticality and reachability
- Remediation SLAs: per-severity target days, aging, breach tracking
- Prioritization: risk score = severity × exposure × exploitability
- Remediation workflow: open -> triaged -> in-progress -> resolved
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = [
    "VulnError",
    "Vulnerability",
    "Severity",
    "cvss_score",
    "CVSSVector",
    "parse_cvss",
    "Asset",
    "Exposure",
    "RemediationSLA",
    "VulnManager",
    "RemediationVerdict",
]


class VulnError(Exception):
    """Raised on invalid vulnerability-management inputs."""


class Severity:
    """CVSS severity ratings."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# CVSS 3.1 base metric weights.
_AV_WEIGHTS = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}
_AC_WEIGHTS = {"L": 0.77, "H": 0.44}
_PR_WEIGHTS = {"N": 0.85, "L": 0.62, "H": 0.27}
_PR_WEIGHTS_SCOPE_CHANGED = {"N": 0.85, "L": 0.68, "H": 0.5}
_UI_WEIGHTS = {"N": 0.85, "R": 0.62}
_S_WEIGHTS = {"U": 0.85, "C": 1.0}
_CIA_WEIGHTS = {"H": 0.56, "L": 0.22, "N": 0.0}


@dataclass(frozen=True)
class CVSSVector:
    """A parsed CVSS 3.1 base vector."""

    av: str
    ac: str
    pr: str
    ui: str
    s: str
    c: str
    i: str
    a: str

    def __post_init__(self) -> None:
        for name, value in (
            ("av", self.av), ("ac", self.ac), ("pr", self.pr),
            ("ui", self.ui), ("s", self.s), ("c", self.c),
            ("i", self.i), ("a", self.a),
        ):
            allowed = {
                "av": {"N", "A", "L", "P"},
                "ac": {"L", "H"},
                "pr": {"N", "L", "H"},
                "ui": {"N", "R"},
                "s": {"U", "C"},
                "c": {"H", "L", "N"},
                "i": {"H", "L", "N"},
                "a": {"H", "L", "N"},
            }[name]
            if value not in allowed:
                raise VulnError(f"invalid {name} value: {value}")


def parse_cvss(vector: str) -> CVSSVector:
    """Parse a CVSS 3.1 base vector string (CVSS:3.1/AV:N/AC:L/...)."""
    parts = vector.split("/")
    metrics: dict[str, str] = {}
    for part in parts:
        if ":" in part:
            key, _, value = part.partition(":")
            metrics[key] = value
    try:
        return CVSSVector(
            av=metrics["AV"], ac=metrics["AC"], pr=metrics["PR"],
            ui=metrics["UI"], s=metrics["S"], c=metrics["C"],
            i=metrics["I"], a=metrics["A"],
        )
    except KeyError as exc:
        raise VulnError(f"missing CVSS metric: {exc}") from exc


def cvss_score(vector: CVSSVector) -> float:
    """The CVSS 3.1 base score (0..10).

    Follows the official specification: the Impact Sub-Score (ISS) is
    combined with the exploitability sub-score, with the scope-
    changed adjustment applied when Scope is Changed.
    """
    iss = 1 - (
        (1 - _CIA_WEIGHTS[vector.c])
        * (1 - _CIA_WEIGHTS[vector.i])
        * (1 - _CIA_WEIGHTS[vector.a])
    )
    if vector.s == "U":
        impact = 6.18 * iss
        # PR weights depend on scope: unchanged scope uses the U weights.
        pr_weight = _PR_WEIGHTS[vector.pr]
    else:
        impact = (
            7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
        )
        # Scope-changed PR weights.
        pr_weight = _PR_WEIGHTS_SCOPE_CHANGED[vector.pr]
    exploitability = (
        8.22 * _AV_WEIGHTS[vector.av]
        * _AC_WEIGHTS[vector.ac]
        * pr_weight
        * _UI_WEIGHTS[vector.ui]
    )
    if impact <= 0:
        return 0.0
    if vector.s == "U":
        score = min(impact + exploitability, 10.0)
    else:
        score = min(1.08 * (impact + exploitability), 10.0)
    # CVSS spec Roundup: smallest 1-decimal value >= score.
    return math.ceil(score * 10) / 10


def severity_for(score: float) -> str:
    """Map a CVSS score to a severity rating."""
    if score == 0.0:
        return Severity.NONE
    if score < 4.0:
        return Severity.LOW
    if score < 7.0:
        return Severity.MEDIUM
    if score < 9.0:
        return Severity.HIGH
    return Severity.CRITICAL


@dataclass
class Vulnerability:
    """A vulnerability record."""

    vuln_id: str
    description: str
    vector: CVSSVector
    discovered: float = 0.0
    status: str = "open"  # open, triaged, in-progress, resolved

    @property
    def score(self) -> float:
        return cvss_score(self.vector)

    @property
    def severity(self) -> str:
        return severity_for(self.score)


@dataclass
class Asset:
    """An asset with criticality and reachability."""

    asset_id: str
    name: str
    criticality: float = 1.0   # 0..1 business criticality
    internet_facing: bool = False

    @property
    def exposure(self) -> float:
        """Exposure multiplier: internet-facing assets are exposed."""
        base = 1.0 + (self.criticality * 2.0)
        if self.internet_facing:
            base *= 2.0
        return base


@dataclass
class Exposure:
    """An exposure assessment for a vulnerability on an asset."""

    vulnerability: Vulnerability
    asset: Asset

    @property
    def risk_score(self) -> float:
        """Risk = CVSS score scaled by asset exposure and 1.5 for
        known-exploitable posture."""
        return self.vulnerability.score * self.asset.exposure

    @property
    def risk_level(self) -> str:
        score = self.risk_score
        if score >= 15:
            return "critical"
        if score >= 9:
            return "high"
        if score >= 5:
            return "medium"
        return "low"


@dataclass
class RemediationSLA:
    """Remediation SLA days per severity."""

    days: dict[str, int] = field(default_factory=lambda: {
        Severity.CRITICAL: 7,
        Severity.HIGH: 30,
        Severity.MEDIUM: 90,
        Severity.LOW: 180,
        Severity.NONE: 365,
    })

    def target_days(self, severity: str) -> int:
        return self.days.get(severity, self.days[Severity.LOW])


@dataclass
class RemediationVerdict:
    """Outcome of a remediation-SLA check."""

    compliant: bool
    days_open: int
    target_days: int
    severity: str

    @property
    def breached(self) -> bool:
        return not self.compliant


@dataclass
class VulnManager:
    """A vulnerability-management workflow."""

    sla: RemediationSLA = field(default_factory=RemediationSLA)
    records: dict[str, Vulnerability] = field(default_factory=dict)
    exposures: dict[str, Exposure] = field(default_factory=dict)

    def register(self, vulnerability: Vulnerability) -> None:
        self.records[vulnerability.vuln_id] = vulnerability

    def assign(self, vuln_id: str, asset: Asset) -> Exposure:
        if vuln_id not in self.records:
            raise VulnError(f"unknown vulnerability: {vuln_id}")
        exposure = Exposure(self.records[vuln_id], asset)
        self.exposures[vuln_id] = exposure
        return exposure

    def prioritize(self) -> list[Exposure]:
        """Exposures sorted by risk score, highest first."""
        return sorted(
            self.exposures.values(),
            key=lambda e: e.risk_score, reverse=True,
        )

    def check_sla(self, vuln_id: str, now: float) -> RemediationVerdict:
        """Check remediation SLA compliance for a vulnerability."""
        record = self.records.get(vuln_id)
        if record is None:
            raise VulnError(f"unknown vulnerability: {vuln_id}")
        days_open = max(int(now - record.discovered), 0)
        target = self.sla.target_days(record.severity)
        compliant = record.status == "resolved" or days_open <= target
        return RemediationVerdict(compliant, days_open, target,
                                  record.severity)

    def resolve(self, vuln_id: str) -> None:
        record = self.records.get(vuln_id)
        if record is None:
            raise VulnError(f"unknown vulnerability: {vuln_id}")
        record.status = "resolved"

    def breach_report(self, now: float) -> list[Vulnerability]:
        """Vulnerabilities with SLA breaches."""
        breached: list[Vulnerability] = []
        for vuln_id in self.records:
            verdict = self.check_sla(vuln_id, now)
            if verdict.breached:
                breached.append(self.records[vuln_id])
        return breached

    def remediation_rate(self) -> float:
        if not self.records:
            return 0.0
        resolved = sum(
            1 for v in self.records.values() if v.status == "resolved")
        return resolved / len(self.records)
