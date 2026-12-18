"""Swarm evaluation harness — reliability measurement for the swarm.

The Agent Evaluation & Reliability Engineering doctrine (Notion) requires
explicit denominators, distinct measures, injected-failure cases, and
baseline comparison — never a single opaque score, never fabricated numbers.
This module turns a :class:`SwarmDispatcher` into a measurable system.

``SwarmEvaluator`` runs a fleet over a set of ``EvalCase``s, where each case
injects a controlled verifier behaviour (verified / partial / refuted /
unverifiable) and may leave a task unassignable, then aggregates the raw
counts into a :class:`EvalReport` with:

- **task-level success rate** — fraction of dispatched tasks that verified;
- **swarm-level verified rate** — fraction of cases whose whole swarm verified;
- **failure-cause breakdown** — refuted / unassigned / partial, with counts;
- **baseline delta** — reliability versus a supplied baseline on the *same*
  cases (only meaningful under identical conditions).

It is deterministic, offline, and stdlib-only. It measures; it never claims an
improvement it cannot support with counts.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .proof import (
    PARTIAL,
    REFUTED,
    UNVERIFIABLE,
    VERIFIED,
    ProofClaim,
    ProofReport,
)
from .swarm import (
    SWARM_VERIFIED,
    SwarmAgent,
    SwarmDispatcher,
    SwarmTask,
)


class SwarmEvalError(ValueError):
    """Swarm evaluation input violates the bounded contract."""


@dataclass(frozen=True, slots=True)
class EvalCase:
    """One evaluation case: a goal's tasks plus an injected verifier script.

    ``verifier_behaviour`` maps a task's required capability to a proof status
    (or ``None`` to make the task unassignable by omitting the capability from
    the fleet). The evaluator injects this deterministically so reliability is
    measured against controlled failure modes, not luck.
    """

    case_id: str
    tasks: tuple[SwarmTask, ...]
    verifier_behaviour: dict[str, str]

    def __post_init__(self) -> None:
        if type(self.case_id) is not str or not self.case_id.strip() or len(self.case_id) > 128:
            raise SwarmEvalError("case_id is invalid")
        if contains_surrogate(self.case_id):
            raise SwarmEvalError("case_id contains invalid Unicode")
        if type(self.tasks) is not tuple or not self.tasks:
            raise SwarmEvalError("tasks must be a non-empty tuple")
        if any(type(t) is not SwarmTask for t in self.tasks):
            raise SwarmEvalError("all tasks must be SwarmTask")
        if type(self.verifier_behaviour) is not dict:
            raise SwarmEvalError("verifier_behaviour must be a mapping")
        for cap, status in self.verifier_behaviour.items():
            if type(cap) is not str or not cap.strip() or len(cap) > 64:
                raise SwarmEvalError("verifier_behaviour capability is invalid")
            if status not in {VERIFIED, PARTIAL, REFUTED, UNVERIFIABLE}:
                raise SwarmEvalError(f"verifier_behaviour status '{status}' is unsupported")


@dataclass(frozen=True, slots=True)
class EvalReport:
    """Aggregated, count-backed reliability report for a swarm run."""

    cases_run: int
    task_success_rate: float
    swarm_verified_rate: float
    failures: dict[str, int]
    baseline_delta: float | None

    def __post_init__(self) -> None:
        if isinstance(self.cases_run, bool) or not isinstance(self.cases_run, int) or self.cases_run < 0:
            raise SwarmEvalError("cases_run must be a non-negative integer")
        for name, value in (
            ("task_success_rate", self.task_success_rate),
            ("swarm_verified_rate", self.swarm_verified_rate),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
                raise SwarmEvalError(f"{name} must be between zero and one")
        if type(self.failures) is not dict or any(
            isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in self.failures.values()
        ):
            raise SwarmEvalError("failures must be a mapping of non-negative integers")
        if self.baseline_delta is not None and (
            isinstance(self.baseline_delta, bool)
            or not isinstance(self.baseline_delta, (int, float))
        ):
            raise SwarmEvalError("baseline_delta must be a number or None")


def _make_verifier(behaviour: dict[str, str]):
    """Build a deterministic verifier that returns the scripted status per capability."""
    def verify(claim: ProofClaim, ctx: dict) -> ProofReport:
        cap = claim.subject
        status = behaviour.get(cap, VERIFIED)
        conf = 0.9 if status == VERIFIED else (0.4 if status == PARTIAL else 0.0)
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement, status=status,
            score=conf, suggested_confidence=conf, verifier_name="eval-injected",
            problems=(),
        )
    return verify


def _handler(task: SwarmTask, agent: SwarmAgent) -> str:
    return f"{agent.agent_id}:{task.required_capability}"


class SwarmEvaluator:
    """Measure a swarm's reliability over a controlled set of eval cases."""

    def __init__(self, fleet: tuple[SwarmAgent, ...]) -> None:
        if type(fleet) is not tuple or not fleet:
            raise SwarmEvalError("fleet must be a non-empty tuple")
        if any(type(a) is not SwarmAgent for a in fleet):
            raise SwarmEvalError("all fleet members must be SwarmAgent")
        self._fleet = fleet

    def _dispatcher_for(self, case: EvalCase) -> SwarmDispatcher:
        # Register the fleet as-is. A task whose required capability no agent
        # holds is dispatched unassigned — the doctrine's injected
        # 'unavailable tool' failure mode, handled by normal routing.
        d = SwarmDispatcher()
        for agent in self._fleet:
            d.register_agent(agent)
        return d

    def run(self, cases, *, baseline: float | None = None) -> EvalReport:
        """Run every case and aggregate raw counts into an EvalReport."""
        cases = tuple(cases)
        if not cases:
            raise SwarmEvalError("at least one eval case is required")
        if any(type(c) is not EvalCase for c in cases):
            raise SwarmEvalError("all cases must be EvalCase")

        total_tasks = 0
        task_successes = 0
        swarm_verified = 0
        failures = {"refuted": 0, "unassigned": 0, "partial": 0, "unverifiable": 0}

        for case in cases:
            dispatcher = self._dispatcher_for(case)
            verifier = _make_verifier(case.verifier_behaviour)
            outcome = dispatcher.dispatch(
                case.case_id, case.tasks, handler=_handler, verifier=verifier,
            )
            if outcome.status == SWARM_VERIFIED:
                swarm_verified += 1
            for result in outcome.results:
                total_tasks += 1
                if result.proof is None:
                    failures["unassigned"] += 1
                    continue
                if result.proof.status == VERIFIED:
                    task_successes += 1
                elif result.proof.status == REFUTED:
                    failures["refuted"] += 1
                elif result.proof.status == PARTIAL:
                    failures["partial"] += 1
                elif result.proof.status == UNVERIFIABLE:
                    failures["unverifiable"] += 1

        task_success_rate = (task_successes / total_tasks) if total_tasks else 0.0
        swarm_verified_rate = swarm_verified / len(cases)
        baseline_delta = (
            swarm_verified_rate - baseline if baseline is not None else None
        )
        return EvalReport(
            cases_run=len(cases),
            task_success_rate=round(task_success_rate, 4),
            swarm_verified_rate=round(swarm_verified_rate, 4),
            failures=dict(failures),
            baseline_delta=round(baseline_delta, 4) if baseline_delta is not None else None,
        )
