"""Cyber deception (S130): honeypots, honeytokens, and deception
grid modeling.

A dependency-free reference model of the deception layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Decoy assets: honeypots and honeytokens with sensitivity levels
- Interaction tracking: per-asset interaction counts and sources
- Honeytoken checks: detecting honeytoken usage (leak indicator)
- Decoy exposure: which decoys have been touched
- Deception coverage: coverage of network zones by decoys
- Deception efficacy: detection scoring from interactions
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "DeceptionSecurityError",
    "DecoyAsset",
    "DeceptionGrid",
    "Interaction",
    "HoneytokenVerdict",
    "check_honeytoken",
    "DecoyExposure",
    "exposure_report",
    "DeceptionCoverage",
    "coverage_report",
    "DeceptionEfficacy",
    "score_deception",
]


class DeceptionSecurityError(Exception):
    """Raised on invalid deception-security inputs."""


@dataclass
class DecoyAsset:
    """A decoy asset (honeypot or honeytoken)."""

    name: str
    kind: str = "honeypot"     # honeypot, honeytoken
    zone: str = "default"
    sensitivity: str = "low"   # low, medium, high

    def __post_init__(self) -> None:
        if self.kind not in ("honeypot", "honeytoken"):
            raise DeceptionSecurityError(f"unknown kind: {self.kind}")
        if self.sensitivity not in ("low", "medium", "high"):
            raise DeceptionSecurityError(
                f"unknown sensitivity: {self.sensitivity}")


@dataclass
class DeceptionGrid:
    """A grid of decoy assets with interaction records."""

    assets: dict[str, DecoyAsset] = field(default_factory=dict)
    interactions: list["Interaction"] = field(default_factory=list)

    def add(self, asset: DecoyAsset) -> None:
        self.assets[asset.name] = asset

    def record(self, interaction: "Interaction") -> None:
        self.interactions.append(interaction)


@dataclass
class Interaction:
    """A recorded interaction with a decoy asset."""

    timestamp: float
    asset: str
    source: str
    kind: str = "access"       # access, use, credential-use


@dataclass
class HoneytokenVerdict:
    """Result of a honeytoken check."""

    triggered: bool
    reason: str


def check_honeytoken(asset: DecoyAsset,
                     used_tokens: frozenset[str]) -> HoneytokenVerdict:
    """Check whether a honeytoken has been used."""
    if asset.kind != "honeytoken":
        return HoneytokenVerdict(False, "not-a-honeytoken")
    if asset.name in used_tokens:
        return HoneytokenVerdict(True, "honeytoken-used")
    return HoneytokenVerdict(False, "honeytoken-unused")


@dataclass
class DecoyExposure:
    """Exposure report for a decoy asset."""

    asset: str
    interaction_count: int
    sources: list[str]


def exposure_report(grid: DeceptionGrid) -> list[DecoyExposure]:
    """Report interaction exposure per decoy asset."""
    by_asset: dict[str, list[Interaction]] = {}
    for interaction in grid.interactions:
        by_asset.setdefault(interaction.asset, []).append(interaction)
    report: list[DecoyExposure] = []
    for name, interactions in by_asset.items():
        sources = sorted({i.source for i in interactions})
        report.append(DecoyExposure(name, len(interactions), sources))
    return report


@dataclass
class DeceptionCoverage:
    """Coverage report: zones covered by decoys."""

    covered_zones: set[str]
    uncovered_zones: set[str]
    decoy_count: int


def coverage_report(grid: DeceptionGrid,
                    zones: frozenset[str]) -> DeceptionCoverage:
    """Report which zones have decoy coverage."""
    covered = {a.zone for a in grid.assets.values()}
    return DeceptionCoverage(covered, zones - covered, len(grid.assets))


@dataclass
class DeceptionEfficacy:
    """A deception-efficacy assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_deception(grid: DeceptionGrid,
                    zones: frozenset[str] = frozenset()) -> DeceptionEfficacy:
    """Score deception efficacy from interactions and coverage."""
    score = 0.0
    factors: list[str] = []
    touched = exposure_report(grid)
    if touched:
        score += min(sum(e.interaction_count for e in touched) * 10.0, 60.0)
        factors.append("decoy-interactions")
    if zones:
        coverage = coverage_report(grid, zones)
        if coverage.uncovered_zones:
            score += 20.0
            factors.append("uncovered-zones")
        else:
            factors.append("full-coverage")
    score = min(score, 100.0)
    if score >= 70:
        level = "excellent"
    elif score >= 40:
        level = "effective"
    elif score >= 20:
        level = "developing"
    else:
        level = "minimal"
    return DeceptionEfficacy(score, level, factors)
