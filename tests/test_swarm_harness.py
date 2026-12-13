"""Tests for the max swarm harness (capri_runtime.swarm_harness).

Verifies: parallel sub-agent dispatch, max fleet/task scaling, deterministic
ordering, verified aggregation (weakest evidence, never inflated), fail-closed
behavior on refuted/unassigned tasks, receipt integrity, and the sequential
fallback. Stdlib-only unittest, deterministic, offline.
"""
import unittest

from capri_runtime.proof import ProofClaim, ProofReport, REFUTED, VERIFIED
from capri_runtime.swarm import SwarmAgent, SwarmError, SwarmTask
from capri_runtime.swarm_harness import (
    MAX_PARALLEL_WORKERS,
    SWARM_MAX_AGENTS,
    SWARM_MAX_TASKS,
    SwarmHarness,
    SwarmHarnessConfig,
    SwarmHarnessReceipt,
)


def make_agent(agent_id, caps):
    return SwarmAgent(agent_id=agent_id, name=agent_id, capabilities=frozenset(caps))


def make_task(desc, cap, task_id=""):
    return SwarmTask(description=desc, required_capability=cap, task_id=task_id)


def verified_report(claim, ctx, confidence=0.9):
    return ProofReport(
        claim_id=claim.claim_id or "claim-verified",
        statement=claim.statement,
        status=VERIFIED,
        score=confidence,
        suggested_confidence=confidence,
        verifier_name="test-verifier",
        evidence_used=("evidence://test",),
    )


def refuted_report(claim, ctx):
    return ProofReport(
        claim_id=claim.claim_id or "claim-refuted",
        statement=claim.statement,
        status=REFUTED,
        score=0.0,
        suggested_confidence=0.0,
        verifier_name="test-verifier",
        evidence_used=(),
        problems=("refuted",),
    )


class SwarmHarnessTests(unittest.TestCase):
    def _handler(self, task, agent):
        return f"{agent.agent_id} did {task.description}"

    def _verifier_factory(self, fail_descs=()):
        def verifier(claim, ctx):
            if any(d in claim.statement for d in fail_descs):
                return refuted_report(claim, ctx)
            return verified_report(claim, ctx, confidence=0.8)
        return verifier

    def test_parallel_dispatch_verified(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["build", "verify"]))
        harness.register_agent(make_agent("a2", ["research", "verify"]))
        tasks = [make_task(f"t{i}", "build" if i % 2 == 0 else "research") for i in range(10)]
        receipt = harness.run("goal-1", tasks, handler=self._handler, verifier=self._verifier_factory())
        self.assertIsInstance(receipt, SwarmHarnessReceipt)
        self.assertEqual(receipt.dispatch_mode, "parallel")
        self.assertTrue(receipt.passed)
        self.assertEqual(receipt.fleet_size, 2)
        self.assertEqual(receipt.task_count, 10)
        self.assertEqual(receipt.outcome.status, "verified")
        # all tasks assigned and verified
        self.assertTrue(all(r.agent_id is not None for r in receipt.outcome.results))
        self.assertTrue(all(r.proof and r.proof.status == VERIFIED for r in receipt.outcome.results))

    def test_max_fleet_and_tasks(self):
        config = SwarmHarnessConfig()
        harness = SwarmHarness(config=config)
        # register the max fleet
        agents = [make_agent(f"agent-{i}", ["cap"]) for i in range(SWARM_MAX_AGENTS)]
        registered = harness.register_fleet(agents)
        self.assertEqual(len(registered), SWARM_MAX_AGENTS)
        # dispatch the max tasks
        tasks = [make_task(f"task-{i}", "cap") for i in range(SWARM_MAX_TASKS)]
        receipt = harness.run("max-goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        self.assertEqual(receipt.fleet_size, SWARM_MAX_AGENTS)
        self.assertEqual(receipt.task_count, SWARM_MAX_TASKS)
        self.assertTrue(receipt.passed)

    def test_fleet_over_max_rejected(self):
        harness = SwarmHarness()
        for i in range(SWARM_MAX_AGENTS):
            harness.register_agent(make_agent(f"a{i}", ["cap"]))
        with self.assertRaises(SwarmError):
            harness.register_agent(make_agent("overflow", ["cap"]))

    def test_tasks_over_max_rejected(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task(f"t{i}", "cap") for i in range(SWARM_MAX_TASKS + 1)]
        with self.assertRaises(SwarmError):
            harness.run("too-many", tasks, handler=self._handler, verifier=self._verifier_factory())

    def test_refuted_fails_swarm_fail_closed(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task("good-one", "cap"), make_task("bad-one", "cap")]
        receipt = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory(fail_descs=["bad-one"]))
        self.assertEqual(receipt.outcome.status, "failed")
        self.assertEqual(receipt.outcome.aggregate_confidence, 0.0)
        self.assertFalse(receipt.passed)

    def test_unassigned_task_partial(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["build"]))
        tasks = [make_task("build-task", "build"), make_task("missing-cap", "research")]
        receipt = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        self.assertEqual(receipt.outcome.status, "partial")
        self.assertFalse(receipt.passed)
        # the unassigned task has no agent
        unassigned = [r for r in receipt.outcome.results if r.agent_id is None]
        self.assertEqual(len(unassigned), 1)

    def test_aggregate_is_weakest_verified(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task("t0", "cap"), make_task("t1", "cap"), make_task("t2", "cap")]
        # verifier returns varying confidence
        confs = iter([0.5, 0.9, 0.7])
        def verifier(claim, ctx):
            return verified_report(claim, ctx, confidence=next(confs))
        receipt = harness.run("goal", tasks, handler=self._handler, verifier=verifier)
        # aggregate = weakest verified = 0.5, never inflated
        self.assertAlmostEqual(receipt.outcome.aggregate_confidence, 0.5, places=3)

    def test_sequential_fallback(self):
        config = SwarmHarnessConfig(parallel=False)
        harness = SwarmHarness(config=config)
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task(f"t{i}", "cap") for i in range(5)]
        receipt = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        self.assertEqual(receipt.dispatch_mode, "sequential")
        self.assertTrue(receipt.passed)

    def test_single_task_is_sequential(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        receipt = harness.run("goal", make_task("one", "cap"), handler=self._handler, verifier=self._verifier_factory())
        self.assertEqual(receipt.dispatch_mode, "sequential")
        self.assertEqual(receipt.task_count, 1)

    def test_receipt_digest_deterministic(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task(f"t{i}", "cap") for i in range(6)]
        r1 = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        r2 = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        self.assertEqual(r1.trace_digest, r2.trace_digest)
        self.assertEqual(len(r1.trace_digest), 64)

    def test_result_order_matches_task_order(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task(f"task-{i}", "cap", task_id=f"tid-{i}") for i in range(8)]
        receipt = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        # parallel dispatch must preserve task order in the results
        ids = [r.task.task_id for r in receipt.outcome.results]
        self.assertEqual(ids, [f"tid-{i}" for i in range(8)])

    def test_max_workers_bounded(self):
        config = SwarmHarnessConfig(max_workers=4)
        self.assertEqual(config.max_workers, 4)
        # invalid worker count rejected
        with self.assertRaises(SwarmError):
            SwarmHarnessConfig(max_workers=MAX_PARALLEL_WORKERS + 1)
        with self.assertRaises(SwarmError):
            SwarmHarnessConfig(max_workers=0)

    def test_summary_format(self):
        harness = SwarmHarness()
        harness.register_agent(make_agent("a1", ["cap"]))
        tasks = [make_task("t0", "cap"), make_task("t1", "cap")]
        receipt = harness.run("goal", tasks, handler=self._handler, verifier=self._verifier_factory())
        summary = receipt.summary()
        self.assertIn("1 agents", summary)
        self.assertIn("2 tasks", summary)
        self.assertIn("parallel", summary)
        self.assertIn("verified", summary)


if __name__ == "__main__":
    unittest.main()
