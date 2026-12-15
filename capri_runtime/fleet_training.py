"""Fleet training driver — the long-horizon train/learn/evolve loop, made observable.

The coordination stack now runs (``fleet_coordination``), learns
(``swarm_learning``), measures (``fleet_coordination_eval``), and persists
(``fleet_skill_store``). This module is the **capstone**: a :class:`FleetTrainer`
that runs the whole loop repeatedly against a durable skill ledger and reports
the **learning curve** — how the fleet's verified rate and accumulated skill
change round over round.

This is the "train, learn, evolve, retrain, over and over" loop turned into a
single, count-backed, persistent process:

* each **round** runs every training goal through a :class:`FleetCoordinator`
  sharing one durable ledger, so skill accumulates across rounds (and, because
  the ledger is durable, across restarts);
* the trainer records per-round goal-verified rate, step-verified rate, and
  total accumulated skill;
* the resulting :class:`TrainingReport` carries the learning curve and a
  boolean signal for whether the curve improved (final round >= first round)
  and whether skill grew — never a single opaque score.

The verifier is host-supplied (the same trust model as the rest of the
coordination stack); the trainer owns only the loop, the measurement, and the
durable accumulation. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .fleet_coordination import (
    FleetAgent,
    FleetCoordinator,
)
from .fleet_coordination_eval import CoordinationEvalCase
from .plan_acceptance import AcceptanceReport
from .proof import ProofClaim, ProofReport, REFUTED, VERIFIED
from .reflection_memory import ReflectionStore
from .reflection_index import ReflectionIndex
from .instinct_memory import InstinctStore, InstinctMemoryError
from .iterative_retrieval import IterativeRetriever


class FleetTrainingError(ValueError):
    """Fleet training input violates the bounded contract."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise FleetTrainingError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise FleetTrainingError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class TrainingRound:
    """One training round's measured outcome."""

    round: int
    goal_verified_rate: float
    step_verified_rate: float
    total_skill: float

    def __post_init__(self) -> None:
        if isinstance(self.round, bool) or not isinstance(self.round, int) or self.round < 1:
            raise FleetTrainingError("round must be a positive integer")
        for name in ("goal_verified_rate", "step_verified_rate"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
                raise FleetTrainingError(f"{name} must be between zero and one")
        if isinstance(self.total_skill, bool) or not isinstance(self.total_skill, (int, float)) or self.total_skill < 0:
            raise FleetTrainingError("total_skill must be a non-negative number")


@dataclass(frozen=True, slots=True)
class TrainingReport:
    """The full learning curve from a training run."""

    rounds: tuple[TrainingRound, ...]
    final_goal_verified_rate: float
    learning_curve_improved: bool
    skill_grew: bool

    def __post_init__(self) -> None:
        if type(self.rounds) is not tuple or not self.rounds:
            raise FleetTrainingError("rounds must be a non-empty tuple")
        if any(type(r) is not TrainingRound for r in self.rounds):
            raise FleetTrainingError("rounds must be TrainingRound")
        if isinstance(self.final_goal_verified_rate, bool) or not isinstance(self.final_goal_verified_rate, (int, float)) or not 0.0 <= float(self.final_goal_verified_rate) <= 1.0:
            raise FleetTrainingError("final_goal_verified_rate must be between zero and one")
        if not isinstance(self.learning_curve_improved, bool) or not isinstance(self.skill_grew, bool):
            raise FleetTrainingError("learning_curve_improved and skill_grew must be booleans")

    @property
    def first_goal_verified_rate(self) -> float:
        return self.rounds[0].goal_verified_rate

    @property
    def learning_curve(self) -> tuple[float, ...]:
        """The per-round goal-verified rates (the evolution signature)."""
        return tuple(r.goal_verified_rate for r in self.rounds)


class FleetTrainer:
    """Run the long-horizon train/learn/evolve loop and report the curve.

    The trainer shares one durable skill ledger across all rounds, so skill
    accumulates round over round (and, because the ledger is durable, across
    restarts). Each round runs every training goal through a
    :class:`FleetCoordinator` bound to that ledger, and the round's verified
    rates and accumulated skill are recorded. The report's learning curve shows
    whether the fleet measurably improved by learning from its own outcomes.
    """

    def __init__(self, fleet, *, ledger, rounds: int = 3,
                 reflection_store: ReflectionStore | None = None,
                 plan_gate=None,
                 reflection_index: ReflectionIndex | None = None,
                 instinct_store: InstinctStore | None = None,
                 iterative_retriever: IterativeRetriever | None = None) -> None:
        fleet = tuple(fleet)
        if not fleet or any(type(a) is not FleetAgent for a in fleet):
            raise FleetTrainingError("fleet must be a non-empty tuple of FleetAgent")
        if isinstance(rounds, bool) or not isinstance(rounds, int) or not 1 <= rounds <= 64:
            raise FleetTrainingError("rounds must be an integer from 1 through 64")
        if reflection_store is not None and type(reflection_store) is not ReflectionStore:
            raise FleetTrainingError("reflection_store must be a ReflectionStore or None")
        if plan_gate is not None and not callable(plan_gate):
            raise FleetTrainingError("plan_gate must be callable or None")
        if reflection_index is not None and type(reflection_index) is not ReflectionIndex:
            raise FleetTrainingError("reflection_index must be a ReflectionIndex or None")
        if reflection_index is not None and reflection_store is not None \
                and reflection_index.store is not reflection_store:
            raise FleetTrainingError("reflection_index must wrap the supplied reflection_store")
        if instinct_store is not None and type(instinct_store) is not InstinctStore:
            raise FleetTrainingError("instinct_store must be an InstinctStore or None")
        if iterative_retriever is not None and type(iterative_retriever) is not IterativeRetriever:
            raise FleetTrainingError("iterative_retriever must be an IterativeRetriever or None")
        self._fleet = fleet
        self._ledger = ledger
        self._rounds = rounds
        self._reflections = reflection_store
        self._plan_gate = plan_gate
        self._reflection_index = reflection_index
        self._instincts = instinct_store
        self._iterative = iterative_retriever

    @staticmethod
    def _total_skill(ledger) -> float:
        try:
            return sum(
                skill for skills in ledger.snapshot().values()
                for skill in skills.values()
            )
        except Exception:  # noqa: BLE001 - skill sum is a metric, best-effort
            return 0.0

    def _retrieve_lessons(self, subject, *, capability, agent) -> tuple[str, ...]:
        """Retrieve relevant prior failure lessons for ``subject``.

        Uses the optional reflection index (S296) to pull the most relevant
        past reflections by capability, agent, and text similarity, so the
        generated critique is conditioned on prior lessons rather than
        starting cold. When an iterative retriever (S300) is supplied, lessons
        are pulled through the DISPATCH-EVALUATE-REFINE-LOOP so broad queries
        progressively focus on the highest-relevance lessons. Returns an empty
        tuple when no index is supplied or no relevant lessons exist.
        """
        if self._reflection_index is None:
            return ()
        retriever = self._iterative
        if retriever is None:
            hits = self._reflection_index.retrieve(
                subject, capability=capability or None, agent=agent or None,
                limit=3,
            )
        else:
            hits = retriever.retrieve(
                subject, capability=capability or None, agent=agent or None,
                limit=3,
            )
        lessons: list[str] = []
        for hit in hits:
            critique = hit.reflection.critique
            if critique and critique not in lessons:
                lessons.append(critique)
        return tuple(lessons)

    def _distill_instinct(self, capability, action, agent) -> None:
        """Distill a failure lesson into an atomic instinct (S299).

        Turns a verbal critique into a small learned behavior: trigger is
        the capability, action is the critique (what to do differently),
        confidence starts tentative (0.5), and the source is recorded so
        the instinct is traceable. Best-effort: never breaks the run.
        """
        if self._instincts is None or not capability or not action:
            return
        try:
            self._instincts.create(
                trigger=f"when {capability} fails",
                action=action,
                domain=capability,
                confidence=0.5,
                source_agent=agent or "",
                source_capability=capability,
                evidence=(f"distilled from failure: {capability}",),
            )
        except InstinctMemoryError:
            pass

    def _reinforce_for_goal(self, case, report) -> None:
        """Reinforce instincts by each step's outcome (S299).

        For every executed step, reinforce the instincts sourced from that
        step's capability: a verified step raises their confidence, a
        refuted step lowers it. This makes instincts a living part of the
        learning loop - they evolve with the fleet's actual outcomes.
        Best-effort: never breaks the run.
        """
        if self._instincts is None:
            return
        cap_by_step = {s.step_id: s.required_capability for s in case.steps}
        for rec in report.records:
            if rec.proof is None:
                continue
            cap = cap_by_step.get(rec.step_id, "")
            success = rec.proof.status == VERIFIED
            for instinct in self._instincts.for_capability(cap):
                try:
                    self._instincts.reinforce(
                        instinct.instinct_id, success=success,
                        note=f"{rec.step_id}: {rec.proof.status}",
                    )
                except InstinctMemoryError:
                    pass

    def _reflect_on_goal(self, case, report, *, reflect) -> None:
        """Generate reflections for every failed step of a goal run.

        For each step whose proof did not verify, build a minimal claim keyed
        by the step_id and store a verbal critique via the host-supplied
        ``reflect`` callable. Verified steps are skipped (no fabrication),
        matching the reflection store's learn-from-failure contract.
        """
        if self._reflections is None or not callable(reflect):
            return
        capability_by_step = {s.step_id: s.required_capability for s in case.steps}
        for rec in report.records:
            if rec.verified or rec.proof is None:
                # A missing proof is not a verifiable failure to reflect on;
                # only a non-verified proof with a verdict carries a lesson.
                if rec.proof is None:
                    continue
            claim = ProofClaim(
                statement=rec.step_id, claim_type="logical",
                confidence=0.5, claim_id=rec.step_id,
            )
            cap = capability_by_step.get(rec.step_id, "")
            lessons = self._retrieve_lessons(
                rec.step_id, capability=cap,
                agent=rec.agent_id or "",
            )
            step_report = _with_problems(rec.proof, lessons) if lessons else rec.proof
            reflection = self._reflections.reflect_on_failure(
                claim, step_report,
                agent=rec.agent_id or "",
                capability=cap,
                reflect=reflect,
            )
            if reflection is not None:
                self._distill_instinct(cap, reflection.critique, rec.agent_id or "")

    def _reflect_on_plan_rejection(self, case, acc_report, *, reflect) -> None:
        """Generate a reflection for a plan rejected at the acceptance gate.

        A plan rejection is a failure lesson: build a REFUTED ProofReport
        representing the rejection (its failed constraints are the problems)
        and store a verbal critique via the host-supplied ``reflect``
        callable, so later rounds learn why the plan was not acceptable.
        """
        if self._reflections is None or not callable(reflect):
            return
        if not isinstance(acc_report, AcceptanceReport):
            raise FleetTrainingError("plan_gate must return an AcceptanceReport")
        claim = ProofClaim(
            statement=case.case_id, claim_type="logical",
            confidence=0.5, claim_id=case.case_id,
        )
        report = ProofReport(
            claim_id=case.case_id,
            statement=case.case_id,
            status=REFUTED,
            score=0.0,
            suggested_confidence=0.0,
            verifier_name="plan-acceptance",
            problems=tuple(acc_report.failed_constraints),
        )
        capability = case.steps[0].required_capability if case.steps else ""
        lessons = self._retrieve_lessons(
            case.case_id, capability=capability,
            agent=case.actor_id or "",
        )
        if lessons:
            report = _with_problems(report, lessons)
        reflection = self._reflections.reflect_on_failure(
            claim, report,
            agent=case.actor_id or "",
            capability=capability,
            reflect=reflect,
        )
        if reflection is not None:
            self._distill_instinct(capability, reflection.critique, case.actor_id or "")

    def train(self, goals, *, verifier, reflect=None) -> TrainingReport:
        """Run ``rounds`` rounds over ``goals`` and return the learning curve.

        ``goals`` is an iterable of :class:`CoordinationEvalCase`; ``verifier``
        is the host-supplied (agent-aware) verifier. Each round constructs a
        fresh :class:`FleetCoordinator` bound to the shared durable ledger, so
        routing evolves as skill accumulates.

        When a ``reflection_store`` was supplied to the constructor and
        ``reflect`` (a callable ``(claim, report, agent, capability) -> str``)
        is given, every failed step of every goal generates a verbal critique
        stored in the shared reflection memory, so later rounds learn *why* a
        step failed, not just that it did.

        When a ``plan_gate`` (a callable ``(case, context) -> AcceptanceReport``)
        was supplied to the constructor, each goal is admitted only when its
        plan passes the deterministic hard-constraint acceptance checks
        (:mod:`.plan_acceptance`). A rejected plan is a goal failure: its steps
        are not dispatched, it does not count toward the goal-verified rate,
        and it generates a reflection (keyed by the goal) so later rounds learn
        from the rejection. This makes plan acceptance a real gate in the
        learning loop, not an orphaned check.
        """
        goals = tuple(goals)
        if not goals or any(type(g) is not CoordinationEvalCase for g in goals):
            raise FleetTrainingError("goals must be a non-empty tuple of CoordinationEvalCase")
        if not callable(verifier):
            raise FleetTrainingError("verifier must be callable")
        if reflect is not None and not callable(reflect):
            raise FleetTrainingError("reflect must be callable")

        rounds: list[TrainingRound] = []
        for round_no in range(1, self._rounds + 1):
            coord = FleetCoordinator(
                self._fleet, skill_ledger=self._ledger,
                reflection_store=self._reflections,
            )
            goal_verified = 0
            total_steps = 0
            step_verified = 0
            for case in goals:
                # Plan-acceptance gate (S294): when a plan gate is supplied,
                # the goal is admitted only when its plan passes deterministic
                # hard-constraint checks. A rejected plan is a goal failure
                # that generates a reflection and whose steps are not dispatched.
                if self._plan_gate is not None:
                    acc = self._plan_gate(case, {})
                    if not acc.accepted:
                        self._reflect_on_plan_rejection(case, acc, reflect=reflect)
                        total_steps += len(case.steps)
                        continue
                report = coord.run_goal(
                    case.case_id, case.steps, actor_id=case.actor_id,
                    handler=_handler, verifier=verifier,
                )
                self._reflect_on_goal(case, report, reflect=reflect)
                self._reinforce_for_goal(case, report)
                if report.status == "verified":
                    goal_verified += 1
                total_steps += len(case.steps)
                step_verified += sum(
                    1 for rec in report.records
                    if rec.proof is not None and rec.proof.status == VERIFIED
                )
            goal_rate = goal_verified / len(goals)
            step_rate = (step_verified / total_steps) if total_steps else 0.0
            rounds.append(TrainingRound(
                round=round_no,
                goal_verified_rate=round(goal_rate, 4),
                step_verified_rate=round(step_rate, 4),
                total_skill=round(self._total_skill(self._ledger), 4),
            ))

        first = rounds[0]
        last = rounds[-1]
        return TrainingReport(
            rounds=tuple(rounds),
            final_goal_verified_rate=last.goal_verified_rate,
            learning_curve_improved=last.goal_verified_rate >= first.goal_verified_rate,
            skill_grew=last.total_skill >= first.total_skill,
        )


def _with_problems(report, lessons):
    """Return a copy of ``report`` with retrieved lessons appended to problems."""
    from dataclasses import replace
    extra = tuple(f"relevant prior lesson: {text}" for text in lessons)
    return replace(report, problems=tuple(report.problems) + extra)

def _handler(task, agent) -> str:
    return f"{agent.agent_id}:{task.required_capability}"
