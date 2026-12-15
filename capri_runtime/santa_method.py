"""Santa-method dual-review verdict gate - deterministic.

ECC's ``santa-method`` skill is a multi-agent adversarial verification
framework: a generator produces output, **two independent reviewers with the
same rubric** review it with no shared context, and the output ships only when
**both** reviewers pass ("NICE"); otherwise it is "NAUGHTY" and enters a
fix-and-re-review convergence loop, escalating to a human after a maximum number
of iterations. The core insight: a single agent reviewing its own output shares
the biases that produced it; two independent reviewers break that failure mode,
and if only one catches an issue, that issue is real.

This module turns that into a deterministic model. `Review` captures one
reviewer's typed assessment: a verdict ("PASS" / "FAIL"), the per-criterion
checks, the critical issues (blockers), and non-blocking suggestions.
`santa_verdict` takes the two independent `Review`s and returns a `SantaResult`:
"NICE" when both pass, otherwise "NAUGHTY" with the **merged, deduplicated**
critical issues and suggestions from both reviewers - so an issue caught by only
one reviewer is still surfaced. `resolve_convergence` takes the sequence of
per-round `SantaResult`s from the fix-and-re-review loop and returns a
`ConvergenceOutcome`: "shipped" at the first round that is NICE, otherwise
"escaped" (escalated to human) after the rounds are exhausted, capped at
``max_iterations``.

The point is that "do both independent reviewers pass, and does the loop
converge or escalate?" becomes a computed gate rather than a manual check.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class SantaMethodError(ValueError):
    """santa-method input violates the contract."""


NICE = "NICE"
NAUGHTY = "NAUGHTY"


def _str_tuple(value, label):
    if isinstance(value, (str, bytes)) or type(value) is not tuple \
            and type(value) is not list:
        raise SantaMethodError(f"{label} must be a tuple/list of str")
    return tuple(value)


def _check_tuple(value):
    if isinstance(value, (str, bytes)) or type(value) is not tuple \
            and type(value) is not list:
        raise SantaMethodError("checks must be a tuple/list of (criterion, result)")
    out = []
    for c in value:
        if isinstance(c, (str, bytes)) or type(c) is not tuple or len(c) != 2:
            raise SantaMethodError(
                "each check must be a (criterion, result) pair")
        if type(c[0]) is not str or type(c[1]) is not str:
            raise SantaMethodError(
                "check criterion and result must be strings")
        out.append(tuple(c))
    return tuple(out)


@dataclass(frozen=True, slots=True)
class Review:
    """One reviewer's typed assessment."""

    verdict: str
    checks: tuple
    critical_issues: tuple
    suggestions: tuple

    def __post_init__(self) -> None:
        if self.verdict not in ("PASS", "FAIL"):
            raise SantaMethodError("verdict must be PASS or FAIL")
        checks = _check_tuple(self.checks)
        critical_issues = _str_tuple(self.critical_issues, "critical_issues")
        suggestions = _str_tuple(self.suggestions, "suggestions")
        for label, items in (("critical_issues", critical_issues),
                             ("suggestions", suggestions)):
            if any(contains_surrogate(x) for x in items):
                raise SantaMethodError(f"{label} contains invalid Unicode")
        object.__setattr__(self, "checks", checks)
        object.__setattr__(self, "critical_issues", critical_issues)
        object.__setattr__(self, "suggestions", suggestions)


@dataclass(frozen=True, slots=True)
class SantaResult:
    """The verdict gate result for one round."""

    verdict: str
    issues: tuple
    suggestions: tuple

    @property
    def is_nice(self) -> bool:
        return self.verdict == NICE


@dataclass(frozen=True, slots=True)
class ConvergenceOutcome:
    """The outcome of the fix-and-re-review convergence loop."""

    status: str  # shipped | escalated
    iterations: int
    final_issues: tuple


def _dedupe(items):
    seen = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return tuple(out)


def santa_verdict(review_b: Review, review_c: Review) -> SantaResult:
    """The verdict gate: NICE only when both reviewers pass."""
    if type(review_b) is not Review or type(review_c) is not Review:
        raise SantaMethodError("both inputs must be Reviews")
    if review_b.verdict == "PASS" and review_c.verdict == "PASS":
        return SantaResult(NICE, (), ())
    issues = _dedupe(review_b.critical_issues + review_c.critical_issues)
    suggestions = _dedupe(review_b.suggestions + review_c.suggestions)
    return SantaResult(NAUGHTY, issues, suggestions)


def resolve_convergence(rounds, max_iterations=3) -> ConvergenceOutcome:
    """Resolve the fix-and-re-review loop from a sequence of round results.

    ``rounds`` is the sequence of `SantaResult`s, one per iteration. The first
    NICE round ships; if no round is NICE the outcome is escalated. Only the
    first ``max_iterations`` rounds are considered.
    """
    if isinstance(rounds, (str, bytes)) or type(rounds) is not tuple \
            and type(rounds) is not list:
        raise SantaMethodError("rounds must be a tuple/list of SantaResult")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int):
        raise SantaMethodError("max_iterations must be an int")
    if max_iterations < 1:
        raise SantaMethodError("max_iterations must be >= 1")

    considered = list(rounds)[:max_iterations]
    for i, r in enumerate(considered, start=1):
        if type(r) is not SantaResult:
            raise SantaMethodError("rounds must be SantaResult instances")
        if r.is_nice:
            return ConvergenceOutcome("shipped", i, ())
    final_issues = considered[-1].issues if considered else ()
    return ConvergenceOutcome("escalated", len(considered), final_issues)
