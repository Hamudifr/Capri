"""End-to-end max-scale tests for the Verified Research Pipeline with the
max swarm harness wired into the swarm-dispatch stage.

These prove the culminating integration runs at **maximum scale**: a 100-agent
fleet dispatching 200 sub-tasks concurrently through the harness, every result
verified, with the tamper-evident ``SwarmHarnessReceipt`` attached to the
pipeline report and anchored into the provenance chain.
"""
from __future__ import annotations

import re
import unittest

from capri_runtime.agent_pipeline import VerifiedResearchPipeline
from capri_runtime.provenance import verify_chain
from capri_runtime.proof import REFUTED, VERIFIED, ProofClaim, ProofReport
from capri_runtime.swarm import SwarmAgent, SwarmTask
from capri_runtime.swarm_harness import SwarmHarness


ROLES = ("analyst",)
OPERATIONS = ("ingest", "extract", "verify", "dispatch")


def _handler(task: SwarmTask, agent: SwarmAgent) -> str:
    return f"{agent.agent_id}:{task.required_capability}"


def _verifier(claim: ProofClaim, ctx: dict) -> ProofReport:
    """Swarm claims are verified; anything marked REFUTE-ME is refuted."""
    if "task" in ctx or "agent" in ctx:
        if "REFUTE-ME" in claim.statement:
            return ProofReport(
                claim_id=claim.claim_id, statement=claim.statement,
                status=REFUTED, score=0.0, suggested_confidence=0.0,
                verifier_name="pipeline-max-test",
                evidence_used=(), problems=("refuted by test",),
            )
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement,
            status=VERIFIED, score=0.9, suggested_confidence=0.9,
            verifier_name="pipeline-max-test", evidence_used=(), problems=(),
        )
    ledger = ctx.get("ledger")
    known = ledger.get(claim.subject, claim.predicate) if ledger else ()
    if known and claim.value:
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement, status=VERIFIED,
            score=0.9, suggested_confidence=0.9, verifier_name="pipeline-max-test",
            evidence_used=(), problems=(),
        )
    return ProofReport(
        claim_id=claim.claim_id, statement=claim.statement, status="unverifiable",
        score=0.0, suggested_confidence=0.0, verifier_name="pipeline-max-test",
        evidence_used=(), problems=("no evidence",),
    )


def _max_fleet(n: int = 100) -> list[SwarmAgent]:
    return [
        SwarmAgent(
            agent_id=f"agent-{i:03d}", name=f"Max Agent {i:03d}",
            capabilities=frozenset({"research"}),
            responsibilities=(f"responsibility-{i % 16}",),
        )
        for i in range(n)
    ]


def _max_tasks(n: int = 200) -> list[SwarmTask]:
    return [
        SwarmTask(description=f"max sub-task {i:03d}", required_capability="research")
        for i in range(n)
    ]


class MaxSwarmPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fleet = _max_fleet()
        self.tasks = _max_tasks()

    def _run(self, *, harness: SwarmHarness | None) -> object:
        pipeline = VerifiedResearchPipeline(
            ROLES, OPERATIONS,
            grants={"analyst": frozenset(OPERATIONS)},
            swarm_harness=harness,
        )
        return pipeline.run(
            "goal-max-swarm",
            actor_id="analyst",
            tasks=self.tasks,
            fleet=self.fleet,
            handler=_handler,
            verifier=_verifier,
        )

    def test_max_scale_run_verified_with_receipt(self) -> None:
        report = self._run(harness=SwarmHarness())
        receipt = report.swarm_receipt
        self.assertIsNotNone(receipt)
        self.assertEqual(receipt.dispatch_mode, "parallel")
        self.assertEqual(receipt.fleet_size, 100)
        self.assertEqual(receipt.task_count, 200)
        self.assertTrue(receipt.passed)
        self.assertTrue(report.verified)
        self.assertTrue(verify_chain(report.chain))
        stages = {s.stage: s.status for s in report.stages}
        self.assertEqual(stages.get("swarm"), "verified")

    def test_receipt_digest_is_stable_across_runs(self) -> None:
        first = self._run(harness=SwarmHarness()).swarm_receipt
        second = self._run(harness=SwarmHarness()).swarm_receipt
        self.assertEqual(first.trace_digest, second.trace_digest)
        self.assertRegex(first.trace_digest, r"^[0-9a-f]{64}$")

    def test_receipt_is_anchored_in_provenance_chain(self) -> None:
        report = self._run(harness=SwarmHarness())
        dispatch_steps = [
            s for s in report.chain.steps if s.step_type == "dispatch"
        ]
        self.assertEqual(len(dispatch_steps), 1)
        payload = dispatch_steps[0].payload
        self.assertEqual(payload["mode"], "parallel")
        self.assertEqual(payload["digest"], report.swarm_receipt.trace_digest)

    def test_refuted_result_fails_pipeline_fail_closed(self) -> None:
        tasks = _max_tasks(50)
        tasks[-1] = SwarmTask(
            description="REFUTE-ME sub-task", required_capability="research"
        )
        pipeline = VerifiedResearchPipeline(
            ROLES, OPERATIONS,
            grants={"analyst": frozenset(OPERATIONS)},
            swarm_harness=SwarmHarness(),
        )
        report = pipeline.run(
            "goal-max-swarm-refuted", actor_id="analyst", tasks=tasks,
            fleet=self.fleet, handler=_handler, verifier=_verifier,
        )
        self.assertFalse(report.swarm_receipt.passed)
        self.assertEqual(report.swarm_receipt.outcome.status, "failed")
        self.assertFalse(report.verified)

    def test_no_harness_keeps_sequential_dispatch_and_no_receipt(self) -> None:
        report = self._run(harness=None)
        self.assertIsNone(report.swarm_receipt)
        self.assertTrue(report.verified)
        self.assertTrue(verify_chain(report.chain))
        swarm_stages = [s for s in report.stages if s.stage == "swarm"]
        self.assertEqual(swarm_stages[0].status, "verified")
        self.assertNotIn("parallel", swarm_stages[0].detail)


if __name__ == "__main__":
    unittest.main()
