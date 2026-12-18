"""Weighted scorecard - the rubric-scored, bias-controlled benchmark, made deterministic.

ECC's ``benchmark-methodology`` skill turns a scoped competitor set into
comparable, defensible scores: each competitor is assessed on the same
dimensions with explicit 1-5 rubrics, captured in a uniform profile card, with
bias controls (no single composite score, asserted vs proven, calibration).
Its buildable core is that **weighted scorecard**: a set of dimensions with
weights summing to 100%, each scored 1-5 against a rubric, a bias control that
downgrades scores resting on asserted (unproven) claims, and **tension poles
scored separately and never averaged** into the composite.

This module turns that into a deterministic evaluator. `Dimension` carries a
name and a weight; `Scorecard` validates that the weights sum to 100%.
`DimensionScore` records a 1-5 value with a justification, source, and a
``proven`` flag - when ``proven`` is False the score is **capped at 3** (the
"competent / table-stakes" level), because an asserted claim with no
corroboration should not earn a 4 or 5. `TensionScore` scores one tension pole
separately. `evaluate` returns a `ScorecardReport` with the per-dimension
scores, the bias-adjusted weighted total (on the 1-5 scale), and the tension
poles reported separately - the composite is a summary, never the whole story.

The point is that "how does this competitor score, defensibly?" becomes a
computed, evidence-anchored scorecard rather than a gut-feel ranking.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class WeightedScorecardError(ValueError):
    """Weighted-scorecard input violates the contract."""


RUBRIC_MIN = 1
RUBRIC_MAX = 5
ASSERTED_CAP = 3  # an unproven claim cannot earn above "competent"


@dataclass(frozen=True, slots=True)
class Dimension:
    """One scored dimension with a weight (percentage, 0-100)."""

    name: str
    weight: float

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise WeightedScorecardError("dimension name is invalid")
        if contains_surrogate(self.name):
            raise WeightedScorecardError("dimension name contains invalid Unicode")
        if isinstance(self.weight, bool) or not isinstance(self.weight, (int, float)) \
                or not 0 <= self.weight <= 100:
            raise WeightedScorecardError("weight must be a number from 0 through 100")


@dataclass(frozen=True, slots=True)
class Scorecard:
    """A set of dimensions whose weights sum to 100%."""

    dimensions: tuple

    def __post_init__(self) -> None:
        if type(self.dimensions) is not tuple or not self.dimensions or any(
                type(d) is not Dimension for d in self.dimensions):
            raise WeightedScorecardError("dimensions must be a non-empty tuple of Dimension")
        names = [d.name for d in self.dimensions]
        if len(set(names)) != len(names):
            raise WeightedScorecardError("dimension names must be unique")
        total = sum(d.weight for d in self.dimensions)
        if abs(total - 100.0) > 0.01:
            raise WeightedScorecardError(
                f"weights must sum to 100 (got {total})")

    @property
    def weight_total(self) -> float:
        return sum(d.weight for d in self.dimensions)


@dataclass(frozen=True, slots=True)
class DimensionScore:
    """One dimension's 1-5 score with evidence and a proven flag."""

    dimension: str
    value: int
    justification: str = ""
    source: str = ""
    proven: bool = True

    def __post_init__(self) -> None:
        if type(self.dimension) is not str or not self.dimension.strip():
            raise WeightedScorecardError("dimension is invalid")
        if isinstance(self.value, bool) or not isinstance(self.value, int) \
                or not RUBRIC_MIN <= self.value <= RUBRIC_MAX:
            raise WeightedScorecardError(
                f"value must be an integer from {RUBRIC_MIN} through {RUBRIC_MAX}")
        if not isinstance(self.proven, bool):
            raise WeightedScorecardError("proven must be a boolean")


@dataclass(frozen=True, slots=True)
class TensionScore:
    """One tension pole's 1-5 score (reported separately, never averaged)."""

    pole: str
    value: int

    def __post_init__(self) -> None:
        if type(self.pole) is not str or not self.pole.strip():
            raise WeightedScorecardError("pole is invalid")
        if isinstance(self.value, bool) or not isinstance(self.value, int) \
                or not RUBRIC_MIN <= self.value <= RUBRIC_MAX:
            raise WeightedScorecardError(
                f"value must be an integer from {RUBRIC_MIN} through {RUBRIC_MAX}")


@dataclass(frozen=True, slots=True)
class ScorecardReport:
    """The evaluated scorecard: per-dimension scores, total, and tension."""

    scores: tuple
    weighted_total: float
    tension: tuple

    @property
    def dimension_scores(self) -> tuple:
        return self.scores


def _adjust(score: DimensionScore) -> tuple:
    """Apply the bias control: cap an unproven score at the competent level."""
    value = score.value
    if not score.proven and value > ASSERTED_CAP:
        value = ASSERTED_CAP
    return value


def evaluate(scorecard: Scorecard, scores, tension=()) -> ScorecardReport:
    """Evaluate a scorecard: validate, bias-adjust, and compute the total.

    Each score must reference a dimension in the scorecard. Unproven scores are
    capped at ``ASSERTED_CAP``. The weighted total is the weight-averaged score
    on the 1-5 scale (a summary, not the whole story). Tension poles are
    reported separately and never folded into the total.
    """
    if type(scorecard) is not Scorecard:
        raise WeightedScorecardError("scorecard must be a Scorecard")
    if type(scores) is not tuple or not scores or any(
            type(s) is not DimensionScore for s in scores):
        raise WeightedScorecardError("scores must be a non-empty tuple of DimensionScore")
    if type(tension) is not tuple:
        raise WeightedScorecardError("tension must be a tuple")

    by_name = {d.name: d for d in scorecard.dimensions}
    adjusted = []
    total = 0.0
    for s in scores:
        if s.dimension not in by_name:
            raise WeightedScorecardError(
                f"score references unknown dimension '{s.dimension}'")
        value = _adjust(s)
        weight = by_name[s.dimension].weight
        total += value * (weight / 100.0)
        adjusted.append((s, value))

    tension_scores = tuple(tension)
    return ScorecardReport(tuple(adjusted), total, tension_scores)
