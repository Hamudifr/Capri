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

## Skill learning — a swarm that improves

`capri_runtime/swarm_learning.py` adds long-horizon self-improvement. A
`SwarmSkillLedger` tracks per-`(agent, capability)` skill confidence, updated
from each dispatch result's proof:

- **verified** → skill rises toward the reported confidence (first proven result
  sets it; later ones use a bounded EMA capped at the observed confidence).
- **refuted** → skill halves (evidence against the agent).
- **unverified / partial** → no change (absence of proof is not proof).

Skills are per-`(agent, capability)`, so a generalist proven at `code` does not
inflate its `math` skill. Pass a ledger to `SwarmDispatcher(skill_ledger=...)`
and routing switches from capability-only to **skill-preferring**: among agents
that have the required capability, the one with the highest proven skill wins
(ties → most capabilities → smallest id). Call `combine_learning(ledger, outcome)`
after a dispatch to feed the round back in. The swarm therefore gets better the
more verified work it does — without any manual tuning.

## Evaluation & reliability

`capri_runtime/swarm_eval.py` turns the swarm into a measurable system,
operationalising the Agent Evaluation & Reliability Engineering doctrine
(Notion): explicit denominators, distinct measures, injected-failure cases,
and baseline comparison — never one opaque score, never fabricated numbers.

`SwarmEvaluator(fleet).run(cases, baseline=...)` runs a fleet over
`EvalCase`s. Each case scripts a verifier behaviour per capability
(`verified` / `partial` / `refuted` / `unverifiable`); a task whose
capability no agent holds is dispatched unassigned (the injected
"unavailable tool" failure mode). The resulting `EvalReport` reports:

- **task-level success rate** — fraction of dispatched tasks that verified;
- **swarm-level verified rate** — fraction of cases whose whole swarm verified;
- **failure-cause breakdown** — refuted / unassigned / partial / unverifiable,
  each with a raw count;
- **baseline delta** — swarm verified rate minus a supplied baseline (only
  meaningful on the same cases and conditions).

It is deterministic and offline, so reliability is measured against
controlled failure modes rather than luck.

## Testing

`tests/test_swarm.py` — 38 offline tests covering agent/task validation,
capability routing (match / no-match / most-capable / tie), verification
aggregation (verified / partial / failed), weakest-confidence bounding,
multi-agent dispatch, and bounds.

`tests/test_swarm_eval.py` — 22 offline tests covering case validation, counting of each failure mode, per-task vs swarm rates, baseline delta, and determinism.

`tests/test_swarm_learning.py` — 27 offline tests covering skill updates
(verified / refuted / no-op, isolation, never-inflate ceiling), ranking, and
dispatcher integration (the ledger drives routing after learning).

Run: `python -m unittest tests.test_swarm tests.test_swarm_learning tests.test_swarm_eval`
