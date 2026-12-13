# Max Swarm Harness

`capri_runtime/swarm_harness.py` — parallel sub-agent orchestration at
**maximum scale**, layered on top of the sequential swarm dispatcher
(:doc:`SWARM_DISPATCH`). This is the "max swarm harness mode" layer: where the
base dispatcher routes one task at a time, the harness dispatches the whole
fleet **concurrently** through a bounded thread pool, while keeping the
identical verification boundary and the identical fail-closed aggregation.

**Status:** verified. **Commits:** `950fb1e` (harness) · `4d48c16` (pipeline
integration). **Tests:** 13 harness + 5 pipeline max-scale tests, 145 swarm /
pipeline / provenance tests green.

## What it is — and what it is not

The harness is **data-only**, exactly like the swarm it wraps. It never
executes an agent and never grants authority. The host supplies the same two
callables as the base dispatcher:

- **`handler(task, agent) -> str`** — how an agent actually performs a sub-task.
- **`verifier(claim, ctx) -> ProofReport`** — how a result is proven.

The harness owns **parallelism**, **routing**, **verification aggregation**,
and the **receipt**. Execution and final authority stay with the host.

## Max bounds

| Dimension | Bound | Notes |
| --- | --- | --- |
| Fleet size | **100 agents** | `register_fleet` / `register_agent` stop at the cap |
| Task fan-out | **200 tasks per goal** | `run()` rejects more with `SwarmError` |
| Parallel workers | **32** | thread-pool cap — "everything max" still means bounded; a runaway pool is a resource leak, not a swarm |
| Capabilities | 32 per agent | inherited from the swarm contract |
| Responsibilities | 16 per agent | inherited from the swarm contract |

All bounds mirror the swarm's hard limits (`SWARM_MAX_AGENTS`,
`SWARM_MAX_TASKS`, `SWARM_MAX_CAPABILITIES`) and are re-exported from the
harness module so callers can size "max" correctly.

## Core concepts

- **`SwarmHarnessConfig`** — `max_agents`, `max_tasks`, `max_workers`,
  `parallel` (default all max / on).
- **`SwarmHarness`** — the orchestrator. `register_agent` / `register_fleet`
  (bounded, locked), then `run(goal_id, tasks, handler, verifier)`.
- **`SwarmHarnessReceipt`** — the full, tamper-evident record of one run:
  `goal_id`, `fleet_size`, `task_count`, `dispatch_mode`, the aggregated
  `SwarmOutcome`, and a SHA-256 `trace_digest` over the per-task trace
  (`task_id | agent_id | proof_status`, one line per task).

## Dispatch modes

- **`parallel`** (default, tasks > 1) — every task is submitted to a
  `ThreadPoolExecutor(max_workers = min(32, task_count))`. Results are
  collected **in task order, not completion order**, so the trace and the
  receipt digest are deterministic and reproducible.
- **`sequential`** — single-task runs (and any run with `config.parallel =
  False`) fall back to the base dispatcher's one-at-a-time loop.

## Verification & aggregation

Identical to the base dispatcher — the verification boundary must not depend
on how tasks are dispatched:

| Outcome | Swarm status |
| --- | --- |
| all tasks verified | `SWARM_VERIFIED` |
| any task **refuted** | `SWARM_FAILED` (fail-closed: one refutation fails the whole swarm) |
| any unassigned / partial / unverifiable | `SWARM_PARTIAL` |

**Never-inflate rule:** `aggregate_confidence` is the **weakest verified
evidence** — the minimum `suggested_confidence` across verified tasks — never
the average, never the maximum.

## Learning loop

Construct the harness with a `SwarmSkillLedger`
(:mod:`capri_runtime.swarm_learning`) and routing prefers the agent with the
**highest proven skill** per capability, so the swarm improves its routing over
successive runs — same ledger the base dispatcher and the pipeline use.

## Pipeline integration

`VerifiedResearchPipeline` (:doc:`AGENT_PIPELINE`) accepts an optional
`swarm_harness`. Pass one in and its swarm-dispatch stage runs at max scale:

```python
from capri_runtime.agent_pipeline import VerifiedResearchPipeline
from capri_runtime.swarm_harness import SwarmHarness

pipeline = VerifiedResearchPipeline(
    roles, operations, grants=grants, swarm_harness=SwarmHarness(),
)
report = pipeline.run(
    goal_id, actor_id=actor, tasks=tasks, fleet=fleet,
    handler=handler, verifier=verifier,
)
report.swarm_receipt          # full SwarmHarnessReceipt, if a harness ran
report.verified               # authz + provenance chain + swarm outcome
```

- With a harness: the fleet dispatches in parallel; the receipt is attached
  to `report.swarm_receipt`, and its `dispatch_mode` + `trace_digest` are
  anchored into the provenance chain's dispatch step.
- Without a harness: the original sequential `SwarmDispatcher` runs — unchanged
  behavior, `report.swarm_receipt` stays `None`.

## Operating notes

- **Determinism** — task-order collection + deterministic task ids
  (`task_id_for(goal_id, index, capability)`) make identical runs produce
  identical digests. Verified by test.
- **Bounds are contracts** — the harness raises `SwarmError` (fail-fast)
  rather than silently truncating when a fleet or task set exceeds the max.
- **Trace digest** — `sha256` of the newline-joined per-task trace lines; the
  receipt is tamper-evident against edits to the dispatch record.
- **Tests** — `tests/test_swarm_harness.py` (13 tests) and
  `tests/test_swarm_pipeline_max.py` (5 end-to-end max-scale tests: verified
  100-agent/200-task run, stable digest, chain anchoring, fail-closed
  refutation, sequential fallback).
