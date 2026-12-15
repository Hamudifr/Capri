#!/usr/bin/env python3
"""Max Swarm Harness — live demo: max mode, full scale.

Runs the max swarm harness at the evolved max-mode contract with a simulated
agent fleet and a simulated proof verifier, then prints the full receipts:

1. Max run — 500 agents, 1000 tasks, parallel dispatch, fully verified.
2. Fail-closed run — one refuted result fails the swarm (1000-1 verified).
3. Max batch — 3 goals through the same fleet in one batch, digest-chained.

Deterministic, offline, stdlib-only:

    python3 scripts/swarm_harness_demo.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from capri_runtime.proof import REFUTED, VERIFIED, ProofClaim, ProofReport
from capri_runtime.swarm import SwarmAgent, SwarmTask
from capri_runtime.swarm_harness import (
    MAX_BATCH_GOALS,
    SwarmHarness,
    SWARM_MAX_AGENTS,
    SWARM_MAX_TASKS,
)


GOAL_ID = "demo-goal-max-swarm"
BATCH_GOALS = 3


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
            responsibilities=(f"responsibility-{i % 32}",),
        )
        for i in range(SWARM_MAX_AGENTS)
    ]


def _tasks(*, refute_last: bool = False) -> list[SwarmTask]:
    tasks = [
        SwarmTask(description=f"sub-task {i:04d}", required_capability="research")
        for i in range(SWARM_MAX_TASKS)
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
        print(f"  {r.task.task_id:>12} | {r.agent_id} | {status}")
    print(f"  ... ({len(receipt.outcome.results)} task lines total)")
    print("=" * 72)


def main() -> None:
    print(f"Building max-mode fleet: {SWARM_MAX_AGENTS} agents "
          f"(max {SWARM_MAX_AGENTS}, cap {MAX_BATCH_GOALS} goals/batch)")
    fleet = _fleet()

    print(f"\n[1/3] Max run — {SWARM_MAX_TASKS} tasks, parallel dispatch\n")
    harness = SwarmHarness()
    harness.register_fleet(fleet)
    receipt = harness.run(
        GOAL_ID, _tasks(), handler=_handler, verifier=_verifier,
    )
    _print_receipt(receipt)
    assert receipt.dispatch_mode == "parallel"
    assert receipt.fleet_size == SWARM_MAX_AGENTS
    assert receipt.task_count == SWARM_MAX_TASKS
    assert receipt.passed, "max run should be fully verified"

    print(f"\n[2/3] Fail-closed run — one refuted result "
          f"({SWARM_MAX_TASKS - 1} verified / 1 refuted)\n")
    harness2 = SwarmHarness()
    harness2.register_fleet(fleet)
    refuted = harness2.run(
        "demo-goal-refuted", _tasks(refute_last=True),
        handler=_handler, verifier=_verifier,
    )
    _print_receipt(refuted)
    assert not refuted.passed, "one refutation must fail the swarm"

    print(f"\n[3/3] Max batch — {BATCH_GOALS} goals, digest-chained\n")
    batch_harness = SwarmHarness()
    batch_harness.register_fleet(fleet)
    batch_goals = [
        (f"demo-batch-goal-{i}", [
            SwarmTask(description=f"b{i}-t{j:04d}", required_capability="research")
            for j in range(SWARM_MAX_TASKS)
        ])
        for i in range(BATCH_GOALS)
    ]
    batch = batch_harness.run_batch(batch_goals, handler=_handler,
                                    verifier=_verifier)
    print("=" * 72)
    print("MAX SWARM HARNESS — BATCH RECEIPT")
    print("=" * 72)
    print(f"goals           : {batch.goal_count}")
    print(f"fleet_size      : {batch.fleet_size} agents")
    print(f"total_tasks     : {batch.total_tasks}")
    print(f"batch status    : {batch.status}")
    print(f"batch digest    : {batch.batch_digest}")
    print(f"batch summary   : {batch.summary()}")
    print("-" * 72)
    for r in batch.receipts:
        print(f"  {r.goal_id:<20} | {r.dispatch_mode} | {r.outcome.status} | "
              f"{r.trace_digest[:16]}…")
    print("=" * 72)
    assert batch.passed, "all batch goals should be verified"

    print("\nOK — max swarm harness demo complete: verified at max mode "
          "(500 agents / 1000 tasks), fail-closed on refutation, "
          "batch-orchestrated, digest-anchored.")


if __name__ == "__main__":
    main()
