"""Coordination evaluation — measure the fleet's reliability and learning rate.

The Agent Evaluation & Reliability Engineering doctrine requires explicit
denominators, distinct measures, controlled failure modes, and baseline
comparison — never a single opaque score, never fabricated numbers. This
module turns a :class:`.fleet_coordination.FleetCoordinator` into a
**measurable, training** system.

``FleetCoordinatorEvaluator`` runs a fleet over a set of
:class:`CoordinationEvalCase`s, where each case injects a controlled verifier
behaviour (verified / partial / refuted / unverifiable) over a dependency
chain of steps, and reports:

- **goal-level verified rate** — fraction of goals whose whole dependency
  chain verified (the coordination-level measure);
- **step-level verified rate** — fraction of individual steps that verified
  (the task-level measure);
- **failure-cause breakdown** — refuted / unassigned / partial / blocked,
  with counts;
- **learning rate** — the *evolution* signature: the change in goal-verified
  rate between a cold run (empty skill ledger, routing by static ownership)
  and a warm run (the same ledger populated by one pass, routing by proven
  skill). A positive learning rate means the fleet measurably improved by
  learning from its own outcomes.

The two-phase cold/warm measurement is the training loop made observable: the
cold run is the untrained baseline, the warm run is the trained state, and
their difference is the learning rate — always count-backed, never asserted.

Deterministic, offline, stdlib-only. It measures; it never claims an
improvement it cannot support with counts.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .fleet_coordination import (
    GOAL_BLOCKED,
    GOAL_FAILED,
    GOAL_PARTIAL,
    GOAL_VERIFIED,
    FleetAgent,
    FleetCoordinator,
    StepSpec,
)
from .proof import (
    PARTIAL,
    REFUTED,
    UNVERIFIABLE,
    VERIFIED,
    ProofClaim,
    ProofReport,
)
from .swarm_learning import SwarmSkillLedger


class CoordinationEvalError(ValueError):
    """Coordination evaluation input violates the bounded contract."""


_PROOF_STATUSES = frozenset({VERIFIED, PARTIAL, REFUTED, UNVERIFIABLE})


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise CoordinationEvalError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise CoordinationEvalError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class CoordinationEvalCase:
    """One evaluation case: a goal's steps plus an injected verifier script.

    ``verifier_behaviour`` maps a step's required capability OR an agent id to
    a proof status. Agent-level keys model per-agent reliability, so a case can
    reward the agent skill learning should route to. A step whose capability is
    omitted from the fleet is unassignable (the
    doctrine's injected 'unavailable tool' failure mode). The evaluator
    injects the scripted behaviour deterministically so reliability is
    measured against controlled failure modes, not luck.
    """

    case_id: str
    steps: tuple[StepSpec, ...]
    verifier_behaviour: dict[str, str]
    actor_id: str = "capri"

    def __post_init__(self) -> None:
        _text(self.case_id, "case_id", 128)
        if type(self.steps) is not tuple or not self.steps:
            raise CoordinationEvalError("steps must be a non-empty tuple")
        if any(type(s) is not StepSpec for s in self.steps):
            raise CoordinationEvalError("all steps must be StepSpec")
        if type(self.verifier_behaviour) is not dict:
            raise CoordinationEvalError("verifier_behaviour must be a mapping")
        for cap, status in self.verifier_behaviour.items():
            if type(cap) is not str or not cap.strip() or len(cap) > 64:
                raise CoordinationEvalError("verifier_behaviour capability is invalid")
            if status not in _PROOF_STATUSES:
                raise CoordinationEvalError(
                    f"verifier_behaviour status '{status}' is unsupported")
        _text(self.actor_id, "actor_id", 128)


@dataclass(frozen=True, slots=True)
class CoordinationEvalReport:
    """Count-backed reliability + learning-rate report for a coordination run."""

    cases_run: int
    goal_verified_rate: float
    step_verified_rate: float
    failures: dict[str, int]
    cold_goal_verified_rate: float
    learning_rate: float | None
    baseline_delta: float | None

    def __post_init__(self) -> None:
        if isinstance(self.cases_run, bool) or not isinstance(self.cases_run, int) or self.cases_run < 0:
            raise CoordinationEvalError("cases_run must be a non-negative integer")
        for name in ("goal_verified_rate", "step_verified_rate", "cold_goal_verified_rate"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
                raise CoordinationEvalError(f"{name} must be between zero and one")
        if type(self.failures) is not dict or any(
            isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in self.failures.values()
        ):
            raise CoordinationEvalError("failures must be a mapping of non-negative integers")
        if self.learning_rate is not None and (
                isinstance(self.learning_rate, bool)
                or not isinstance(self.learning_rate, (int, float))):
            raise CoordinationEvalError("learning_rate must be a number or None")
        if self.baseline_delta is not None and (
                isinstance(self.baseline_delta, bool)
                or not isinstance(self.baseline_delta, (int, float))):
            raise CoordinationEvalError("baseline_delta must be a number or None")


def _make_verifier(behaviour: dict[str, str]):
    """Build a deterministic, agent-aware verifier.

    ``behaviour`` maps either an **agent id** (``claim.source``) or a
    **capability** (``claim.subject``) to a proof status. Agent-level keys are
    resolved first, then capability-level, then VERIFIED. Agent-level keys are
    what let an eval case model *per-agent reliability*: a case can say "amalfi
    verifies build, procida refutes build", so cold routing (to the primary
    owner, procida) fails while warm routing (to the proven agent, amalfi)
    succeeds — making the learning rate measurable rather than always zero.
    """
    def verify(claim: ProofClaim, ctx: dict) -> ProofReport:
        status = behaviour.get(claim.source)
        if status is None:
            status = behaviour.get(claim.subject, VERIFIED)
        conf = 0.9 if status == VERIFIED else (0.4 if status == PARTIAL else 0.0)
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement, status=status,
            score=conf, suggested_confidence=conf, verifier_name="eval-injected",
            problems=(),
        )
    return verify


def _handler(task, agent) -> str:
    return f"{agent.agent_id}:{task.required_capability}"


class FleetCoordinatorEvaluator:
    """Measure a fleet's coordination reliability and learning rate.

    When a ``skill_ledger`` is supplied, the evaluator runs the two-phase
    training loop: a **cold** pass (fresh empty ledger, routing by static
    ownership) measures the untrained baseline, then the same ledger — now
    populated by that pass — drives a **warm** pass (routing by proven
    skill). ``learning_rate`` is the warm-vs-cold difference in goal-verified
    rate: the fleet's measurable evolution. Without a ledger, only a single
    run is measured and ``learning_rate`` is ``None``.
    """

    def __init__(
        self,
        fleet,
        *,
        skill_ledger: SwarmSkillLedger | None = None,
    ) -> None:
        fleet = tuple(fleet)
        if not fleet or any(type(a) is not FleetAgent for a in fleet):
            raise CoordinationEvalError("fleet must be a non-empty tuple of FleetAgent")
        self._fleet = fleet
        self._ledger = skill_ledger

    # -- aggregation helpers ----------------------------------------------

    @staticmethod
    def _aggregate(goals, total_steps) -> tuple[float, float, dict]:
        """Reduce one pass's raw counts into rates + a failure breakdown."""
        failures = {"refuted": 0, "unassigned": 0, "partial": 0, "blocked": 0}
        goal_verified = 0
        step_verified = 0
        for report in goals:
            if report.status == GOAL_VERIFIED:
                goal_verified += 1
            for rec in report.records:
                if rec.agent_id is None:
                    failures["unassigned"] += 1
                    continue
                if rec.proof is None:
                    failures["blocked"] += 1
                    continue
                status = rec.proof.status
                if status == VERIFIED:
                    step_verified += 1
                elif status == REFUTED:
                    failures["refuted"] += 1
                elif status == PARTIAL:
                    failures["partial"] += 1
                # unverifiable steps are counted in total_steps but are neither
                # a verified success nor a named failure; they reduce the
                # verified rate, which is the honest signal.
        goal_rate = goal_verified / len(goals) if goals else 0.0
        step_rate = (step_verified / total_steps) if total_steps else 0.0
        return round(goal_rate, 4), round(step_rate, 4), dict(failures)

    def _run_pass(self, cases, ledger) -> tuple[list, int]:
        """Run every case against one coordinator/ledger; return (goals, steps)."""
        coord = FleetCoordinator(self._fleet, skill_ledger=ledger)
        goals = []
        total_steps = 0
        for case in cases:
            verifier = _make_verifier(case.verifier_behaviour)
            report = coord.run_goal(
                case.case_id, case.steps, actor_id=case.actor_id,
                handler=_handler, verifier=verifier,
            )
            goals.append(report)
            total_steps += len(case.steps)
        return goals, total_steps

    # -- main entry -------------------------------------------------------

    def run(self, cases, *, baseline: float | None = None) -> CoordinationEvalReport:
        """Run the training loop and return the count-backed eval report.

        Three phases when a shared skill ledger is attached:

        1. **Cold measurement** — every case runs with NO ledger, so routing is
           purely by static ownership (the untrained baseline). Measured.
        2. **Training pass** — every case runs once with the shared ledger,
           which learns from each outcome. This populates the fleet's skill.
        3. **Warm measurement** — every case runs again with the now-populated
           ledger, so routing prefers proven skill (the trained state).
           Measured.

        ``learning_rate`` is the warm-vs-cold difference in goal-verified rate:
        the fleet's measurable evolution. Without a shared ledger, only the
        cold measurement runs and ``learning_rate`` is ``None``.
        """
        cases = tuple(cases)
        if not cases:
            raise CoordinationEvalError("at least one eval case is required")
        if any(type(c) is not CoordinationEvalCase for c in cases):
            raise CoordinationEvalError("all cases must be CoordinationEvalCase")

        # 1. Cold measurement: no ledger -> untrained, static routing.
        cold_goals, cold_steps = self._run_pass(cases, None)
        cold_goal_rate, _, _ = self._aggregate(cold_goals, cold_steps)

        if self._ledger is not None:
            # 2. Training pass: populate the shared ledger with real learning.
            self._run_pass(cases, self._ledger)
            # 3. Warm measurement: the trained ledger drives routing.
            warm_goals, warm_steps = self._run_pass(cases, self._ledger)
            warm_goal_rate, warm_step_rate, failures = self._aggregate(
                warm_goals, warm_steps)
            learning_rate = round(warm_goal_rate - cold_goal_rate, 4)
        else:
            # No shared ledger: the warm state is just the cold measurement.
            warm_goal_rate, warm_step_rate, failures = self._aggregate(
                cold_goals, cold_steps)
            learning_rate = None

        baseline_delta = (
            warm_goal_rate - baseline if baseline is not None else None
        )
        return CoordinationEvalReport(
            cases_run=len(cases),
            goal_verified_rate=warm_goal_rate,
            step_verified_rate=warm_step_rate,
            failures=failures,
            cold_goal_verified_rate=cold_goal_rate,
            learning_rate=learning_rate,
            baseline_delta=round(baseline_delta, 4) if baseline_delta is not None else None,
        )
