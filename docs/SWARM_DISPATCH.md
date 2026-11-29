# Agent Swarm Dispatch

`capri_runtime/swarm.py` — routing a goal's sub-tasks to specialized agents and
verifying every result before aggregating. This is the **"swarm of agents doing
real work"** layer of the Agent Intelligence Vision (§6), and it composes
directly on the foundation stack: extraction → consolidation → graph →
retrieve → claim → **verify** → **dispatch**.

## What it is — and what it is not

The swarm is **data-only**. It never executes an agent or grants authority. The
host supplies two callables:

- **`handler(task, agent) -> str`** — how an agent actually performs a sub-task.
- **`verifier(claim, ctx) -> ProofReport`** — how a result is proven (the
  :mod:`capri_runtime.proof` layer).

The dispatcher owns **routing**, **evidence aggregation**, and the **trust
boundary**. Execution and final authority stay with the host — the same model the
rest of the runtime uses.

## Core concepts

- **`SwarmAgent`** — a specialized agent in the fleet: `agent_id`, `name`,
  `capabilities` (frozenset), and optional `responsibilities`.
- **`SwarmTask`** — a sub-task of a goal, keyed by a `required_capability`.
- **`SwarmResult`** — one task's dispatch outcome: the task, the chosen agent,
  the raw outcome text, and its `ProofReport` (or `None` if unassigned).
- **`SwarmOutcome`** — the aggregated result: `status`, `aggregate_confidence`,
  and the per-task `results`.

## Routing

`SwarmDispatcher._best_agent` selects the agent that has the task's
`required_capability`. Among eligible agents it prefers the one with the most
capabilities (most capable specialist); ties break by the smallest `agent_id`
for determinism. A task with no capable agent is dispatched **unassigned** and
leaves the swarm **partial**.

## Verification & aggregation

Every assigned task is run through the host verifier and the result must pass:

| Outcome | Swarm status |
| --- | --- |
| all tasks verified | `SWARM_VERIFIED` |
| any task **refuted** | `SWARM_FAILED` |
| any unassigned / partial / unverifiable | `SWARM_PARTIAL` |

**Never-inflate rule (inherited from the proof layer):** `aggregate_confidence`
is the **weakest verified task's** `suggested_confidence` — never the average,
never the max. A refuted task forces the swarm to `failed` with confidence `0.0`.
A swarm is only `verified` when every dispatched task's evidence supports it.

## Connection to the foundation

The dispatcher builds a `ProofClaim` (`claim_type="logical"`, `subject` =
required capability) per task and hands it to the verifier. A natural host
verifier checks the outcome against the knowledge graph produced by
:mod:`capri_runtime.fact_consolidation` — so a swarm claim can be verified
against the provenance-tagged fact foundation, and a contradicting known fact
refutes it. This is how the swarm stays honest: **routing is cheap, evidence is
the gate**.

## Testing

`tests/test_swarm.py` — 38 offline tests covering agent/task validation,
capability routing (match / no-match / most-capable / tie), verification
aggregation (verified / partial / failed), weakest-confidence bounding,
multi-agent dispatch, and bounds.

Run: `python -m unittest tests.test_swarm`
