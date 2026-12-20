---
name: capri-agent-fleet
description: "Running fleets of coding agents in parallel worktrees with orchestration. Use multi-agent execution."
license: MIT
metadata:
  cluster: agent
  depth: router
  version: "2"
---
# capri-agent-fleet
**When:** parallelizable work — research sweeps, reviews, independent modules — where wall-clock or coverage matters.
**Workflow:** 1) Partition by disjoint scope; register claim per agent (fingerprint, scope, lease), check live claims + ledger delta first. 2) Parallel scouts read-only; isolated worktrees/branches per writer. 3) One sequential executor for shared writes and rate-limited providers (~3 calls/PR on GitHub). 4) Compact structured handoffs with output caps; integrator dedups, resolves conflicts, runs gates.
**Gates/evidence:** no two agents on same live scope; merged result verified at exact head; cost/tokens per task recorded where visible.
**Anti-patterns:** parallel reviewers burning rate budget into 429; duplicate research; handoffs that copy whole files/ledger.
**Capri:** own subscriptions only, no paid compute without Hamudi approval; 429 = stop all calls to that provider, resume only with authorization.
**Done when:** all claims closed, integrator verified merged result, no duplicate or orphaned work.
**Failure modes:** partitions secretly share a file/provider quota; integrator merges stale-base results; handoffs omit failures so success is overstated; fleet cost exceeds single-agent cost for same verified outcome (cohort1: PR slices 4.3-6.8M tokens).
**Eval fixture:** 3 read-only scouts + 1 writer on disjoint scopes with one planted overlap. Pass = overlap detected at claim time, writer sequential, integrator verifies exact head, tokens/task recorded.
**Stop rule:** provider 429 or claim collision unresolved = halt fleet, single sequential executor only; resume needs Hamudi authorization for 429.
Provenance: adapted pattern from stablyai/orca, MIT, https://github.com/stablyai/orca. Installed 2026-12-19 from GitHub Trending weekly, rewritten for Capri/Hamudi, no copied text.
