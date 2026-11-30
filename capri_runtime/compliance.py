"""Compliance frameworks (S71): NIST 800-53 / ISO 27001 control
mapping and gap analysis.

A dependency-free reference model of the compliance layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Control catalog: control families with identifiers and descriptions
- Control implementation status (implemented / partially / missing)
- Framework mapping: mapping controls across frameworks (shared
  controls)
- Gap analysis: coverage ratios, gap lists, and remediation
  prioritization by risk
"""

from __future__ import annotations

from dataclasses import dataclass, field


class ComplianceError(ValueError):
    """Raised for invalid compliance inputs."""


# ---------------------------------------------------------------------------
# Control catalog
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Control:
    """One security control with a family, identifier, and status."""

    control_id: str
    family: str
    description: str
    status: str = "missing"  # "implemented" | "partial" | "missing"

    def __post_init__(self) -> None:
        if self.status not in ("implemented", "partial", "missing"):
            raise ComplianceError(f"invalid control status: {self.status!r}")

    @property
    def covered(self) -> bool:
        return self.status == "implemented"

    @property
    def coverage_weight(self) -> float:
        """Fractional coverage: implemented = 1.0, partial = 0.5,
        missing = 0.0."""
        if self.status == "implemented":
            return 1.0
        if self.status == "partial":
            return 0.5
        return 0.0


@dataclass
class ControlCatalog:
    """A catalog of controls for an organization."""

    controls: dict[str, Control] = field(default_factory=dict)

    def add(self, control: Control) -> None:
        self.controls[control.control_id] = control

    def coverage_ratio(self) -> float:
        """The overall coverage ratio (0..1) across all controls."""
        if not self.controls:
            return 0.0
        return sum(c.coverage_weight for c in self.controls.values()) / len(self.controls)

    def gaps(self) -> list[Control]:
        """Controls not fully implemented (the compliance gaps)."""
        return [c for c in self.controls.values() if not c.covered]

    def implemented(self) -> list[Control]:
        return [c for c in self.controls.values() if c.covered]


# ---------------------------------------------------------------------------
# Frameworks and mapping
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Framework:
    """A compliance framework with its control families."""

    name: str
    families: frozenset[str]


# Canonical framework catalogs (families only, simplified).
FRAMEWORKS: dict[str, Framework] = {
    "NIST-800-53": Framework("NIST-800-53", frozenset({
        "AC", "AU", "IA", "SC", "SI", "RA", "PE", "PS",
    })),
    "ISO-27001": Framework("ISO-27001", frozenset({
        "A.5", "A.6", "A.7", "A.8", "A.9", "A.12", "A.13", "A.18",
    })),
    "SOC2": Framework("SOC2", frozenset({
        "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7", "CC8",
    })),
}


@dataclass
class FrameworkMap:
    """Maps controls across frameworks (shared-control relationships)."""

    mappings: dict[tuple[str, str], str] = field(default_factory=dict)  # (source_id, framework) -> target control id

    def add_mapping(self, source_id: str, framework: str,
                    target_id: str) -> None:
        self.mappings[(source_id, framework)] = target_id

    def map(self, source_id: str, framework: str) -> str | None:
        """The target-framework control id for a source control, or
        None if unmapped."""
        return self.mappings.get((source_id, framework))


# ---------------------------------------------------------------------------
# Gap analysis and remediation
# ---------------------------------------------------------------------------

@dataclass
class GapReport:
    """The result of a compliance gap analysis."""

    catalog: ControlCatalog
    framework: str

    def coverage_ratio(self) -> float:
        return self.catalog.coverage_ratio()

    def gap_ids(self) -> list[str]:
        return [c.control_id for c in self.catalog.gaps()]

    def prioritized_gaps(self) -> list[Control]:
        """Gaps prioritized: missing before partial, then by family."""
        gaps = self.catalog.gaps()
        rank = {"missing": 0, "partial": 1}
        return sorted(gaps, key=lambda c: (rank[c.status], c.control_id))

    def status(self) -> str:
        """Compliance verdict from coverage ratio."""
        ratio = self.coverage_ratio()
        if ratio >= 0.95:
            return "compliant"
        if ratio >= 0.8:
            return "substantially_compliant"
        if ratio >= 0.6:
            return "partial"
        return "non_compliant"


def analyze_gaps(catalog: ControlCatalog, framework: str) -> GapReport:
    """Run a gap analysis for a framework."""
    if framework not in FRAMEWORKS:
        raise ComplianceError(f"unknown framework: {framework!r}")
    return GapReport(catalog, framework)


def coverage_by_family(catalog: ControlCatalog) -> dict[str, float]:
    """Per-family coverage ratios."""
    by_family: dict[str, list[Control]] = {}
    for control in catalog.controls.values():
        by_family.setdefault(control.family, []).append(control)
    return {
        family: (sum(c.coverage_weight for c in controls) / len(controls))
        for family, controls in by_family.items()
    }
