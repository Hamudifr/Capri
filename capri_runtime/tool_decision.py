"""Tool decision ledger — the search-first workflow, made deterministic.

ECC's ``search-first`` skill systematizes "search for existing solutions
before implementing": analyze the need, search the channels, evaluate
candidates across several dimensions, and decide whether to **Adopt**,
**Extend**, **Compose**, or **Build**. The decision matrix is the heart of it.

This module turns that matrix into a bounded, count-backed, deterministic
ledger. A :class:`ToolCandidate` carries the signals used to score it
(functionality, maintenance, community, documentation, license, dependencies);
a :class:`ToolDecision` records the outcome of evaluating a set of candidates
against one need, with the winning decision and a rationale. The ledger keeps a
bounded FIFO history so decisions are auditable and can inform later ones.

This is the search-first discipline turned into an inspectable process: never a
single opaque score, always a rule-based decision with its reasoning recorded.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from capri_core.validation import contains_surrogate


class ToolDecisionError(ValueError):
    """Tool decision input violates the bounded contract."""


class Decision(str, Enum):
    """The outcome of a search-first evaluation."""

    ADOPT = "adopt"
    EXTEND = "extend"
    COMPOSE = "compose"
    BUILD = "build"


@dataclass(frozen=True, slots=True)
class ToolCandidate:
    """A candidate solution evaluated against a need.

    Scores are fractions in [0.0, 1.0]; ``license_ok`` is a boolean signal
    (a permissive/compatible license); ``exact_match`` flags a candidate that
    satisfies the need outright.
    """

    name: str
    kind: str
    functionality: float
    maintenance: float
    community: float
    documentation: float
    license_ok: bool
    dependencies: int = 0
    exact_match: bool = False

    def __post_init__(self) -> None:
        for name in ("name", "kind"):
            value = getattr(self, name)
            if type(value) is not str or not value.strip() or len(value) > 128:
                raise ToolDecisionError(f"candidate {name} is invalid")
            if contains_surrogate(value):
                raise ToolDecisionError(f"candidate {name} contains invalid Unicode")
        for name in ("functionality", "maintenance", "community", "documentation"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, float) or not 0.0 <= value <= 1.0:
                raise ToolDecisionError(f"candidate {name} must be a float in [0, 1]")
        if type(self.license_ok) is not bool:
            raise ToolDecisionError("license_ok must be a boolean")
        if type(self.dependencies) is not int or isinstance(self.dependencies, bool) or self.dependencies < 0:
            raise ToolDecisionError("dependencies must be a non-negative integer")
        if type(self.exact_match) is not bool:
            raise ToolDecisionError("exact_match must be a boolean")

    def score(self) -> float:
        """Weighted score across the evaluation dimensions.

        Functionality and maintenance dominate (does it work, is it kept up);
        community and documentation refine; dependencies penalize heavy
        solutions. ``license_ok`` is a hard gate applied by the decision rule.
        """
        return (
            0.35 * self.functionality
            + 0.25 * self.maintenance
            + 0.20 * self.community
            + 0.15 * self.documentation
            - 0.05 * min(self.dependencies, 10) / 10.0
        )


@dataclass(frozen=True, slots=True)
class ToolDecision:
    """The recorded outcome of a search-first evaluation for one need."""

    need: str
    decision: Decision
    rationale: str
    best_score: float
    candidates_evaluated: int
    chosen: str

    def __post_init__(self) -> None:
        if type(self.need) is not str or not self.need.strip() or len(self.need) > 256:
            raise ToolDecisionError("need is invalid")
        if contains_surrogate(self.need):
            raise ToolDecisionError("need contains invalid Unicode")
        if not isinstance(self.decision, Decision):
            raise ToolDecisionError("decision must be a Decision")
        if type(self.rationale) is not str or len(self.rationale) > 512:
            raise ToolDecisionError("rationale is invalid")
        if isinstance(self.best_score, bool) or not isinstance(self.best_score, float) or not 0.0 <= self.best_score <= 1.0:
            raise ToolDecisionError("best_score must be a float in [0, 1]")
        if type(self.candidates_evaluated) is not int or isinstance(self.candidates_evaluated, bool) or self.candidates_evaluated < 0:
            raise ToolDecisionError("candidates_evaluated must be a non-negative integer")
        if type(self.chosen) is not str or len(self.chosen) > 128:
            raise ToolDecisionError("chosen is invalid")


def decide(need: str, candidates) -> ToolDecision:
    """Evaluate ``candidates`` against ``need`` and pick a decision.

    The rule mirrors ECC's decision matrix:

    * no candidates, or none with a permissive license -> **BUILD**;
    * the best candidate is an exact, well-maintained, licensed match -> **ADOPT**;
    * the best candidate is a solid partial match -> **EXTEND**;
    * several middling candidates (no single standout) -> **COMPOSE**.

    ``candidates`` must be a tuple of :class:`ToolCandidate`. Returns a
    :class:`ToolDecision` recording the decision and rationale.
    """
    if type(need) is not str or not need.strip() or len(need) > 256:
        raise ToolDecisionError("need is invalid")
    if contains_surrogate(need):
        raise ToolDecisionError("need contains invalid Unicode")
    if type(candidates) is not tuple or any(type(c) is not ToolCandidate for c in candidates):
        raise ToolDecisionError("candidates must be a tuple of ToolCandidate")
    if not candidates:
        return ToolDecision(need, Decision.BUILD,
                            "no candidates found; build custom",
                            0.0, 0, "-")

    licensed = [c for c in candidates if c.license_ok]
    if not licensed:
        return ToolDecision(need, Decision.BUILD,
                            "no candidate has a permissive/compatible license; build custom",
                            max(c.score() for c in candidates),
                            len(candidates), "-")

    best = max(licensed, key=lambda c: (c.score(), c.functionality, c.exact_match))
    best_score = best.score()

    if best.exact_match and best.maintenance >= 0.7 and best_score >= 0.75:
        decision = Decision.ADOPT
        rationale = f"{best.name} is an exact, well-maintained, licensed match"
    elif best_score >= 0.55:
        decision = Decision.EXTEND
        rationale = f"{best.name} is a solid partial match; extend/wrap it"
    elif len(licensed) >= 2:
        decision = Decision.COMPOSE
        rationale = "no single standout; combine the best licensed candidates"
    else:
        decision = Decision.BUILD
        rationale = f"{best.name} is too weak to build on; write custom"

    return ToolDecision(need, decision, rationale, best_score,
                        len(candidates), best.name)


@dataclass(slots=True)
class ToolDecisionLedger:
    """Bounded FIFO history of search-first decisions."""

    max_size: int = 16
    _decisions: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) or not 1 <= self.max_size <= 64:
            raise ToolDecisionError("max_size must be an integer from 1 through 64")

    def record(self, need: str, candidates) -> ToolDecision:
        """Evaluate ``candidates`` against ``need`` and record the decision."""
        decision = decide(need, candidates)
        self._decisions.append(decision)
        if len(self._decisions) > self.max_size:
            del self._decisions[: len(self._decisions) - self.max_size]
        return decision

    def for_need(self, need: str) -> tuple[ToolDecision, ...]:
        """All recorded decisions for ``need``, oldest first."""
        if type(need) is not str or len(need) > 256:
            raise ToolDecisionError("need is invalid")
        return tuple(d for d in self._decisions if d.need == need)

    def all(self) -> tuple[ToolDecision, ...]:
        return tuple(self._decisions)

    def count(self) -> int:
        return len(self._decisions)
