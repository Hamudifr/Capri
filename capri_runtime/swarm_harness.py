"""Max Swarm Harness — parallel sub-agent orchestration at maximum scale.

This is the "max swarm harness mode" layer on top of :mod:`.swarm`. The base
:class:`SwarmDispatcher` routes tasks to specialized agents and verifies each
result, but it dispatches **sequentially**. This module maxes everything out:

- **Parallel sub-agent dispatch** — every task is dispatched to its agent in a
  bounded :class:`~concurrent.futures.ThreadPoolExecutor`, so the full fleet
  runs concurrently instead of one task at a time. The worker count is capped
  to a sane max (never more threads than tasks or agents).
- **Maximum fleet** — registers up to the swarm's max-mode agent limit
  (500 sub-agents), each a specialized agent with its own capability set and
  responsibilities.
- **Maximum task fan-out** — dispatches up to the swarm's max-mode task
  limit (1000 sub-tasks) in one goal, routed to the best-matching agent per
  task.
- **Maximum batch mode** — runs up to 50 goals through the same fleet in one
  batch, each with its own receipt, chained into one batch digest.
- **Verified aggregation** — every result passes the proof layer before it
  counts; the aggregate confidence is the weakest verified evidence, never
  inflated. Fail-closed: a single refuted result fails the whole swarm.
- **Learning loop** — when a :class:`~.swarm_learning.SwarmSkillLedger` is
  attached, routing prefers the agent with the highest proven skill per
  capability, so the swarm improves over successive runs.
- **Full receipt** — every run produces a :class:`SwarmHarnessReceipt` with
  the goal, fleet size, task count, dispatch mode, per-task verdicts, the
  aggregate status/confidence, and a tamper-evident digest of the trace.

The harness is **data-only**: the host supplies the actual agent-execution
handler and the verifier (same trust model as the swarm). The harness owns
parallelism, routing, verification aggregation, and the receipt — never
execution authority. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Callable, Sequence

from .proof import REFUTED, VERIFIED, ProofClaim, ProofReport
from .swarm import (
    SWARM_FAILED,
    SWARM_MAX_AGENTS,
    SWARM_MAX_CAPABILITIES,
    SWARM_MAX_TASKS,
    SWARM_PARTIAL,
    SWARM_STATUSES,
    SWARM_VERIFIED,
    SwarmAgent,
    SwarmDispatcher,
    SwarmError,
    SwarmOutcome,
    SwarmResult,
    SwarmTask,
    task_id_for,
)


# Max-mode bounds. Single source: imported from the swarm contract so the
# harness and the contract can never drift — the harness re-exports them for
# callers that size "max" through this module.

# Parallel dispatch: cap the worker pool so we never spawn more threads than
# there is work. "Everything max" still means bounded — a runaway thread pool
# is not a swarm, it is a resource leak.
MAX_PARALLEL_WORKERS = 64

# Max-mode batch mode: the hard cap on how many goals one batch may run.
MAX_BATCH_GOALS = 50

__all__ = [
    "MAX_PARALLEL_WORKERS",
    "MAX_BATCH_GOALS",
    "SWARM_MAX_AGENTS",
    "SWARM_MAX_CAPABILITIES",
    "SWARM_MAX_TASKS",
    "SwarmHarnessConfig",
    "SwarmHarnessReceipt",
    "SwarmBatchReceipt",
    "SwarmHarness",
]


@dataclass(frozen=True, slots=True)
class SwarmHarnessConfig:
    """Configuration for a max swarm harness run.

    ``max_agents`` / ``max_tasks`` default to the swarm's hard limits so a
    "max" run registers and dispatches as much as the contract allows.
    """

    max_agents: int = SWARM_MAX_AGENTS
    max_tasks: int = SWARM_MAX_TASKS
    max_workers: int = MAX_PARALLEL_WORKERS
    parallel: bool = True

    def __post_init__(self) -> None:
        if self.max_agents < 1 or self.max_agents > SWARM_MAX_AGENTS:
            raise SwarmError("max_agents must be within the swarm agent limit")
        if self.max_tasks < 1 or self.max_tasks > SWARM_MAX_TASKS:
            raise SwarmError("max_tasks must be within the swarm task limit")
        if self.max_workers < 1 or self.max_workers > MAX_PARALLEL_WORKERS:
            raise SwarmError("max_workers must be within the parallel worker limit")


@dataclass(frozen=True, slots=True)
class SwarmHarnessReceipt:
    """The full, tamper-evident record of one max swarm harness run."""

    goal_id: str
    fleet_size: int
    task_count: int
    dispatch_mode: str  # "parallel" | "sequential"
    outcome: SwarmOutcome
    trace_digest: str

    def __post_init__(self) -> None:
        if type(self.goal_id) is not str or not self.goal_id.strip() or len(self.goal_id) > 128:
            raise SwarmError("receipt goal_id is invalid")
        if type(self.fleet_size) is not int or not 0 <= self.fleet_size <= SWARM_MAX_AGENTS:
            raise SwarmError("receipt fleet_size is invalid")
        if type(self.task_count) is not int or not 0 <= self.task_count <= SWARM_MAX_TASKS:
            raise SwarmError("receipt task_count is invalid")
        if self.dispatch_mode not in ("parallel", "sequential"):
            raise SwarmError("receipt dispatch_mode is invalid")
        if type(self.outcome) is not SwarmOutcome:
            raise SwarmError("receipt outcome must be a SwarmOutcome")
        if type(self.trace_digest) is not str or len(self.trace_digest) != 64:
            raise SwarmError("receipt trace_digest must be a 64-char hex digest")

    @property
    def passed(self) -> bool:
        return self.outcome.status == SWARM_VERIFIED

    def summary(self) -> str:
        verified = sum(1 for r in self.outcome.results if r.proof and r.proof.status == VERIFIED)
        refuted = sum(1 for r in self.outcome.results if r.proof and r.proof.status == REFUTED)
        return (
            f"{self.fleet_size} agents · {self.task_count} tasks · {self.dispatch_mode} · "
            f"{self.outcome.status} (conf {self.outcome.aggregate_confidence:.2f}) · "
            f"{verified} verified / {refuted} refuted"
        )


@dataclass(frozen=True, slots=True)
class SwarmBatchReceipt:
    """The full, tamper-evident record of one max-mode batch run.

    One batch runs up to ``MAX_BATCH_GOALS`` goals through the same max
    fleet. Every goal keeps its own :class:`SwarmHarnessReceipt`; the batch
    aggregates them fail-closed and chains all goal digests into one batch
    digest, so tampering with any single goal's record breaks the batch.
    """

    goal_count: int
    fleet_size: int
    total_tasks: int
    status: str  # "verified" | "partial" | "failed"
    receipts: tuple[SwarmHarnessReceipt, ...]
    batch_digest: str

    def __post_init__(self) -> None:
        if type(self.goal_count) is not int or not 1 <= self.goal_count <= MAX_BATCH_GOALS:
            raise SwarmError("batch goal_count is invalid")
        if type(self.fleet_size) is not int or not 0 <= self.fleet_size <= SWARM_MAX_AGENTS:
            raise SwarmError("batch fleet_size is invalid")
        if type(self.total_tasks) is not int or not 0 <= self.total_tasks:
            raise SwarmError("batch total_tasks is invalid")
        if type(self.status) is not str or self.status not in SWARM_STATUSES:
            raise SwarmError("batch status is unsupported")
        if type(self.receipts) is not tuple or len(self.receipts) != self.goal_count:
            raise SwarmError("batch receipts must match goal_count")
        if any(type(r) is not SwarmHarnessReceipt for r in self.receipts):
            raise SwarmError("batch contains an invalid receipt")
        if type(self.batch_digest) is not str or len(self.batch_digest) != 64:
            raise SwarmError("batch_digest must be a 64-char hex digest")

    @property
    def passed(self) -> bool:
        return self.status == SWARM_VERIFIED

    def summary(self) -> str:
        verified = sum(1 for r in self.receipts if r.passed)
        return (
            f"{self.goal_count} goals · {self.fleet_size} agents · "
            f"{self.total_tasks} tasks · batch {self.status} · "
            f"{verified}/{self.goal_count} goals verified · "
            f"digest {self.batch_digest[:12]}"
        )


def _digest(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _trace_lines(outcome: SwarmOutcome) -> list[str]:
    lines = []
    for r in outcome.results:
        proof_status = r.proof.status if r.proof else "none"
        lines.append(
            f"{r.task.task_id}|{r.agent_id or 'unassigned'}|{proof_status}"
        )
    return lines


class SwarmHarness:
    """Max swarm harness: parallel sub-agent dispatch at maximum scale.

    Build a fleet, register agents up to the max, then run a goal: every task
    is routed to its best-matching sub-agent and executed **in parallel**
    through a bounded thread pool. Each result is verified through the proof
    layer before aggregation. The run returns a :class:`SwarmHarnessReceipt`
    carrying the full, digest-anchored trace.
    """

    def __init__(
        self,
        config: SwarmHarnessConfig | None = None,
        skill_ledger: object | None = None,
    ) -> None:
        self.config = config or SwarmHarnessConfig()
        self.dispatcher = SwarmDispatcher(skill_ledger=skill_ledger)
        self._lock = threading.Lock()

    def register_agent(self, agent: SwarmAgent) -> SwarmAgent:
        """Register a sub-agent, bounded by the configured max fleet size."""
        with self._lock:
            if len(self.dispatcher.agents()) >= self.config.max_agents:
                raise SwarmError("max swarm fleet size reached")
            return self.dispatcher.register_agent(agent)

    def register_fleet(self, agents: Sequence[SwarmAgent]) -> tuple[SwarmAgent, ...]:
        """Register a batch of sub-agents (capped at the max fleet size)."""
        registered: list[SwarmAgent] = []
        for agent in agents:
            if len(registered) >= self.config.max_agents:
                break
            registered.append(self.register_agent(agent))
        return tuple(registered)

    def agents(self) -> tuple[SwarmAgent, ...]:
        with self._lock:
            return self.dispatcher.agents()

    def _dispatch_one(
        self,
        index: int,
        task: SwarmTask,
        goal_id: str,
        handler: Callable[[SwarmTask, SwarmAgent], str],
        verifier: Callable[[ProofClaim, dict], ProofReport],
    ) -> SwarmResult:
        """Route one task to its best agent, execute, and verify it.

        Mirrors the base dispatcher's per-task logic so the verification
        boundary is identical whether dispatch is parallel or sequential.
        """
        task = SwarmTask(
            task.description, task.required_capability,
            task.task_id or task_id_for(goal_id, index, task.required_capability),
        )
        with self._lock:
            agent = self.dispatcher._best_agent(task)
        if agent is None:
            return SwarmResult(task, None, "", None)
        raw = handler(task, agent)
        claim = ProofClaim(
            statement=f"{agent.name} completed: {task.description}"[:4000],
            claim_type="logical",
            confidence=0.5,
            source=agent.agent_id,
            subject=task.required_capability,
            predicate="completed",
            value=raw[:4000],
        )
        report = verifier(claim, {"task": task, "agent": agent})
        return SwarmResult(task, agent.agent_id, raw, report)

    def run(
        self,
        goal_id: str,
        tasks,
        *,
        handler: Callable[[SwarmTask, SwarmAgent], str],
        verifier: Callable[[ProofClaim, dict], ProofReport],
    ) -> SwarmHarnessReceipt:
        """Run a goal through the max swarm harness and return a receipt.

        ``tasks`` may be a single :class:`SwarmTask` or a sequence, capped at
        the configured max task count. Dispatch is parallel by default; pass
        ``config.parallel = False`` to fall back to sequential dispatch.
        """
        if type(goal_id) is not str or not goal_id.strip() or len(goal_id) > 128:
            raise SwarmError("goal_id is invalid")
        if isinstance(tasks, SwarmTask):
            tasks = (tasks,)
        tasks = tuple(tasks)
        if len(tasks) > self.config.max_tasks:
            raise SwarmError("too many swarm tasks for max harness")
        if any(type(t) is not SwarmTask for t in tasks):
            raise SwarmError("all tasks must be SwarmTask")
        if not callable(handler) or not callable(verifier):
            raise SwarmError("handler and verifier must be callable")

        if self.config.parallel and len(tasks) > 1:
            results = self._dispatch_parallel(goal_id, tasks, handler, verifier)
            mode = "parallel"
        else:
            results = [
                self._dispatch_one(i, t, goal_id, handler, verifier)
                for i, t in enumerate(tasks)
            ]
            mode = "sequential"

        # Aggregate identically to the base dispatcher: fail-closed, weakest
        # verified evidence, never inflated.
        verified_confidences: list[float] = []
        any_refuted = False
        any_unassigned = False
        any_non_verified = False
        for r in results:
            if r.agent_id is None:
                any_unassigned = True
                continue
            if r.proof is None:
                any_non_verified = True
            elif r.proof.status == VERIFIED:
                verified_confidences.append(r.proof.suggested_confidence)
            elif r.proof.status == REFUTED:
                any_refuted = True
                any_non_verified = True

        if any_refuted:
            status = SWARM_FAILED
            aggregate = 0.0
        elif any_unassigned or any_non_verified:
            status = SWARM_PARTIAL
            aggregate = min(verified_confidences) if verified_confidences else 0.0
        else:
            status = SWARM_VERIFIED
            aggregate = min(verified_confidences) if verified_confidences else 0.0

        outcome = SwarmOutcome(
            goal_id=goal_id,
            results=tuple(results),
            status=status,
            aggregate_confidence=round(aggregate, 3),
        )

        trace = "\n".join(_trace_lines(outcome))
        digest = _digest(trace)

        return SwarmHarnessReceipt(
            goal_id=goal_id,
            fleet_size=len(self.agents()),
            task_count=len(tasks),
            dispatch_mode=mode,
            outcome=outcome,
            trace_digest=digest,
        )

    def run_batch(
        self,
        goals: Sequence[tuple[str, Sequence[SwarmTask] | SwarmTask]],
        *,
        handler: Callable[[SwarmTask, SwarmAgent], str],
        verifier: Callable[[ProofClaim, dict], ProofReport],
    ) -> SwarmBatchReceipt:
        """Run up to ``MAX_BATCH_GOALS`` goals through the max swarm.

        ``goals`` is a sequence of ``(goal_id, tasks)`` pairs. Every goal runs
        through the full max-harness path — parallel dispatch, verification,
        fail-closed aggregation — and produces its own receipt. The batch
        aggregates fail-closed (any failed goal fails the batch, any partial
        goal makes it partial) and chains all goal digests into one
        ``batch_digest``.
        """
        if type(goals) is not tuple and type(goals) is not list:
            raise SwarmError("goals must be a sequence")
        goals = tuple(goals)
        if len(goals) > MAX_BATCH_GOALS:
            raise SwarmError("too many goals for a max batch")
        for goal_id, tasks in goals:
            if type(goal_id) is not str or not goal_id.strip() or len(goal_id) > 128:
                raise SwarmError("goal_id is invalid")
            if isinstance(tasks, SwarmTask):
                tasks = (tasks,)
            tasks = tuple(tasks)
            if len(tasks) > self.config.max_tasks:
                raise SwarmError("too many swarm tasks for max harness")
            if any(type(t) is not SwarmTask for t in tasks):
                raise SwarmError("all tasks must be SwarmTask")
        if not callable(handler) or not callable(verifier):
            raise SwarmError("handler and verifier must be callable")

        receipts = tuple(
            self.run(goal_id, tasks, handler=handler, verifier=verifier)
            for goal_id, tasks in goals
        )

        if any(r.outcome.status == SWARM_FAILED for r in receipts):
            status = SWARM_FAILED
        elif any(r.outcome.status == SWARM_PARTIAL for r in receipts):
            status = SWARM_PARTIAL
        else:
            status = SWARM_VERIFIED

        chained = "\n".join(r.trace_digest for r in receipts)
        return SwarmBatchReceipt(
            goal_count=len(receipts),
            fleet_size=len(self.dispatcher.agents()),
            total_tasks=sum(r.task_count for r in receipts),
            status=status,
            receipts=receipts,
            batch_digest=_digest(chained),
        )

    def _dispatch_parallel(
        self,
        goal_id: str,
        tasks: tuple[SwarmTask, ...],
        handler: Callable[[SwarmTask, SwarmAgent], str],
        verifier: Callable[[ProofClaim, dict], ProofReport],
    ) -> list[SwarmResult]:
        """Dispatch all tasks concurrently through a bounded thread pool.

        Results are collected in task order (not completion order) so the
        trace is deterministic and the receipt is reproducible.
        """
        workers = min(self.config.max_workers, len(tasks))
        results: list[SwarmResult | None] = [None] * len(tasks)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            future_to_index = {
                pool.submit(self._dispatch_one, i, t, goal_id, handler, verifier): i
                for i, t in enumerate(tasks)
            }
            for future in as_completed(future_to_index):
                idx = future_to_index[future]
                results[idx] = future.result()
        return [r for r in results if r is not None]
