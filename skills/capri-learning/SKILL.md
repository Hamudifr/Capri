---
name: capri-learning
description: "Fast learning/memory: capture-extract-verify-index-retrieve-review, hot/warm/cold tiers, spaced review."
license: own
metadata:
  cluster: memory
  depth: workflow
  version: "2"
---
# Capri Learning — fast learning, fast memory

## Hamudi rule: learn by doing + researching (2026-12-20, very important)
"always do, learn by doing, and researching, very important" — after the arena-branch lesson. Always learn from every event/task: (1) do the work, don't theorize only; (2) research before claiming knowledge — references, internet, GitHub (license-gated), Notion, memory search first; (3) check evidence with eyes/tools, score honestly; (4) record the lesson where future-me retrieves it (skill + memory + Notion ledger), replacing old mistake info with improved info, never deleting history; (5) prove improvement by eval/verdict/retrieval test — saying "learned" without a recorded rule + discoverability check is not learning. Applies to every topic, not one project.

## The loop: capture, extract, verify, index, retrieve, review
- Capture raw episodes first (ledger entry, transcript pointer, PR comment). Episodes are ground truth; summaries are rebuildable views. Never let a summary be the sole copy of evidence.
- Extract atomic facts/lessons with provenance: source id, date, verified/reported/inferred, validity window (valid_at, invalid_at when superseded). Invalidate, don't delete, when facts change (Graphiti bi-temporal pattern).
- Verify before promoting: a lesson enters a skill only after it changed an outcome or Hamudi corrected it. Unverified lessons stay in daily memory marked inferred.
- Index for retrieval: stable ids, task fingerprints, keywords Hamudi actually uses. If future-me cannot find it by search, it does not exist.
- Retrieve first, always: search memory/ledger/registry before research or asking Hamudi to repeat. Delta-only session start.
- Review spaced: re-test key lessons at expanding intervals (next session, +3d, +2w) by retrieval practice — recall the rule before reading it. Lessons that fail recall get rewritten shorter or merged. Cap active lessons; merge/revise/drop, never grow unbounded (Evo-Harness hard budgets).

## Memory tiers (MemGPT/Letta pattern, adapted)
- Hot (in context): identity, persona, current claim, Snapshot v5 pointer, active gates. Keep tiny, cache-stable, no volatile timestamps in prefix.
- Warm (searchable): MEMORY.md, skills, protocol, gap inventory. Load bodies only when task matches (progressive disclosure, ~100 tokens metadata per skill).
- Cold (archival): daily notes, ledger hub, triage packets, raw episodes. Search, never fetch whole.
- Promotion: cold to warm on repeated retrieval; warm to hot only for current task. Eviction: hot to warm at task boundary via compaction envelope.

## Compression rules
- Smallest high-signal token set (Anthropic context engineering). Context rot is real: excess degrades recall.
- Compact at boundaries: decisions, state, blockers, ids, next step, pointers to raw evidence.
- Observation masking: replace stale tool outputs with placeholders; keep last few results verbatim.
- Deterministic extraction in code; LLM judgment only where needed. Scripts cost only their output.

## Self-improvement with proof (Reflexion/Voyager, gated)
- After failure: verbal reflection, one trigger-tagged rule, stored where it will be retrieved. Retry evidence or it stays a hypothesis.
- Skills are verified procedures: add only after success, retrieve by description match, retire when superseded.
- Evolution is not improvement until measured: keep small eval tasks (retrieval questions, merge-gate scenarios, design critique) and score before/after skill changes. Judge outside the editable surface.
- Record tokens per successful task; change one lever at a time.

## What not to adopt
- No paid memory SaaS (mem0/Zep cloud) — cost constraint, free/local first. Borrow patterns, not dependencies.
- No graph DB until fact volume proves need; validity windows in markdown first.
- No bulk skill imports; provenance per skill. No self-modifying code without eval + Hamudi gate.

## Retrieval eval fixture format (2026-12-19)
Adopted pattern: anthropics/skills skill-creator, Apache-2.0 per-skill https://github.com/anthropics/skills — test triggering with should/should-not prompts, A/B with-vs-without skill. Capri fixture row: {query in Hamudi's words, expected skill/memory id, should_trigger bool, budget tokens}. Run before/after any description/memory change; report top-hit rate + false-trigger rate with denominators. A description edit that raises recall but doubles false triggers is a regression, not an improvement. Held: doc-coauthoring (no per-skill license file in anthropics/skills) — concepts only.

Provenance: own-authored for Hamudi 2026-12-18/19 (hot/warm/cold tiers, capture-extract-verify-index-retrieve-review); patterns adapted own words — MemGPT/Letta tiers, Graphiti bi-temporal invalidate-not-delete, anthropics/skills skill-creator Apache-2.0 above; no copied code/text.

## Scripts (deterministic enforcement)
- `scripts/memory_budget.py` — MEMORY.md <22,000 chars gate. Run after memory edits.
