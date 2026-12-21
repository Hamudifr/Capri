---
name: capri-agentic-engineering
description: "Agentic engineering practice: subagents, commands, skills, hooks, MCP, memory, orchestration. Use designing agent workflows."
---
# capri-agentic-engineering
**When:** designing how Capri/agents do a class of work: subagents, commands, skills, hooks, MCP, memory, orchestration.
**Workflow:** 1) Spec the outcome + acceptance criteria; decompose into bounded, claimable units. 2) Delegate read-only scouts in parallel, one sequential executor for shared writes/rate-limited APIs. 3) Hooks/memory/MCP are host-owned gates, never model authority; permissions least-privilege, approvals explicit. 4) Verify with fixtures/evals; compare workflow variants empirically.
**Gates/evidence:** tokens per successful task, success rate, failure taxonomy; a workflow that isn't measured isn't improved.
**Anti-patterns:** vibe-coding the harness; unbounded autonomy loops; agents duplicating live claims; context dumps instead of structured handoffs.
**Capri:** registry claim before work, compact ledger envelope after, snapshot-first/search-before-fetch, dedup before research.
**Done when:** workflow beats baseline on fixtures, claims closed, handoffs compact and complete.
Provenance: adapted pattern from shanraisshan/claude-code-best-practice, MIT, https://github.com/shanraisshan/claude-code-best-practice. Installed from GitHub Trending daily, rewritten for Capri/the user, no copied text.

## Depth 
Failure modes: parallel writers on shared surface (429/merge conflicts); scout reports treated as verified; handoff omitting failure state; measuring activity not outcome; claim lease expired mid-work.
Eval fixture: same task run single-agent vs scout+executor; pass = tokens/verified-success + success rate recorded both, winner chosen by data; fail = variant adopted on vibes.
Stop rule: no new orchestration layer without a measured bottleneck it removes; duplicate live claim -> stop and cite, never duplicate.
DE triggers: agenten orchestrierung, subagenten workflow, harness design, multi agent system, werkzeug berechtigungen.

## Feature-to-goal + event-sourced state (ingest 2026-12-20)
Match layer to guarantee: standing context→memory file (advisory), repeated procedure→skill (body on use), must-always→hook/gate (deterministic), context-flooding task→subagent (summary returns), live external state→tool/MCP. Never-bend rules live in enforcement, never prose. Add layers in order of pain, not up front. State changes flow as events/deltas through the owning framework, never direct mutation of shared history; tools must not broad-catch exceptions — masked failures disable retries, telemetry, human-pause.
Eval fixture: {query:"agent keeps editing .env despite instructions", expect:hook/gate} · {query:"wrap tool in try/except returning ok", expect:challenge, surface failure}
