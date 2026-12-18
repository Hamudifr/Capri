# Verified Research Pipeline

`capri_runtime/agent_pipeline.py` — the **culminating end-to-end integration**:
the whole Agent Intelligence stack running as one coherent, auditable system,
rather than a collection of parts.

## What it does

`VerifiedResearchPipeline.run()` executes a single goal through every capability
built so far, in order, and returns a `PipelineReport` carrying the full
provenance-tagged trace:

1. **Authorization** — the role-by-operation matrix (`authz_matrix`) gates
   the goal. The pipeline declares its intent (every role must hold authority
   for every operation it performs) as an `expected` grid; the checker
   fails-closed against the policy, so a denied operation is a mismatch and
   the run is **blocked** before anything executes.
2. **Source ingestion** — the registered `source_adapters` turn raw source
   payloads (EDGAR, FRED, BLS, …) into extracted facts.
3. **Fact extraction** — `fact_extraction` normalises raw data into durable
   `ExtractedFact`s in a `FactLedger`.
4. **Consolidation** — `fact_consolidation` builds the knowledge graph
   (neurons + synapses) from the facts.
5. **Proof verification** — `proof` verifies each claim against the fact
   ledger, producing `ProofReport` verdicts.
6. **Swarm dispatch** — `swarm` routes sub-tasks to specialized agents,
   verifies each result, and aggregates the weakest-evidence outcome (never
   inflated).
7. **Skill learning** — `swarm_learning` records the outcome so the swarm
   improves its routing on the next run.
8. **Provenance** — `provenance` chains every stage into a tamper-evident
   `ProvenanceChain` anchored to the result; `verify_chain` confirms it.
9. **Evaluation** — `swarm_eval` runs the swarm against eval cases and
   reports success/verification rates.

## The trust model

The pipeline is **orchestration**: it composes the existing, tested modules
and adds only the wiring. Execution authority and the raw agent handler /
verifier stay **host-supplied** (the same trust model as the swarm and the
agent network). The pipeline **verifies** authorization and provenance — it
does not grant trust. A result is `verified` only when authorization passed,
the provenance chain verifies, and the swarm outcome is verified.

## Usage

```python
from capri_runtime import VerifiedResearchPipeline, SwarmAgent, SwarmTask

pipeline = VerifiedResearchPipeline(
    roles=("analyst",),
    operations=("ingest", "extract", "verify", "dispatch", "learn"),
    grants={"analyst": frozenset(("ingest", "extract", "verify", "dispatch", "learn"))},
)

report = pipeline.run(
    "verify-apple-fy2022",
    actor_id="analyst",
    source_payloads={"sec-edgar": edgar_payload},
    claim_statements={"revenue": {"statement": ..., "subject": ..., "predicate": ..., "value": ...}},
    tasks=[{"description": "summarise revenue", "required_capability": "finance"}],
    fleet=(SwarmAgent("fin-1", "Financial Analyst", frozenset({"finance"}), ()),),
    handler=my_agent_executor,     # host-supplied: (task, agent) -> result text
    verifier=my_verifier,          # host-supplied: (claim, ctx) -> ProofReport
    eval_cases=[EvalCase(...)],
)
assert report.verified   # authorization passed + chain verifies + swarm verified
```

## Testing

`tests/test_agent_pipeline.py` — 14 end-to-end tests: authorization
gating (allowed role runs full flow; denied role is blocked fail-closed with a
still-valid chain), the full stage flow, fact ingestion, proof verification
against the ledger, swarm outcome, provenance chain verification, the
`verified` flag, multi-source runs, bad-payload resilience, evaluation
capture, and input validation.

Run: `python -m unittest tests.test_agent_pipeline`
