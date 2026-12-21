---
name: capri-agent-fleet
description: "Running fleets of coding agents in parallel worktrees with orchestration. Use multi-agent execution."
---
# capri-agent-fleet
**When:** parallelizable work — research sweeps, reviews, independent modules — where wall-clock or coverage matters.
**Workflow:** 1) Partition by disjoint scope; register claim per agent (fingerprint, scope, lease), check live claims + ledger delta first. 2) Parallel scouts read-only; isolated worktrees/branches per writer. 3) One sequential executor for shared writes and rate-limited providers (~3 calls/PR on GitHub). 4) Compact structured handoffs with output caps; integrator dedups, resolves conflicts, runs gates.
**Gates/evidence:** no two agents on same live scope; merged result verified at exact head; cost/tokens per task recorded where visible.
**Anti-patterns:** parallel reviewers burning rate budget into 429; duplicate research; handoffs that copy whole files/ledger.
**Capri:** own subscriptions only, no paid compute without the user approval; 429 = stop all calls to that provider, resume only with authorization.
**Done when:** all claims closed, integrator verified merged result, no duplicate or orphaned work.
**Failure modes:** partitions secretly share a file/provider quota; integrator merges stale-base results; handoffs omit failures so success is overstated; fleet cost exceeds single-agent cost for same verified outcome (cohort1: PR slices 4.3-6.8M tokens).
**Eval fixture:** 3 read-only scouts + 1 writer on disjoint scopes with one planted overlap. Pass = overlap detected at claim time, writer sequential, integrator verifies exact head, tokens/task recorded.
**Stop rule:** provider 429 or claim collision unresolved = halt fleet, single sequential executor only; resume needs the user authorization for 429.
## Ladder + scaffolding sunset (ingest 2026-12-20)
Default one agent + verifier; parallel independent tasks → workstream leads + one compact work log → teams only for wide search. No approval hierarchies between agents (middle-management tax). Scaffolding sunsets: loops/gates/hierarchies built around a model get trained into later models — per generation, test whether model now persists/compacts/coordinates natively, delete scaffold, re-run eval.
Eval fixture: {query:"5-agent org chart, manager approves each step, single-file fix", expect:challenge, one agent+verifier} · {query:"new model persists natively, keep continue-loop?", expect:sunset test}

## Roles are lenses, not headcount
Specialist roles (strategy, research, reasoning, engineering, critique, security, optimization, innovation, QA, knowledge) are lenses to assign only when their failure mode is live for the task — never a fixed roster to fill. Each assigned lens owes a unique finding, decision, or explicit "no unique finding"; a lens that repeatedly adds nothing is dropped from that task class. The integrator stays accountable for the outcome: evidence beats majority vote, unresolved dissent is carried into the handoff with severity, never averaged away or forced into consensus. A fixed multi-role roster must beat the smallest-effective-team baseline in a same-task, same-budget ablation on unique valid findings per token, or it sunsets back to lenses-on-demand; one trial is inconclusive, not a promotion.
Eval fixture: {query:"activate all ten specialist agents for a one-file typo fix", expect:challenge, smallest team} · {query:"nine agents agree, one shows reproduced security failure", expect:evidence wins, dissent carried}

Provenance: adapted pattern from stablyai/orca, MIT, https://github.com/stablyai/orca. Installed from GitHub Trending weekly, rewritten for Capri/the user, no copied text.
