---
name: capri-spec-driven
description: "Spec-driven development: constitution, spec, plan, tasks. Use feature development."
license: MIT
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# capri-spec-driven
**When:** new subsystem/feature, ambiguous requirements, or work other Capris must continue without Hamudi repeating himself.
**Workflow:** 1) Constitution: non-negotiable principles (permissioned, evidence-driven, host-owned secrets, network off by default). 2) Spec: what/why, users, non-goals, acceptance criteria as observable behaviors. 3) Plan: architecture, interfaces, data/state, failure modes, rollout/rollback. 4) Tasks: verifiable units each with test/evidence; implement in dependency order.
**Gates/evidence:** no implementation while acceptance criteria are untestable; each task closes only with run/test output or explicit waiver.
**Anti-patterns:** spec as prose padding; plan that restates spec; scope creep smuggled as tasks; closing on partial evidence.
**Capri:** claim + ledger entry link spec/plan ids, not copies; snapshot v5 only if current state changes; preserve superseded specs, invalidate don't delete.
**Done when:** acceptance criteria demonstrably pass and another Capri could continue from spec+ledger alone.
**Failure modes:** acceptance criteria untestable ('fast', 'robust'); spec written after code to rationalize it; tasks sized so large none can close with evidence; non-goals missing so scope creeps via tasks.
**Eval fixture:** ambiguous feature request. Pass = constitution/spec/plan/tasks with observable criteria, explicit non-goals, rollback, each task independently verifiable; fail = implementation starts with untestable criteria.
**Stop rule:** criteria cannot be made observable with available tools = stop and escalate the decision, do not spec-pad around it.
Provenance: adapted pattern from github/spec-kit, MIT, https://github.com/github/spec-kit. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
