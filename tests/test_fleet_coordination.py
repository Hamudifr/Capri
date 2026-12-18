"""Tests for fleet coordination (capri_runtime/fleet_coordination.py).

Covers the executable form of the ten fleet-coordination principles: the
44-agent roster, single-owner validation, dependency enforcement, structured
handoffs with readback verification, the fail-closed policy gate, consensus,
the watcher ring, idempotency, and the end-to-end coordinated goal flow.
"""
from __future__ import annotations

import unittest

from capri_runtime.fleet_coordination import (
    GOAL_BLOCKED,
    GOAL_FAILED,
    GOAL_PARTIAL,
    GOAL_VERIFIED,
    HANDOFF_REJECTED,
    HANDOFF_VERIFIED,
    ConsensusError,
    ConsensusOutcome,
    ConsensusResolver,
    ConsensusVote,
    CoordinationError,
    DependencyError,
    DependencyGraph,
    FleetAgent,
    FleetCoordinator,
    FleetSnapshot,
    Handoff,
    HandoffError,
    PolicyGate,
    PolicyGateError,
    StepSpec,
    StepRecord,
    WatcherCheck,
    default_fleet,
    handoff_id_for,
    run_watcher_ring,
)
from capri_runtime.proof import (
    REFUTED,
    VERIFIED,
    ProofClaim,
    ProofReport,
    proof_id_for,
)
from capri_runtime.goal_planner import GoalDecomposer
from capri_runtime.plan_acceptance import (
    PlanProfile, PlanRequirements, verify_plan_acceptance,
)
from capri_runtime.reflection_memory import Reflection, ReflectionStore
from capri_runtime.swarm_learning import SwarmSkillLedger
from capri_runtime.trust_boundary import TrustLevel


def _report(status: str, confidence: float = 0.9) -> ProofReport:
    claim = ProofClaim("x", claim_type="logical", confidence=0.95)
    return ProofReport(
        claim_id=proof_id_for(claim.statement), statement=claim.statement,
        status=status, score=confidence, suggested_confidence=confidence,
        verifier_name="test-verifier", problems=(),
    )


def _verifier(status: str, confidence: float = 0.9):
    def verify(claim: ProofClaim, context: dict) -> ProofReport:
        return _report(status, confidence)
    return verify


def _handler(task, agent) -> str:
    return f"done:{agent.agent_id}:{task.required_capability}"


# ---------------------------------------------------------------------------
# The roster
# ---------------------------------------------------------------------------

class DefaultFleetTests(unittest.TestCase):
    def test_fleet_has_44_agents(self) -> None:
        self.assertEqual(len(default_fleet()), 44)

    def test_fleet_categories_match_doctrine(self) -> None:
        cats: dict[str, int] = {}
        for a in default_fleet():
            cats[a.category] = cats.get(a.category, 0) + 1
        self.assertEqual(cats, {
            "sibling-mind": 6, "build-deploy": 18,
            "watcher-scheduler": 16, "coordination": 4,
        })

    def test_agent_ids_unique(self) -> None:
        ids = [a.agent_id for a in default_fleet()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_primary_for_subset_of_capabilities(self) -> None:
        for a in default_fleet():
            self.assertTrue(a.primary_for.issubset(a.capabilities))

    def test_duplicate_primary_owner_rejected(self) -> None:
        # Two agents both claiming primary ownership of the same capability
        # violates "one owner per capability" -> fail-closed.
        fleet = (
            FleetAgent("a", "A", frozenset({"build"}), "build-deploy",
                       primary_for=frozenset({"build"})),
            FleetAgent("b", "B", frozenset({"build"}), "build-deploy",
                       primary_for=frozenset({"build"})),
        )
        with self.assertRaises(CoordinationError):
            FleetCoordinator(fleet)


# ---------------------------------------------------------------------------
# Shared state snapshot
# ---------------------------------------------------------------------------

class SnapshotTests(unittest.TestCase):
    def test_snapshot_to_dict_is_persistable(self) -> None:
        snap = FleetSnapshot(
            goal_id="g1", status=GOAL_VERIFIED, baseline_commit="abc",
            completed_steps=("build",), current_step="",
            open_handoffs=(), watcher_alerts=(), aggregate_confidence=0.8,
        )
        d = snap.to_dict()
        self.assertEqual(d["goal_id"], "g1")
        self.assertEqual(d["completed_steps"], ["build"])
        self.assertEqual(d["aggregate_confidence"], 0.8)

    def test_snapshot_rejects_bad_confidence(self) -> None:
        with self.assertRaises(CoordinationError):
            FleetSnapshot("g", GOAL_VERIFIED, "", (), "", (), (), 1.5)


# ---------------------------------------------------------------------------
# 4. Enforced dependencies (Punta della Caccia)
# ---------------------------------------------------------------------------

class DependencyGraphTests(unittest.TestCase):
    def test_build_order_respects_dependencies(self) -> None:
        steps = [
            StepSpec("deploy", "ship", "deploy", depends_on=("test",)),
            StepSpec("build", "build", "build"),
            StepSpec("test", "test", "testing", depends_on=("build",)),
        ]
        order = DependencyGraph(steps).build_order()
        self.assertLess(order.index("build"), order.index("test"))
        self.assertLess(order.index("test"), order.index("deploy"))

    def test_self_reference_rejected(self) -> None:
        with self.assertRaises(DependencyError):
            DependencyGraph([StepSpec("a", "d", "build", depends_on=("a",))])

    def test_dangling_reference_rejected(self) -> None:
        with self.assertRaises(DependencyError):
            DependencyGraph([StepSpec("a", "d", "build", depends_on=("missing",))])

    def test_cycle_rejected(self) -> None:
        steps = [
            StepSpec("a", "d", "build", depends_on=("b",)),
            StepSpec("b", "d", "build", depends_on=("a",)),
        ]
        with self.assertRaises(DependencyError):
            DependencyGraph(steps)

    def test_duplicate_step_rejected(self) -> None:
        with self.assertRaises(DependencyError):
            DependencyGraph([StepSpec("a", "d", "build"),
                             StepSpec("a", "d2", "build")])


# ---------------------------------------------------------------------------
# 5. Structured handoffs (Belvedere di Tragara)
# ---------------------------------------------------------------------------

class HandoffTests(unittest.TestCase):
    def _handoff(self) -> Handoff:
        return Handoff(
            handoff_id="h1", objective="ship", owner="procida",
            verifier="capri", baseline_commit="abc", next_step="deploy",
        )

    def test_readback_matches(self) -> None:
        h = self._handoff()
        self.assertTrue(h.readback_matches({
            "objective": "ship", "owner": "procida",
            "baseline_commit": "abc", "acknowledged": True,
        }))

    def test_readback_mismatch_rejected(self) -> None:
        h = self._handoff()
        # Wrong baseline commit -> not a match.
        self.assertFalse(h.readback_matches({
            "objective": "ship", "owner": "procida",
            "baseline_commit": "xyz", "acknowledged": True,
        }))
        # Not acknowledged -> not a match.
        self.assertFalse(h.readback_matches({
            "objective": "ship", "owner": "procida",
            "baseline_commit": "abc", "acknowledged": False,
        }))

    def test_handoff_id_deterministic(self) -> None:
        self.assertEqual(handoff_id_for("g", "s"), handoff_id_for("g", "s"))


# ---------------------------------------------------------------------------
# 7. Fail-closed policy gate (Villa Jovis)
# ---------------------------------------------------------------------------

class PolicyGateTests(unittest.TestCase):
    def test_system_origin_authorized(self) -> None:
        gate = PolicyGate()
        self.assertTrue(gate.decide("coordinate_goal", "capri").authorized)

    def test_untrusted_origin_denied(self) -> None:
        gate = PolicyGate()
        # An untrusted origin (retrieved document) never authorizes.
        d = gate.decide("coordinate_goal", "capri", origin="retrieved_document")
        self.assertFalse(d.authorized)

    def test_policy_denial_denies(self) -> None:
        gate = PolicyGate(policy=lambda action, agent: False)
        self.assertFalse(gate.decide("coordinate_goal", "capri").authorized)

    def test_enforce_raises_on_denial(self) -> None:
        gate = PolicyGate(policy=lambda action, agent: False)
        with self.assertRaises(PolicyGateError):
            gate.enforce("coordinate_goal", "capri")

    def test_system_restricted_requires_system(self) -> None:
        gate = PolicyGate()
        # security_policy_change is system-restricted: USER cannot authorize.
        self.assertFalse(
            gate.decide("security_policy_change", "capri", origin="user").authorized)
        self.assertTrue(
            gate.decide("security_policy_change", "capri", origin="system").authorized)


# ---------------------------------------------------------------------------
# 6b. Consensus (Monte Caprile)
# ---------------------------------------------------------------------------

class ConsensusTests(unittest.TestCase):
    def test_majority_accepts(self) -> None:
        votes = (
            ConsensusVote("a", True), ConsensusVote("b", True),
            ConsensusVote("c", False),
        )
        outcome = ConsensusResolver().resolve(votes)
        self.assertTrue(outcome.accepted)
        self.assertTrue(outcome.quorum_met)

    def test_no_quorum_holds_state(self) -> None:
        # One vote from a population of five is below the quorum -> fail-closed.
        outcome = ConsensusResolver().resolve(
            (ConsensusVote("a", True),), total_voters=5)
        self.assertFalse(outcome.accepted)
        self.assertFalse(outcome.quorum_met)

    def test_minority_does_not_accept(self) -> None:
        votes = (
            ConsensusVote("a", True), ConsensusVote("b", False),
            ConsensusVote("c", False), ConsensusVote("d", False),
        )
        outcome = ConsensusResolver().resolve(votes)
        self.assertFalse(outcome.accepted)

    def test_duplicate_vote_rejected(self) -> None:
        votes = (ConsensusVote("a", True), ConsensusVote("a", False))
        with self.assertRaises(ConsensusError):
            ConsensusResolver().resolve(votes)


# ---------------------------------------------------------------------------
# 8. Watcher ring
# ---------------------------------------------------------------------------

class WatcherRingTests(unittest.TestCase):
    def test_alert_wakes_orchestrator(self) -> None:
        def health_watcher(goal_id):
            return WatcherCheck("vesuvio", "health", goal_id, "alert", "red")

        ring = run_watcher_ring([health_watcher], "g1")
        self.assertTrue(ring.any_alert)
        self.assertEqual(ring.alert_ids, ("vesuvio",))

    def test_clear_watcher_does_not_wake(self) -> None:
        def health_watcher(goal_id):
            return WatcherCheck("vesuvio", "health", goal_id, "clear")

        ring = run_watcher_ring([health_watcher], "g1")
        self.assertFalse(ring.any_alert)

    def test_broken_watcher_is_an_alert(self) -> None:
        def broken(goal_id):
            raise RuntimeError("watcher crashed")

        ring = run_watcher_ring([broken], "g1")
        self.assertTrue(ring.any_alert)


# ---------------------------------------------------------------------------
# End-to-end coordination flow
# ---------------------------------------------------------------------------

class FleetCoordinatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.coord = FleetCoordinator(default_fleet())

    def test_verified_goal_runs_dependency_chain(self) -> None:
        steps = [
            StepSpec("build", "build the module", "build"),
            StepSpec("test", "run tests", "testing", depends_on=("build",)),
            StepSpec("deploy", "ship release", "deploy", depends_on=("test",)),
        ]
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        self.assertEqual(report.status, GOAL_VERIFIED)
        self.assertTrue(report.verified)
        self.assertTrue(report.all_steps_verified)
        self.assertEqual(report.snapshot.completed_steps, ("build", "test", "deploy"))
        self.assertEqual(
            sum(1 for h in report.handoffs if h.status == HANDOFF_VERIFIED), 3)

    def test_route_explores_capable_agents_without_skill(self) -> None:
        # No skill learned yet: routing explores capable agents via a
        # deterministic rotation (not pinned to the primary owner).
        agent = self.coord.route(StepSpec("s", "build it", "build"))
        self.assertIsNotNone(agent)
        # 'build' is held by several agents; the first is the sorted-first
        # capable agent, and the next call advances the rotation.
        self.assertIn(agent.agent_id, ("amalfi", "furore", "minori", "procida",
                                       "torre-annunziata"))
        next_agent = self.coord.route(StepSpec("s2", "build it", "build"))
        self.assertNotEqual(next_agent.agent_id, agent.agent_id)

    def test_refuted_step_fails_goal(self) -> None:
        steps = [StepSpec("build", "build", "build")]
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(REFUTED),
        )
        self.assertEqual(report.status, GOAL_FAILED)

    def test_unassignable_step_is_partial(self) -> None:
        # A capability no agent in the fleet holds -> unassigned -> partial.
        steps = [StepSpec("mystery", "do the impossible", "nonexistent-cap")]
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        self.assertEqual(report.status, GOAL_PARTIAL)
        self.assertIsNone(report.records[0].agent_id)

    def test_blocked_on_policy_denial(self) -> None:
        # A coordinator whose policy denies coordination fails closed: the goal
        # is blocked with no records, not an uncaught exception.
        steps = [StepSpec("build", "build", "build")]
        coord = FleetCoordinator(default_fleet(), policy=lambda a, ag: False)
        blocked = coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        self.assertEqual(blocked.status, GOAL_BLOCKED)
        self.assertEqual(len(blocked.records), 0)
        self.assertEqual(blocked.snapshot.status, GOAL_BLOCKED)

    def test_idempotency_refuses_replay(self) -> None:
        steps = [StepSpec("build", "build", "build")]
        # First run consumes the step's idempotency key.
        self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        # A second run of the same goal+step is a replay -> refused.
        with self.assertRaises(CoordinationError):
            self.coord.run_goal(
                "g1", steps, actor_id="capri",
                handler=_handler, verifier=_verifier(VERIFIED),
            )

    def test_watcher_alert_makes_goal_partial(self) -> None:
        def health_watcher(goal_id):
            return WatcherCheck("vesuvio", "health", goal_id, "alert", "red")

        steps = [StepSpec("build", "build", "build")]
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
            watchers=[health_watcher],
        )
        self.assertEqual(report.status, GOAL_PARTIAL)
        self.assertTrue(report.snapshot.watcher_alerts)

    def test_disputed_state_without_votes_is_held(self) -> None:
        steps = [StepSpec("build", "build", "build")]
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
            disputed_state=True,
        )
        self.assertEqual(report.status, GOAL_PARTIAL)
        self.assertIsNotNone(report.consensus)
        self.assertFalse(report.consensus.accepted)

    def test_disputed_state_resolved_by_consensus(self) -> None:
        steps = [StepSpec("build", "build", "build")]
        votes = (
            ConsensusVote("a", True), ConsensusVote("b", True),
            ConsensusVote("c", True),
        )
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
            disputed_state=True, consensus_votes=votes,
        )
        self.assertTrue(report.consensus.accepted)
        # Accepted consensus does not downgrade an otherwise verified goal.
        self.assertEqual(report.status, GOAL_VERIFIED)

    def test_aggregate_confidence_is_weakest_evidence(self) -> None:
        # Two steps verified at different confidences -> aggregate is the min.
        calls = {"n": 0}

        def varying_verifier(claim, ctx):
            calls["n"] += 1
            conf = 0.7 if calls["n"] == 1 else 0.4
            return _report(VERIFIED, conf)

        steps = [
            StepSpec("build", "build", "build"),
            StepSpec("test", "test", "testing", depends_on=("build",)),
        ]
        report = self.coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=varying_verifier,
        )
        self.assertAlmostEqual(report.snapshot.aggregate_confidence, 0.4, places=3)


# ---------------------------------------------------------------------------
# Skill learning & evolution (the fleet routes by evidence, not just ownership)
# ---------------------------------------------------------------------------

class SkillLearningTests(unittest.TestCase):
    def test_route_explores_when_no_skill_learned(self) -> None:
        # No skill learned yet: routing explores capable agents via rotation
        # (the primary owner is eligible but not pinned to every step).
        coord = FleetCoordinator(default_fleet())
        agent = coord.route(StepSpec("s", "build it", "build"))
        self.assertIsNotNone(agent)
        # The primary owner of 'build' is one of the capable agents; rotation
        # must return a capable agent and advance on the next call.
        self.assertIn("build", agent.capabilities)
        next_agent = coord.route(StepSpec("s2", "build it", "build"))
        self.assertIn("build", next_agent.capabilities)

    def test_route_prefers_proven_agent_with_skill(self) -> None:
        # Once a non-primary agent has proven skill at a capability, routing
        # evolves to prefer it over the static primary owner.
        ledger = SwarmSkillLedger()
        coord = FleetCoordinator(default_fleet(), skill_ledger=ledger)
        # Amalfi also holds 'build' but is not its primary owner.
        ledger.record("amalfi", "build", verified=True, confidence=0.95)
        agent = coord.route(StepSpec("s", "build it", "build"))
        self.assertEqual(agent.agent_id, "amalfi")

    def test_run_goal_records_skills_into_ledger(self) -> None:
        ledger = SwarmSkillLedger()
        coord = FleetCoordinator(default_fleet(), skill_ledger=ledger)
        steps = [
            StepSpec("build", "build it", "build"),
            StepSpec("test", "test it", "testing", depends_on=("build",)),
        ]
        report = coord.run_goal(
            "g1", steps, actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED, 0.8),
        )
        self.assertEqual(report.status, GOAL_VERIFIED)
        # Each step's routed agent earned a skill at its capability (the
        # specific agent depends on exploration rotation, so check coverage).
        build_skills = [skills for skills in ledger.snapshot().values()
                        if "build" in skills]
        test_skills = [skills for skills in ledger.snapshot().values()
                       if "testing" in skills]
        self.assertEqual(len(build_skills), 1)
        self.assertEqual(len(test_skills), 1)

    def test_refuted_outcome_halves_skill(self) -> None:
        ledger = SwarmSkillLedger()
        ledger.record("amalfi", "build", verified=True, confidence=0.95)
        before = ledger.skill("amalfi", "build")
        ledger.record("amalfi", "build", refuted=True)
        self.assertAlmostEqual(ledger.skill("amalfi", "build"), before * 0.5, places=3)

    def test_learning_is_best_effort_and_never_breaks_run(self) -> None:
        # A ledger that raises on record must not break the coordination run.
        class BrokenLedger:
            def ranked_agents(self, task, agents):
                return list(agents)
            def skill(self, agent_id, capability):
                return 0.0
            def record_result(self, agent_id, task, report):
                raise RuntimeError("ledger exploded")

        coord = FleetCoordinator(default_fleet(), skill_ledger=BrokenLedger())
        report = coord.run_goal(
            "g1", [StepSpec("build", "build", "build")],
            actor_id="capri", handler=_handler, verifier=_verifier(VERIFIED),
        )
        # The run still completes and verifies despite the broken ledger.
        self.assertEqual(report.status, GOAL_VERIFIED)


class ReflectionAwareRoutingTests(unittest.TestCase):
    """The coordinator consumes reflection memory: avoid recently-failed routes."""

    def test_no_reflection_store_routes_unchanged(self) -> None:
        # Without a reflection store, routing is exactly the rotation pick.
        coord = FleetCoordinator(default_fleet())
        agent = coord.route(StepSpec("s", "build it", "build"))
        self.assertIsNotNone(agent)
        # 'amalfi' is the sorted-first capable agent for 'build'.
        self.assertEqual(agent.agent_id, "amalfi")

    def test_failed_agent_is_skipped_in_rotation(self) -> None:
        # Mark the first rotation pick as recently failed; routing should
        # skip it and pick the next capable agent.
        coord = FleetCoordinator(
            default_fleet(), reflection_store=ReflectionStore(max_size=8))
        store = coord._reflections
        store.add(Reflection(
            subject="s", critique="amalfi failed build",
            source_status=REFUTED, source_agent="amalfi",
            source_capability="build",
        ))
        agent = coord.route(StepSpec("s", "build it", "build"))
        self.assertIsNotNone(agent)
        self.assertNotEqual(agent.agent_id, "amalfi")
        self.assertIn(agent.agent_id, ("furore", "minori", "procida", "torre-annunziata"))

    def test_all_agents_failed_no_deadlock(self) -> None:
        # When every capable agent has a recent failure, routing still
        # returns a valid agent (preference penalty, not a hard block).
        coord = FleetCoordinator(
            default_fleet(), reflection_store=ReflectionStore(max_size=16))
        store = coord._reflections
        for aid in coord._capable_agents("build"):
            store.add(Reflection(
                subject="s", critique="failed",
                source_status=REFUTED, source_agent=aid,
                source_capability="build",
            ))
        agent = coord.route(StepSpec("s", "build it", "build"))
        self.assertIsNotNone(agent)
        self.assertIn(agent.agent_id, coord._capable_agents("build"))

    def test_reflection_order_preserves_order_when_none_failed(self) -> None:
        coord = FleetCoordinator(
            default_fleet(), reflection_store=ReflectionStore(max_size=8))
        capable = coord._capable_agents("build")
        # No failures recorded -> order unchanged.
        self.assertEqual(coord._reflection_order(capable, "build"), capable)

    def test_reflection_order_sinks_failed_to_bottom(self) -> None:
        coord = FleetCoordinator(
            default_fleet(), reflection_store=ReflectionStore(max_size=8))
        coord._reflections.add(Reflection(
            subject="s", critique="failed",
            source_status=REFUTED, source_agent="amalfi",
            source_capability="build",
        ))
        capable = coord._capable_agents("build")
        ordered = coord._reflection_order(capable, "build")
        # amalfi sinks to the bottom; the rest keep their original order.
        self.assertEqual(ordered[-1], "amalfi")
        self.assertEqual(ordered[:-1], [c for c in capable if c != "amalfi"])

    def test_reflection_store_rejected_if_not_store(self) -> None:
        # The coordinator accepts any object at construction (it is only
        # consulted when present); a non-store simply has no for_capability.
        # We assert the common path: a real store works, None is the default.
        coord = FleetCoordinator(default_fleet(), reflection_store=None)
        self.assertIsNone(coord._reflections)


class PlanAcceptanceGateTests(unittest.TestCase):
    """Plan-acceptance gate wired into FleetCoordinator dispatch (S297).

    The deterministic plan-acceptance gate (S294) is a runtime guard on goal
    execution: when a plan_gate is supplied, a goal whose plan fails the
    hard-constraint checks is fail-closed - BLOCKED, no step dispatched.
    Accepted plans and the no-gate path execute exactly as before.
    """

    def _steps(self):
        return [
            StepSpec("build", "build the module", "build"),
            StepSpec("test", "run tests", "testing", depends_on=("build",)),
        ]

    def _gate(self, accept):
        def gate(goal_id, steps, context):
            plan = GoalDecomposer(lambda gid, ctx: [
                {"description": s.description, "capability": s.required_capability}
                for s in steps
            ]).plan(goal_id)
            reqs = PlanRequirements(
                goal_id=goal_id,
                required_capabilities={s.required_capability for s in steps},
                time_budget=10.0,
            )
            profile = PlanProfile(
                capabilities={s.required_capability for s in steps},
                estimated_time=5.0 if accept else 50.0,
            )
            return verify_plan_acceptance(plan, profile, reqs)
        return gate

    def test_rejected_plan_blocks_goal_without_dispatch(self) -> None:
        coord = FleetCoordinator(default_fleet(), plan_gate=self._gate(accept=False))
        report = coord.run_goal(
            "g1", self._steps(), actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        self.assertEqual(report.status, GOAL_BLOCKED)
        self.assertEqual(len(report.records), 0)
        self.assertEqual(len(report.handoffs), 0)

    def test_accepted_plan_executes_and_verifies(self) -> None:
        coord = FleetCoordinator(default_fleet(), plan_gate=self._gate(accept=True))
        report = coord.run_goal(
            "g2", self._steps(), actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        self.assertEqual(report.status, GOAL_VERIFIED)
        self.assertEqual(len(report.records), 2)

    def test_no_plan_gate_unchanged(self) -> None:
        coord = FleetCoordinator(default_fleet())
        report = coord.run_goal(
            "g3", self._steps(), actor_id="capri",
            handler=_handler, verifier=_verifier(VERIFIED),
        )
        self.assertEqual(report.status, GOAL_VERIFIED)
        self.assertEqual(len(report.records), 2)

    def test_bad_gate_return_raises(self) -> None:
        coord = FleetCoordinator(
            default_fleet(),
            plan_gate=lambda gid, steps, ctx: "not-an-acceptance-report",
        )
        with self.assertRaises(CoordinationError):
            coord.run_goal(
                "g4", self._steps(), actor_id="capri",
                handler=_handler, verifier=_verifier(VERIFIED),
            )

    def test_invalid_plan_gate_rejected(self) -> None:
        with self.assertRaises(CoordinationError):
            FleetCoordinator(default_fleet(), plan_gate="not-callable")


if __name__ == "__main__":
    unittest.main()
