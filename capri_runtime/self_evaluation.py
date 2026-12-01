"""Self-evaluation scorecard — the 5-axis rubric with the evidence rule.

ECC's ``agent-self-evaluation`` skill pauses after a non-trivial task and
rates the output on five axes — **accuracy, completeness, clarity,
actionability, conciseness** — each scored 1-5 with concrete evidence. Its
load-bearing rule is the **Evidence Rule**: every score below 5 MUST cite
specific evidence ("show the gap, don't just name it"), and a perfect 5
requires proving there is nothing to improve. The report carries a one-line
summary, the 5-axis scorecard, an overall score (simple average rounded to one
decimal), ranked improvements, and a self-check.

This module turns that rubric into a deterministic, count-backed, validated
record. ``AxisScore`` is one axis's score plus its evidence; ``SelfEvaluation``
is a complete scorecard that enforces all five axes exactly once, requires
evidence whenever a score is below 5, and computes the overall score as the
average so it is never self-contradictory. This is reflection made
self-critical: not a pass/fail gate, but a deliberate, evidence-backed rating
that catches omissions and overconfidence. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from capri_core.validation import contains_surrogate


class SelfEvaluationError(ValueError):
    """Self-evaluation input violates the bounded contract."""


class Axis(str, Enum):
    """The five evaluation axes."""

    ACCURACY = "accuracy"
    COMPLETENESS = "completeness"
    CLARITY = "clarity"
    ACTIONABILITY = "actionability"
    CONCISENESS = "conciseness"


ALL_AXES = (
    Axis.ACCURACY,
    Axis.COMPLETENESS,
    Axis.CLARITY,
    Axis.ACTIONABILITY,
    Axis.CONCISENESS,
)


def _text(value, field, maximum, *, empty=False):
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise SelfEvaluationError(f"{field} is invalid")
    if contains_surrogate(value):
        raise SelfEvaluationError(f"{field} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class AxisScore:
    """One axis's score (1-5) with its evidence."""

    axis: Axis
    score: int
    evidence: str

    def __post_init__(self) -> None:
        if not isinstance(self.axis, Axis):
            raise SelfEvaluationError("axis must be an Axis")
        if isinstance(self.score, bool) or not isinstance(self.score, int) \
                or not 1 <= self.score <= 5:
            raise SelfEvaluationError("score must be an integer from 1 through 5")
        # The evidence rule: any score below 5 must cite specific evidence.
        evidence = _text(self.evidence, "evidence", 512, empty=True)
        if self.score < 5 and not evidence.strip():
            raise SelfEvaluationError(
                f"{self.axis.value} score {self.score} requires concrete evidence")


@dataclass(frozen=True, slots=True)
class SelfEvaluation:
    """A complete 5-axis self-evaluation scorecard."""

    task: str
    summary: str
    axis_scores: tuple
    improvements: tuple
    self_check: str

    def __post_init__(self) -> None:
        _text(self.task, "task", 256)
        _text(self.summary, "summary", 512)
        _text(self.self_check, "self_check", 512, empty=True)
        if type(self.axis_scores) is not tuple or len(self.axis_scores) != len(ALL_AXES):
            raise SelfEvaluationError("axis_scores must cover all five axes exactly once")
        seen = set()
        for ax in self.axis_scores:
            if type(ax) is not AxisScore:
                raise SelfEvaluationError("axis_scores must be AxisScore entries")
            if ax.axis in seen:
                raise SelfEvaluationError("duplicate axis in axis_scores")
            seen.add(ax.axis)
        if seen != set(ALL_AXES):
            raise SelfEvaluationError("axis_scores must cover all five axes exactly once")
        if type(self.improvements) is not tuple or any(
                type(x) is not str or len(x) > 512 for x in self.improvements):
            raise SelfEvaluationError("improvements must be a tuple of strings")

    @property
    def overall(self) -> float:
        """Simple average of the five axis scores, rounded to one decimal."""
        total = sum(ax.score for ax in self.axis_scores)
        return round(total / len(ALL_AXES), 1)

    def score_for(self, axis: Axis) -> int:
        """The score for a given axis."""
        if not isinstance(axis, Axis):
            raise SelfEvaluationError("axis must be an Axis")
        for ax in self.axis_scores:
            if ax.axis is axis:
                return ax.score
        raise SelfEvaluationError("axis not found")

    def weak_axes(self) -> tuple:
        """Axes scored 3 or below, in rubric order (the ones to improve)."""
        return tuple(ax for ax in ALL_AXES if self.score_for(ax) <= 3)
