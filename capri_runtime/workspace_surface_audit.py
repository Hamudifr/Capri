"""Workspace surface audit core (S362).

Deterministic, stdlib-only model of ECC's workspace-surface-audit skill: a
read-only audit answering "what can this workspace and machine actually do right
now, and what should we add or enable next?". The skill inspects files and
settings; the adoptable deterministic core is the **classification and
recommendation machinery**:

* ``Surface`` / ``SurfaceInventory`` - a structured inventory of repo, env,
  MCP, plugin, and connector surfaces;
* ``classify_availability`` - separates each surface into available-now /
  primitive-only / missing (the skill's three-way separation);
* ``GAP_SHAPES`` / ``classify_gap`` - maps a gap type to the preferred ECC-native
  shape (skill / hook / agent / mcp / setup);
* ``recommend`` - ranks recommendations by impact, capping at the skill's
  "at most 1-2 highest-value ideas per category";
* ``audit_report`` - composes the five-section output (current surface, parity,
  primitive-only gaps, missing integrations, top next moves).

The actual file/settings inspection is modeled as supplied inventory data, so
the audit is fully deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

__all__ = [
    "AVAILABLE",
    "PRIMITIVE_ONLY",
    "MISSING",
    "Surface",
    "SurfaceInventory",
    "classify_availability",
    "GAP_SHAPES",
    "classify_gap",
    "Recommendation",
    "recommend",
    "audit_report",
    "env_key_names",
]

AVAILABLE = "available"
PRIMITIVE_ONLY = "primitive_only"
MISSING = "missing"

# Gap type -> preferred ECC-native shape (the skill's decision table).
GAP_SHAPES = {
    "operator_workflow": "skill",
    "enforcement": "hook",
    "delegated_role": "agent",
    "external_bridge": "mcp",
    "bootstrap": "setup",
}

# Env key-name patterns that imply an env-backed service (names only, never
# values - the skill's non-negotiable rule).
_ENV_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")


@dataclass(frozen=True)
class Surface:
    """One audited surface (repo, env, MCP, plugin, or connector)."""

    kind: str  # repo / env / mcp / plugin / connector
    name: str
    availability: str  # AVAILABLE / PRIMITIVE_ONLY / MISSING
    detail: str = ""


@dataclass
class SurfaceInventory:
    """A structured inventory of audited surfaces."""

    surfaces: List[Surface] = field(default_factory=list)

    def add(self, surface: Surface) -> Surface:
        self.surfaces.append(surface)
        return surface

    def by_kind(self, kind: str) -> List[Surface]:
        return [s for s in self.surfaces if s.kind == kind]

    def by_availability(self, availability: str) -> List[Surface]:
        return [s for s in self.surfaces if s.availability == availability]


def classify_availability(
    kind: str,
    present: bool,
    wrapped: bool = True,
    has_primitive: bool = False,
) -> str:
    """Classify a surface's availability into the skill's three-way split.

    - AVAILABLE: present and well-wrapped in ECC.
    - PRIMITIVE_ONLY: a primitive exists but ECC lacks a clean operator layer.
    - MISSING: not available and would require a new integration.
    """
    if not present:
        return MISSING
    if present and has_primitive and not wrapped:
        return PRIMITIVE_ONLY
    return AVAILABLE


def classify_gap(gap_type: str) -> str:
    """Map a gap type to the preferred ECC-native shape."""
    return GAP_SHAPES.get(gap_type, "skill")


@dataclass(frozen=True)
class Recommendation:
    """A ranked ECC-native recommendation."""

    category: str
    idea: str
    shape: str
    impact: int  # 1-5


def recommend(
    gaps: Sequence[Tuple[str, str, int]],
    max_per_category: int = 2,
) -> List[Recommendation]:
    """Rank recommendations by impact, capping per category.

    ``gaps`` is a sequence of (gap_type, idea, impact). Each is mapped to its
    ECC-native shape and sorted by impact descending, keeping at most
    ``max_per_category`` per category (the skill's "at most 1-2 per category").
    """
    recs = [
        Recommendation(category=gap_type, idea=idea,
                       shape=classify_gap(gap_type), impact=impact)
        for gap_type, idea, impact in gaps
    ]
    recs.sort(key=lambda r: (-r.impact, r.category, r.idea))
    kept: List[Recommendation] = []
    per_cat: dict = {}
    for r in recs:
        if per_cat.get(r.category, 0) >= max_per_category:
            continue
        per_cat[r.category] = per_cat.get(r.category, 0) + 1
        kept.append(r)
    return kept


@dataclass(frozen=True)
class AuditReport:
    """The five-section workspace surface audit report."""

    current_surface: Tuple[Surface, ...]
    parity: Tuple[Surface, ...]
    primitive_gaps: Tuple[Surface, ...]
    missing: Tuple[Surface, ...]
    next_moves: Tuple[Recommendation, ...]

    def format(self) -> str:
        """Render the skill's five-section output format."""
        lines = ["WORKSPACE SURFACE AUDIT", "=" * 22]
        lines.append("")
        lines.append("1. Current surface")
        for s in self.current_surface:
            lines.append(f"  - [{s.kind}] {s.name}: {s.availability}")
        lines.append("")
        lines.append("2. Parity")
        for s in self.parity:
            lines.append(f"  - [{s.kind}] {s.name}: {s.detail or 'ECC matches/exceeds'}")
        lines.append("")
        lines.append("3. Primitive-only gaps")
        for s in self.primitive_gaps:
            lines.append(f"  - [{s.kind}] {s.name}: {s.detail or 'primitive exists, no operator skill'}")
        lines.append("")
        lines.append("4. Missing integrations")
        for s in self.missing:
            lines.append(f"  - [{s.kind}] {s.name}")
        lines.append("")
        lines.append("5. Top next moves")
        for i, r in enumerate(self.next_moves, 1):
            lines.append(f"  {i}. [{r.shape}] {r.idea} (impact {r.impact})")
        return "\n".join(lines)


def audit_report(
    inventory: SurfaceInventory,
    gaps: Sequence[Tuple[str, str, int]],
) -> AuditReport:
    """Compose the five-section audit report from an inventory and gaps."""
    available = inventory.by_availability(AVAILABLE)
    primitive = inventory.by_availability(PRIMITIVE_ONLY)
    missing = inventory.by_availability(MISSING)
    next_moves = recommend(gaps)
    return AuditReport(
        current_surface=tuple(available),
        parity=tuple(available),
        primitive_gaps=tuple(primitive),
        missing=tuple(missing),
        next_moves=tuple(next_moves),
    )


def env_key_names(env_lines: Sequence[str]) -> List[str]:
    """Extract env key *names* only (never values), per the no-secrets rule.

    ``env_lines`` are ``KEY=value`` lines; only the key names are returned.
    """
    names = []
    for line in env_lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key = line.split("=", 1)[0].strip()
        if _ENV_KEY_RE.match(key):
            names.append(key)
    return names
