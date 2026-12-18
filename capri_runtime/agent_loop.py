"""Continuous agent loop selector - the loop decision tree, made deterministic.

ECC's ``continuous-agent-loop`` skill defines patterns for continuous
autonomous agent loops with quality gates, evals, and recovery controls. Its
buildable core is the **loop-selection flow** - a decision tree that routes a
need to a loop variant (strict CI/PR control -> ``continuous-pr``; RFC
decomposition -> ``rfc-dag``; exploratory parallel generation -> ``infinite``;
otherwise the default ``sequential``) - and the **failure-mode -> recovery**
mapping (loop churn, repeated retries, merge-queue stalls, cost drift each
map to recovery controls: freeze the loop, run a harness audit, reduce scope,
replay with explicit acceptance criteria).

This module turns both into deterministic, count-backed contracts.
`LoopSelector.select` applies the decision tree to the need signals and returns
the matching variant with its rationale. `recovery_for` maps a failure mode to
its directed recovery actions per the decision table. `LoopSession` records a
bounded history of loop runs with the selected variant and the recovery
applied, so a loop's selection and recovery decisions are inspectable.

The point is that "which loop should I run, and what do I do when it fails?"
becomes a checkable, deterministic answer rather than an ad-hoc choice.
Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class AgentLoopError(ValueError):
    """Agent-loop input violates the bounded contract."""


class LoopVariant:
    """The continuous-loop variants a need can route to."""

    CONTINUOUS_PR = "continuous_pr"
    RFC_DAG = "rfc_dag"
    INFINITE = "infinite"
    SEQUENTIAL = "sequential"

    ALL = frozenset((CONTINUOUS_PR, RFC_DAG, INFINITE, SEQUENTIAL))


class FailureMode:
    """The failure modes the loop's decision table maps to recovery."""

    LOOP_CHURN = "loop_churn"
    REPEATED_RETRIES = "repeated_retries"
    MERGE_QUEUE_STALL = "merge_queue_stall"
    COST_DRIFT = "cost_drift"

    ALL = frozenset((LOOP_CHURN, REPEATED_RETRIES, MERGE_QUEUE_STALL, COST_DRIFT))


#: Deterministic failure-mode -> recovery-action decision table. Each failure
#: mode maps to the recovery controls the skill prescribes.
_RECOVERY_TABLE = {
    FailureMode.LOOP_CHURN: ("freeze_loop", "harness_audit", "reduce_scope"),
    FailureMode.REPEATED_RETRIES: ("harness_audit", "reduce_scope",
                                   "replay_acceptance"),
    FailureMode.MERGE_QUEUE_STALL: ("freeze_loop", "harness_audit"),
    FailureMode.COST_DRIFT: ("freeze_loop", "reduce_scope"),
}

_VALID_RECOVERY = frozenset(
    ("freeze_loop", "harness_audit", "reduce_scope", "replay_acceptance"))


@dataclass(frozen=True, slots=True)
class LoopDecision:
    """The loop variant a need routes to, and the need that chose it."""

    variant: str
    rationale: str

    def __post_init__(self) -> None:
        if self.variant not in LoopVariant.ALL:
            raise AgentLoopError("variant must be one of the loop variants")
        if type(self.rationale) is not str or len(self.rationale) > 256:
            raise AgentLoopError("rationale is invalid")


@dataclass(frozen=True, slots=True)
class LoopRun:
    """One recorded loop run: the need, the variant chosen, and recovery."""

    need: str
    variant: str
    failure_mode: str
    recovery: tuple

    def __post_init__(self) -> None:
        if type(self.need) is not str or not self.need.strip() or len(self.need) > 256:
            raise AgentLoopError("need is invalid")
        if contains_surrogate(self.need):
            raise AgentLoopError("need contains invalid Unicode")
        if self.variant not in LoopVariant.ALL:
            raise AgentLoopError("variant must be one of the loop variants")
        if self.failure_mode not in FailureMode.ALL:
            raise AgentLoopError("failure_mode must be one of the failure modes")
        if type(self.recovery) is not tuple or any(
                r not in _VALID_RECOVERY for r in self.recovery):
            raise AgentLoopError("recovery must be a tuple of valid actions")


class LoopSelector:
    """Applies the loop-selection decision tree to the need signals."""

    @staticmethod
    def select(need_ci_pr=False, need_rfc_decomposition=False,
               need_exploratory_parallel=False) -> LoopDecision:
        """Route a need to its loop variant via the decision tree.

        The tree is evaluated in order: strict CI/PR control first, then RFC
        decomposition, then exploratory parallel generation, defaulting to the
        sequential loop.
        """
        flags = (need_ci_pr, need_rfc_decomposition, need_exploratory_parallel)
        if any(type(f) is not bool for f in flags):
            raise AgentLoopError("need signals must be booleans")
        if need_ci_pr:
            return LoopDecision(LoopVariant.CONTINUOUS_PR,
                                "need strict CI/PR control")
        if need_rfc_decomposition:
            return LoopDecision(LoopVariant.RFC_DAG,
                                "need RFC decomposition")
        if need_exploratory_parallel:
            return LoopDecision(LoopVariant.INFINITE,
                                "need exploratory parallel generation")
        return LoopDecision(LoopVariant.SEQUENTIAL, "default loop")


def recovery_for(failure_mode) -> tuple:
    """The directed recovery actions for a failure mode (decision table)."""
    if failure_mode not in FailureMode.ALL:
        raise AgentLoopError("failure_mode must be one of the failure modes")
    return _RECOVERY_TABLE[failure_mode]


@dataclass(slots=True)
class LoopSession:
    """A bounded FIFO history of loop runs with their selection and recovery."""

    max_size: int = 16
    _runs: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) \
                or not 1 <= self.max_size <= 64:
            raise AgentLoopError("max_size must be an integer from 1 through 64")

    def run(self, need, need_ci_pr=False, need_rfc_decomposition=False,
            need_exploratory_parallel=False, failure_mode=FailureMode.LOOP_CHURN) \
            -> LoopRun:
        """Select a loop for a need, record the run, and return it.

        The failure mode defaults to loop churn; the recovery is the decision
        table's actions for that mode.
        """
        decision = LoopSelector.select(need_ci_pr, need_rfc_decomposition,
                                       need_exploratory_parallel)
        recovery = recovery_for(failure_mode)
        run = LoopRun(need, decision.variant, failure_mode, recovery)
        self._runs.append(run)
        if len(self._runs) > self.max_size:
            del self._runs[: len(self._runs) - self.max_size]
        return run

    def all(self) -> tuple:
        return tuple(self._runs)

    def count(self) -> int:
        return len(self._runs)

    def variants_used(self) -> tuple:
        """The distinct loop variants used, in first-use order."""
        seen = []
        for run in self._runs:
            if run.variant not in seen:
                seen.append(run.variant)
        return tuple(seen)
