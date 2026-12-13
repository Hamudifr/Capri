#!/usr/bin/env python3
"""Max Swarm Harness — live demo: 100 agents, 200 tasks, parallel dispatch.

Runs the max swarm harness at full scale with a simulated agent fleet and a
simulated proof verifier, then prints the full receipt. Also shows the
fail-closed path (one refuted result fails the swarm) so the verification
boundary is visible in the output.

Deterministic, offline, stdlib-only:

    python3 scripts/swarm_harness_demo.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from capri_runtime.proof import REFUTED, VERIFIED, ProofClaim, ProofReport
from capri_runtime.swarm import SwarmAgent, SwarmTask
from capri_runtime.swarm_harness import SwarmHarness


GOAL_ID = "demo-goal-max-swarm"
FLEET_SIZE = 100
TASK_COUNT = 200


def _handler(task: SwarmTask, agent: SwarmAgent) -> str:
    """Simulated agent work: the agent's raw result for its sub-task."""
    return f"{agent.agent_id} completed {task.task_id}"


def _verifier(claim: ProofClaim, ctx: dict) -> ProofReport:
    """Simulated proof: every claim verified at confidence 0.9, unless the
    task description says REFUTE-ME (used by the fail-closed demo)."""
    if claim.statement.endswith("REFUTE-ME"):
        return ProofReport(
            claim_id=claim.claim_id, statement=claim.statement,
            status=REFUTED, score=0.0, suggested_confidence=0.0,
            verifier_name="demo-verifier",
            evidence_used=(), problems=("simulated refutation",),
        )
    return ProofReport(
        claim_id=claim.claim_id, statement=claim.statement,
        status=VERIFIED, score=0.9, suggested_confidence=0.9,
        verifier_name="demo-verifier", evidence_used=(), problems=(),
    )


def _fleet() -> list[SwarmAgent]:
    return [
        SwarmAgent(
            agent_id=f"agent-{i:03d}", name=f"Max Agent {i:03d}",
            capabilities=frozenset({"research"}),
            responsibilities=(f"responsibility-{i % 16}",),
        )
        for i in range(FLEET_SIZE)
    ]


def _tasks(*, refute_last: bool = False) -> list[SwarmTask]:
    tasks = [
        SwarmTask(description=f"sub-task {i:03d}", required_capability="research")
        for i in range(TASK_COUNT)
    ]
    if refute_last:
        tasks[-1] = SwarmTask(
            description="REFUTE-ME", required_capability="research"
        )
    return tasks


def _print_receipt(receipt) -> None:
    print("=" * 72)
    print("MAX SWARM HARNESS — RECEIPT")
    print("=" * 72)
    print(f"goal_id         : {receipt.goal_id}")
    print(f"fleet_size      : {receipt.fleet_size} agents")
    print(f"task_count      : {receipt.task_count} tasks")
    print(f"dispatch_mode   : {receipt.dispatch_mode}")
    print(f"status          : {receipt.outcome.status}")
    print(f"aggregate_conf  : {receipt.outcome.aggregate_confidence:.3f}")
    print(f"trace_digest    : {receipt.trace_digest}")
    print(f"receipt summary : {receipt.summary()}")
    print("-" * 72)
    for r in receipt.outcome.results[:5]:
        status = r.proof.status if r.proof else "none"
        print(f"  {r.task.task_id:>8} | {r.agent_id} | {status}")
    print(f"  ... ({len(receipt.outcome.results)} task lines total)")
    print("=" * 72)


def main() -> None:
    print(f"Building max fleet: {FLEET_SIZE} agents")
    fleet = _fleet()

    print(f"\n[1/2] Max run — {TASK_COUNT} tasks, parallel dispatch\n")
    harness = SwarmHarness()
    harness.register_fleet(fleet)
    receipt = harness.run(
        GOAL_ID, _tasks(), handler=_handler, verifier=_verifier,
    )
    _print_receipt(receipt)
    assert receipt.dispatch_mode == "parallel"
    assert receipt.fleet_size == FLEET_SIZE
    assert receipt.task_count == TASK_COUNT
    assert receipt.passed, "max run should be fully verified"

    print("\n[2/2] Fail-closed run — one refuted result\n")
    harness2 = SwarmHarness()
    harness2.register_fleet(fleet)
    refuted = harness2.run(
        "demo-goal-refuted", _tasks(refute_last=True),
        handler=_handler, verifier=_verifier,
    )
    _print_receipt(refuted)
    assert not refuted.passed, "one refutation must fail the swarm"

    print("\nOK — max swarm harness demo complete: verified at max scale,")
    print("fail-closed on refutation, digest-anchored receipt.")


if __name__ == "__main__":
    main()
