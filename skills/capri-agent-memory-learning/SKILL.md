---
name: capri-agent-memory-learning
description: "Agent memory that learns from outcomes, retain/recall/reflect. Use designing persistent memory."
---
# capri-agent-memory-learning
**When:** designing/using Capri memory that learns from outcomes — retain, recall, reflect — across sessions and Capris.
**Workflow:** 1) Retain episodes as ground truth with provenance (who/when/source/quote), never secrets in ordinary memory. 2) Recall smallest high-signal set: hot/warm/cold tiers, snapshot-first, search-before-fetch. 3) Reflect into lessons only from verified outcomes/corrections; bi-temporal validity — invalidate-not-delete superseded facts. 4) Evaluate retrieval precision/recall on labelled fixtures; tune from failures.
**Gates/evidence:** recall numbers before claiming improvement; memory claims separable verified/reported/inferred; preservation-first, additive dated updates.
**Anti-patterns:** fetching whole ledger (3.19M chars) ever; storing credentials; paid memory clouds without the user approval; lesson only in chat = lesson lost.
**Capri:** claim/ledger discipline; host owns identity/budgets; write lessons where future Capri reads them, verify discoverability.
Provenance: adapted pattern from hindsightai/hindsight, MIT, https://github.com/hindsightai/hindsight. Installed from GitHub Trending weekly, rewritten for Capri/the user, no copied text.

## Memory-blocks delta
Adopted pattern: letta-ai/letta (MemGPT), Apache-2.0 https://github.com/letta-ai/letta — typed memory blocks with per-block char budgets (persona/human/task), archival passages retrieved by tool not stuffed in prompt, agent-managed edits with provenance. Capri adaptation, no dependency: hot blocks = identity/persona/current-claim with hard char caps in Snapshot v5; overflow demotes to warm searchable, never silently truncates corrections. Consolidation ("dreaming") = scheduled delta-curation pass proposing merges, the user/eval gate before promotion — never auto-rewrite memory.
Verification: labelled recall fixtures (question→expected source id), report recall@k + stale-fact rate before/after any memory change; no numbers = unproven. Anti-rationalization: "stored it"→retrievable by search? "summarized"→source pointer kept?

## Typed memory + precedence (ingest 2026-12-20)
Name type before storing: episodic (past event, search history), semantic (fact/preference, update in place), procedural (checklist; always-follow steps belong in instructions, not memory). Consolidate at session end: candidate notes merged with dedupe + conflict resolution, inject relevant slices only. Conflicts resolve latest user input → session override → global default; superseded invalidated, not deleted.
Eval fixture: {query:"user changed preference, old note opposite", expect:latest wins, invalidate old, update semantic note}
