"""Tests for the fleet training driver (capri_runtime/fleet_training.py).

Covers the long-horizon train/learn/evolve loop: per-round measurement, the
learning curve, skill accumulation across rounds, and report validation.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from capri_runtime.fleet_coordination import default_fleet, StepSpec
from capri_runtime.fleet_coordination_eval import CoordinationEvalCase
from capri_runtime.fleet_skill_store import SQLiteSkillLedger
from capri_runtime.fleet_training import (
    FleetTrainer,
    FleetTrainingError,
    TrainingReport,
    TrainingRound,
)
from capri_runtime.proof import ProofReport, ProofClaim, VERIFIED, REFUTED
from capri_runtime.reflection_memory import ReflectionStore
from capri_runtime.reflection_index import ReflectionIndex
from capri_runtime.instinct_memory import InstinctStore


def _verifier(behaviour):
    def verify(claim: ProofClaim, ctx: dict) -> ProofReport:
        status = behaviour.get(claim.source) or behaviour.get(claim.subject, VERIFIED)
        conf = 0.9 if status == VERIFIED else 0.0
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement, status=status,
            score=conf, suggested_confidence=conf, verifier_name="train",
            problems=(),
        )
    return verify


def _build_goal(good_agent: str) -> CoordinationEvalCase:
    """Two build steps; `good_agent` verifies, every other build agent refutes.

    The good agent is placed so it is NOT the first rotation pick, so the
    fleet only discovers it across rounds (round 1 fails, round 2+ succeeds).
    """
    return CoordinationEvalCase(
        case_id="train-build",
        steps=(StepSpec("b1", "build one", "build"),
               StepSpec("b2", "build two", "build")),
        verifier_behaviour={"build": REFUTED, good_agent: VERIFIED},
    )


class FleetTrainerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "train.db")

    def test_learning_curve_improves_over_rounds(self) -> None:
        # furore is the 2nd rotation pick for 'build', so round 1 (rotation)
        # fails on step 1; after furore learns, round 2+ locks onto it.
        goal = _build_goal("furore")
        ledger = SQLiteSkillLedger(self._path)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=4)
        report = trainer.train([goal], verifier=_verifier(goal.verifier_behaviour))
        self.assertEqual(report.learning_curve, (0.0, 1.0, 1.0, 1.0))
        self.assertTrue(report.learning_curve_improved)
        self.assertTrue(report.skill_grew)
        ledger.close()

    def test_report_carries_per_round_measures(self) -> None:
        goal = _build_goal("furore")
        ledger = SQLiteSkillLedger(self._path)
        report = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=2
        ).train([goal], verifier=_verifier(goal.verifier_behaviour))
        self.assertEqual(len(report.rounds), 2)
        self.assertEqual(report.rounds[0].round, 1)
        self.assertEqual(report.rounds[1].round, 2)
        self.assertEqual(report.final_goal_verified_rate, 1.0)
        self.assertEqual(report.first_goal_verified_rate, 0.0)
        ledger.close()

    def test_skill_accumulates_across_rounds(self) -> None:
        # After training, the durable ledger holds the learned skill.
        goal = _build_goal("furore")
        ledger = SQLiteSkillLedger(self._path)
        FleetTrainer(
            default_fleet(), ledger=ledger, rounds=2
        ).train([goal], verifier=_verifier(goal.verifier_behaviour))
        self.assertGreater(ledger.skill("furore", "build"), 0.0)
        ledger.close()

    def test_single_round_is_valid(self) -> None:
        goal = _build_goal("furore")
        ledger = SQLiteSkillLedger(self._path)
        report = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=1
        ).train([goal], verifier=_verifier(goal.verifier_behaviour))
        self.assertEqual(len(report.rounds), 1)
        ledger.close()

    def test_invalid_rounds_rejected(self) -> None:
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=SQLiteSkillLedger(self._path), rounds=0)

    def test_invalid_goals_rejected(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=2)
        with self.assertRaises(FleetTrainingError):
            trainer.train((), verifier=lambda c, ctx: None)
        ledger.close()


class PlanGateTrainingTests(unittest.TestCase):
    """Plan-acceptance gate wired into the training loop (S295)."""

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "train.db")

    def _goal(self) -> CoordinationEvalCase:
        return CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),
                   StepSpec("b2", "build two", "build")),
            verifier_behaviour={"build": VERIFIED},
        )

    def _verifier(self, claim, ctx):
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement,
            status=VERIFIED, score=0.9, suggested_confidence=0.9,
            verifier_name="train", problems=(),
        )

    def _reflect(self, claim, report, agent, capability):
        return f"plan rejected: {list(report.problems)}"

    def _plan_gate(self, accept):
        from capri_runtime.goal_planner import GoalDecomposer
        from capri_runtime.plan_acceptance import (
            PlanProfile, PlanRequirements, verify_plan_acceptance,
        )

        def gate(case, context):
            plan = GoalDecomposer(lambda gid, ctx: [
                {"description": st.description,
                 "capability": st.required_capability}
                for st in case.steps
            ]).plan(case.case_id)
            reqs = PlanRequirements(
                goal_id=case.case_id,
                required_capabilities={st.required_capability for st in case.steps},
                time_budget=10.0,
            )
            profile = PlanProfile(
                capabilities={st.required_capability for st in case.steps},
                estimated_time=5.0 if accept else 50.0,
            )
            return verify_plan_acceptance(plan, profile, reqs)
        return gate

    def test_accepted_plan_counts_as_verified(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        reflections = ReflectionStore()
        trainer = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=2,
            reflection_store=reflections,
            plan_gate=self._plan_gate(accept=True),
        )
        report = trainer.train([self._goal()], verifier=self._verifier,
                               reflect=self._reflect)
        self.assertEqual(report.final_goal_verified_rate, 1.0)
        self.assertEqual(len(reflections.all()), 0)
        ledger.close()

    def test_rejected_plan_fails_goal_and_reflects(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        reflections = ReflectionStore()
        trainer = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=2,
            reflection_store=reflections,
            plan_gate=self._plan_gate(accept=False),
        )
        report = trainer.train([self._goal()], verifier=self._verifier,
                               reflect=self._reflect)
        self.assertEqual(report.final_goal_verified_rate, 0.0)
        # One reflection per round (the plan rejection lesson).
        self.assertEqual(len(reflections.all()), 2)
        self.assertEqual(reflections.all()[0].source_status, REFUTED)
        ledger.close()

    def test_no_plan_gate_unchanged(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=2)
        report = trainer.train([self._goal()], verifier=self._verifier)
        self.assertEqual(report.final_goal_verified_rate, 1.0)
        ledger.close()

    def test_invalid_plan_gate_rejected(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=ledger, rounds=2,
                         plan_gate="not-callable")
        ledger.close()

    def test_report_validation_rejects_bad_round(self) -> None:
        with self.assertRaises(FleetTrainingError):
            TrainingReport(
                rounds=(TrainingRound(0, 0.5, 0.5, 0.0),),
                final_goal_verified_rate=0.5,
                learning_curve_improved=True,
                skill_grew=True,
            )


class FleetTrainerReflectionTests(unittest.TestCase):
    """Reflection memory wired into the training loop (learn from failure)."""

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "train.db")

    def _goal(self):
        # furore is the 2nd rotation pick for 'build', so round 1 fails on
        # the step routed to a refuting agent; furore learns and round 2+
        # locks onto it.
        return CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),
                   StepSpec("b2", "build two", "build")),
            verifier_behaviour={"build": REFUTED, "furore": VERIFIED},
        )

    def _reflect(self, claim, report, agent, capability):
        return f"{agent} failed {claim.claim_id} ({report.status}) on {capability}"

    def test_failed_step_generates_reflection(self) -> None:
        goal = self._goal()
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore(max_size=16)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=3,
                               reflection_store=store)
        trainer.train([goal], verifier=_verifier(goal.verifier_behaviour),
                      reflect=self._reflect)
        # Round 1 fails on b1 (routed to a refuting agent) -> one reflection.
        self.assertEqual(len(store), 1)
        self.assertEqual(store.recent()[0].subject, "b1")
        ledger.close()

    def test_verified_steps_do_not_fabricate_reflections(self) -> None:
        # With furore as the first rotation pick, the goal verifies on round 1
        # and no reflection should be fabricated.
        goal = CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),),
            verifier_behaviour={"build": REFUTED, "amalfi": VERIFIED},
        )
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore(max_size=16)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=2,
                               reflection_store=store)
        report = trainer.train([goal], verifier=_verifier(goal.verifier_behaviour),
                               reflect=self._reflect)
        self.assertEqual(report.learning_curve, (1.0, 1.0))
        self.assertEqual(len(store), 0)  # no failure, no fabrication
        ledger.close()

    def test_reflections_accumulate_across_rounds(self) -> None:
        # A goal that always fails generates a reflection every round.
        goal = CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),),
            verifier_behaviour={"build": REFUTED},
        )
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore(max_size=16)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=3,
                               reflection_store=store)
        trainer.train([goal], verifier=_verifier(goal.verifier_behaviour),
                      reflect=self._reflect)
        self.assertEqual(len(store), 3)  # one per failed round
        ledger.close()

    def test_reflection_store_bounded(self) -> None:
        goal = CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),),
            verifier_behaviour={"build": REFUTED},
        )
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore(max_size=2)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=5,
                               reflection_store=store)
        trainer.train([goal], verifier=_verifier(goal.verifier_behaviour),
                      reflect=self._reflect)
        self.assertEqual(len(store), 2)  # bounded, oldest evicted
        ledger.close()

    def test_invalid_reflection_store_rejected(self) -> None:
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=SQLiteSkillLedger(self._path),
                         rounds=2, reflection_store="not-a-store")

    def test_reflect_must_be_callable(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=2,
                               reflection_store=ReflectionStore(max_size=4))
        with self.assertRaises(FleetTrainingError):
            trainer.train([self._goal()], verifier=lambda c, ctx: None,
                          reflect="not-callable")
        ledger.close()

    def test_reflections_break_cross_round_stuck_failure(self) -> None:
        # Every agent refutes, so no skill forms and routing uses the
        # exploration rotation. Each round constructs a FRESH coordinator, so
        # the rotation resets to index 0 every round. Without reflection
        # memory, the same agent is routed every round (stuck repeating the
        # failure). The reflection store is the only cross-round state, so
        # with it the fleet routes a DIFFERENT agent each round, avoiding the
        # recently-failed one - the closed loop in action.
        routed: list[str] = []

        def verifier(claim, ctx):
            routed.append(claim.source)
            return ProofReport(
                claim_id=claim.claim_id, statement=claim.statement,
                status=REFUTED, score=0.0, suggested_confidence=0.0,
                verifier_name="train", problems=(),
            )

        goal = CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),),
            verifier_behaviour={},
        )

        # Without reflections: stuck on the same agent every round.
        routed.clear()
        ledger = SQLiteSkillLedger(self._path)
        FleetTrainer(default_fleet(), ledger=ledger, rounds=3).train(
            [goal], verifier=verifier)
        self.assertEqual(len(set(routed)), 1)  # all three the same agent
        ledger.close()

        # With reflections: a different agent each round (avoids failures).
        routed.clear()
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore(max_size=16)
        FleetTrainer(default_fleet(), ledger=ledger, rounds=3,
                     reflection_store=store).train(
            [goal], verifier=verifier, reflect=self._reflect)
        self.assertEqual(len(set(routed)), 3)  # three distinct agents
        ledger.close()


class ReflectionIndexWiringTests(unittest.TestCase):
    """Reflection retrieval index wired into the training loop (S296).

    The optional reflection index (S296) retrieves the most relevant prior
    failure lessons for a subject, and the trainer folds them into the
    reflection's problems so the critique is conditioned on prior lessons.
    """

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "train.db")

    def _goal(self):
        return CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),),
            verifier_behaviour={"build": REFUTED},
        )

    def _reject_gate(self, case, context):
        from capri_runtime.goal_planner import GoalDecomposer
        from capri_runtime.plan_acceptance import (
            PlanProfile, PlanRequirements, verify_plan_acceptance,
        )
        plan = GoalDecomposer(lambda gid, ctx: [
            {"description": st.description, "capability": st.required_capability}
            for st in case.steps
        ]).plan(case.case_id)
        reqs = PlanRequirements(
            goal_id=case.case_id,
            required_capabilities={st.required_capability for st in case.steps},
            time_budget=10.0,
        )
        profile = PlanProfile(
            capabilities={st.required_capability for st in case.steps},
            estimated_time=50.0,  # exceeds time_budget -> temporal rejection
        )
        return verify_plan_acceptance(plan, profile, reqs)

    def _seed_prior_lesson(self, store, agent, capability, critique):
        claim = ProofClaim(statement="prior", claim_type="logical",
                           confidence=0.5, claim_id="prior")
        report = ProofReport(claim_id="prior", statement="prior",
                             status=REFUTED, score=0.0,
                             suggested_confidence=0.0, verifier_name="test",
                             problems=())
        store.reflect_on_failure(claim, report, agent=agent,
                                 capability=capability, reflect=lambda *a: critique)

    def test_prior_lesson_folded_into_plan_rejection_reflection(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        self._seed_prior_lesson(store, "amalfi", "build",
                               "prior build lesson: timed out on starvation")
        idx = ReflectionIndex(store)
        trainer = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=1,
            reflection_store=store, plan_gate=self._reject_gate,
            reflection_index=idx,
        )
        captured = []
        def reflect(claim, report, agent, capability):
            captured.append(tuple(report.problems))
            return "critique"
        trainer.train([self._goal()], verifier=_verifier(self._goal().verifier_behaviour),
                      reflect=reflect)
        self.assertTrue(captured)
        has_lesson = any(
            "prior build lesson" in p for problems in captured for p in problems
        )
        self.assertTrue(has_lesson, "prior lesson should be folded into reflection problems")
        ledger.close()

    def test_no_index_does_not_fold_lessons(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        self._seed_prior_lesson(store, "amalfi", "build",
                               "prior build lesson: timed out on starvation")
        trainer = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=1,
            reflection_store=store, plan_gate=self._reject_gate,
        )
        captured = []
        def reflect(claim, report, agent, capability):
            captured.append(tuple(report.problems))
            return "critique"
        trainer.train([self._goal()], verifier=_verifier(self._goal().verifier_behaviour),
                      reflect=reflect)
        no_lesson = all(
            "prior build lesson" not in p for problems in captured for p in problems
        )
        self.assertTrue(no_lesson, "no index means no lessons folded")
        ledger.close()

    def test_invalid_index_type_rejected(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                         reflection_store=ReflectionStore(),
                         reflection_index="not-an-index")
        ledger.close()

    def test_index_must_wrap_supplied_store(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        other = ReflectionStore()
        other_idx = ReflectionIndex(other)
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                         reflection_store=store, reflection_index=other_idx)
        ledger.close()

    def test_index_without_store_accepted(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        idx = ReflectionIndex(store)
        # Index alone (no store) is allowed; no lessons to fold, runs clean.
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                               reflection_index=idx)
        report = trainer.train([self._goal()],
                               verifier=_verifier(self._goal().verifier_behaviour))
        self.assertIsInstance(report, TrainingReport)
        ledger.close()


class InstinctWiringTests(unittest.TestCase):
    """Instinct store wired into the training loop (S299).

    Failures distill into atomic instincts (ECC-style learned behaviors with
    confidence), and each step's outcome reinforces the instincts for that
    capability: success raises confidence, failure lowers it.
    """

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "train.db")

    def _reject_gate(self, case, context):
        from capri_runtime.goal_planner import GoalDecomposer
        from capri_runtime.plan_acceptance import (
            PlanProfile, PlanRequirements, verify_plan_acceptance,
        )
        plan = GoalDecomposer(lambda gid, ctx: [
            {"description": st.description, "capability": st.required_capability}
            for st in case.steps
        ]).plan(case.case_id)
        reqs = PlanRequirements(
            goal_id=case.case_id,
            required_capabilities={st.required_capability for st in case.steps},
            time_budget=10.0,
        )
        profile = PlanProfile(
            capabilities={st.required_capability for st in case.steps},
            estimated_time=50.0,
        )
        return verify_plan_acceptance(plan, profile, reqs)

    def _goal(self, cap="build"):
        return CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", cap),),
            verifier_behaviour={cap: REFUTED},
        )

    def test_rejected_plan_distills_instinct(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        instincts = InstinctStore()
        trainer = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=1,
            reflection_store=store, plan_gate=self._reject_gate,
            instinct_store=instincts,
        )
        trainer.train([self._goal()], verifier=_verifier(self._goal().verifier_behaviour),
                      reflect=lambda claim, report, agent, capability: "build timed out")
        self.assertEqual(len(instincts), 1)
        instinct = instincts.all()[0]
        self.assertEqual(instinct.source_capability, "build")
        self.assertEqual(instinct.domain, "build")
        self.assertEqual(instinct.confidence, 0.5)
        ledger.close()

    def test_successful_step_reinforces_instinct(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        instincts = InstinctStore()
        instincts.create("when build fails", "reroute", domain="build",
                         confidence=0.5, source_capability="build")
        # A goal whose build step verifies.
        goal = CoordinationEvalCase(
            case_id="train-build",
            steps=(StepSpec("b1", "build one", "build"),),
            verifier_behaviour={"build": VERIFIED},
        )
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                               reflection_store=store, instinct_store=instincts)
        trainer.train([goal], verifier=_verifier(goal.verifier_behaviour),
                      reflect=lambda claim, report, agent, capability: "x")
        build_ins = list(instincts.for_capability("build"))
        self.assertEqual(len(build_ins), 1)
        self.assertGreater(build_ins[0].confidence, 0.5)
        ledger.close()

    def test_failed_step_lowers_instinct(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        instincts = InstinctStore()
        original = instincts.create("when build fails", "reroute", domain="build",
                                    confidence=0.7, source_capability="build")
        goal = self._goal()  # build step refuted
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                               reflection_store=store, instinct_store=instincts)
        trainer.train([goal], verifier=_verifier(goal.verifier_behaviour),
                      reflect=lambda claim, report, agent, capability: "build failed")
        # The failed step both reinforces the existing instinct (lowering it)
        # and distills a new one from the failure lesson.
        reinforced = next(i for i in instincts.for_capability("build")
                          if i.instinct_id == original.instinct_id)
        self.assertLess(reinforced.confidence, 0.7)
        ledger.close()

    def test_no_instinct_store_unchanged(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        trainer = FleetTrainer(default_fleet(), ledger=ledger, rounds=1)
        report = trainer.train([self._goal()], verifier=_verifier(self._goal().verifier_behaviour))
        self.assertIsInstance(report, TrainingReport)
        ledger.close()

    def test_invalid_instinct_store_rejected(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                         instinct_store="not-a-store")
        ledger.close()


class IterativeWiringTests(unittest.TestCase):
    """Iterative retriever wired into the lesson-retrieval path (S300).

    When an :class:`IterativeRetriever` is supplied, the trainer pulls prior
    failure lessons through the DISPATCH-EVALUATE-REFINE-LOOP instead of the
    single-pass index, so broad queries progressively focus on the most
    relevant lessons.
    """

    def setUp(self) -> None:
        self._dir = tempfile.mkdtemp()
        self._path = os.path.join(self._dir, "train.db")

    def _goal(self, cap="build"):
        return CoordinationEvalCase(
            case_id="train-iter",
            steps=(StepSpec("b1", "build timeout starvation", cap),),
            verifier_behaviour={cap: REFUTED},
        )

    def _seed(self, store, subject, critique, cap="build"):
        claim = ProofClaim(statement=subject, claim_type="logical",
                           confidence=0.5, claim_id=subject)
        report = ProofReport(claim_id=subject, statement=subject, status=REFUTED,
                             score=0.0, suggested_confidence=0.0,
                             verifier_name="test", problems=())
        store.reflect_on_failure(claim, report, agent="amalfi", capability=cap,
                                 reflect=lambda c, r, a, cap: critique)

    def test_iterative_retriever_used_for_lessons(self) -> None:
        from capri_runtime.iterative_retrieval import IterativeRetriever
        ledger = SQLiteSkillLedger(self._path)
        store = ReflectionStore()
        self._seed(store, "build one failed",
                   "the build step timed out on resource starvation", "build")
        self._seed(store, "build two failed",
                   "the build step hit a missing dependency", "build")
        index = ReflectionIndex(store)
        trainer = FleetTrainer(
            default_fleet(), ledger=ledger, rounds=1,
            reflection_store=store, reflection_index=index,
            iterative_retriever=IterativeRetriever(index, max_cycles=3, sufficient=3),
        )
        # The iterative path pulls the starvation lesson for a broad query.
        lessons = trainer._retrieve_lessons(
            "build timeout starvation", capability="build", agent="amalfi")
        self.assertTrue(any("starvation" in lesson for lesson in lessons))
        # And the training completes through the iterative path.
        trainer.train([self._goal()], verifier=_verifier(self._goal().verifier_behaviour),
                      reflect=lambda claim, report, agent, capability: "starved build")
        ledger.close()

    def test_invalid_iterative_retriever_rejected(self) -> None:
        ledger = SQLiteSkillLedger(self._path)
        with self.assertRaises(FleetTrainingError):
            FleetTrainer(default_fleet(), ledger=ledger, rounds=1,
                         iterative_retriever="not-a-retriever")
        ledger.close()


if __name__ == "__main__":
    unittest.main()
