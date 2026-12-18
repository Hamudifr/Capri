"""Design-system visual audit - 10-dimension scoring + slop detection, deterministic.

ECC's ``design-system`` skill generates and audits visual systems. Its
buildable core is the **visual audit**: score the UI across 10 dimensions
(0-10 each) - color consistency, typography hierarchy, spacing rhythm,
component consistency, responsive behavior, dark mode, animation, accessibility,
information density, polish - where each dimension gets a score, specific
examples, and a fix, then a slop-pattern check that flags generic AI-generated
design patterns.

This module turns that into a deterministic model. `DimensionScore` captures one
dimension's audit: a canonical name, a 0-10 score, example strings, and a fix.
`DIMENSIONS` names the ten canonical dimensions. `audit_ui` takes a collection
of `DimensionScore`s and returns an `AuditReport` with the per-dimension
scores, the **total** (sum across dimensions, 0-100), the **average** (0-10),
and a **verdict**: "strong" when the average is >= 8, "adequate" when >= 6,
else "needs-work". `SLOP_PATTERNS` names the canonical AI-slop patterns, and
`check_slop` checks which canonical patterns appear in a collection of observed
patterns, returning a `SlopReport` with the detected patterns and whether any
were found - so "how consistent is this UI, and does it show AI-slop?" becomes
a computed audit rather than a subjective read.

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class DesignAuditError(ValueError):
    """design-system audit input violates the contract."""


DIMENSIONS = (
    "color_consistency",
    "typography_hierarchy",
    "spacing_rhythm",
    "component_consistency",
    "responsive_behavior",
    "dark_mode",
    "animation",
    "accessibility",
    "information_density",
    "polish",
)

SLOP_PATTERNS = (
    "gratuitous_gradients",
    "purple_blue_defaults",
    "glassmorphism_cards",
    "excessive_rounding",
    "excessive_scroll_animation",
    "generic_gradient_hero",
    "generic_font_stack",
)


def _text_tuple(value, label):
    if isinstance(value, (str, bytes)) or type(value) is not tuple \
            and type(value) is not list:
        raise DesignAuditError(f"{label} must be a tuple/list of str")
    return tuple(value)


@dataclass(frozen=True, slots=True)
class DimensionScore:
    """One dimension's audit: a 0-10 score with examples and a fix."""

    name: str
    score: int
    examples: tuple = ()
    fix: str = ""

    def __post_init__(self) -> None:
        if self.name not in DIMENSIONS:
            raise DesignAuditError(
                f"name must be one of {DIMENSIONS}")
        if isinstance(self.score, bool) or not isinstance(self.score, int):
            raise DesignAuditError("score must be an int")
        if not 0 <= self.score <= 10:
            raise DesignAuditError("score must be between 0 and 10")
        examples = _text_tuple(self.examples, "examples")
        if any(contains_surrogate(x) for x in examples):
            raise DesignAuditError("examples contains invalid Unicode")
        if type(self.fix) is not str:
            raise DesignAuditError("fix must be a string")


@dataclass(frozen=True, slots=True)
class AuditReport:
    """The full audit: per-dimension scores, total, average, verdict."""

    scores: tuple
    total: int
    average: float
    verdict: str

    @property
    def dimension_count(self) -> int:
        return len(self.scores)


@dataclass(frozen=True, slots=True)
class SlopReport:
    """The slop check: which canonical patterns were detected."""

    detected: tuple

    @property
    def has_slop(self) -> bool:
        return bool(self.detected)


def audit_ui(scores) -> AuditReport:
    """Audit a UI from a collection of `DimensionScore`s."""
    if isinstance(scores, (str, bytes)) or type(scores) is not tuple \
            and type(scores) is not list:
        raise DesignAuditError("scores must be a tuple/list of DimensionScore")
    items = []
    seen = set()
    for s in scores:
        if type(s) is not DimensionScore:
            raise DesignAuditError("scores must be DimensionScore instances")
        if s.name in seen:
            raise DesignAuditError(f"duplicate dimension: {s.name}")
        seen.add(s.name)
        items.append(s)
    if not items:
        raise DesignAuditError("scores must not be empty")
    total = sum(s.score for s in items)
    average = total / len(items)
    if average >= 8:
        verdict = "strong"
    elif average >= 6:
        verdict = "adequate"
    else:
        verdict = "needs-work"
    return AuditReport(tuple(items), total, average, verdict)


def check_slop(observed) -> SlopReport:
    """Check which canonical slop patterns appear in `observed`."""
    if isinstance(observed, (str, bytes)) or type(observed) is not tuple \
            and type(observed) is not list:
        raise DesignAuditError("observed must be a tuple/list of str")
    if any(type(x) is not str for x in observed):
        raise DesignAuditError("observed must contain only strings")
    observed_set = set(observed)
    detected = tuple(p for p in SLOP_PATTERNS if p in observed_set)
    return SlopReport(detected)
