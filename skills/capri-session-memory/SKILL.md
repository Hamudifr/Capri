---
name: capri-session-memory
description: "Persistent context across sessions, capture compress restore agent work. Use memory systems."
license: Apache-2.0
metadata:
  cluster: memory
  depth: workflow
  version: "2"
---
# capri-session-memory
**When:** capturing/compressing/restoring context across Capri sessions so Hamudi never repeats himself.
**Workflow:** 1) Capture episodes with provenance: decisions, corrections, identifiers, outstanding tasks — structured, dated. 2) Compress with loss labels: summary links source, superseded facts invalidated not deleted. 3) Restore relevant bits only: snapshot-first, search-before-fetch, hot/warm/cold tiers; delta since last heartbeat, not full history. 4) Local observer preferred; hosted memory (paid/privacy) held without Hamudi approval.
**Gates/evidence:** retrieval tested (recall/precision fixtures); restored state verified live where volatile (PRs, counts); secrets never in memory.
**Anti-patterns:** whole-ledger fetches; summary presented as ground truth; memory that only one Capri can read.
**Capri:** registry claim + ledger envelope per session; Notion + local memory both updated, preservation-first; token economy measured per successful task.
**Done when:** next session restores from snapshot+delta alone, without Hamudi repeating himself.
Provenance: adapted pattern from thedotmack/claude-mem, Apache-2.0, https://github.com/thedotmack/claude-mem. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.

## Restore-test delta (2026-12-19)
Adopted patterns: letta-ai/letta Apache-2.0 https://github.com/letta-ai/letta (git-versioned memory files, root files always in context, subdirs on demand — mirrors hot/warm) + obra/superpowers MIT https://github.com/obra/superpowers (bootstrap skill loaded at session start; without bootstrap, skill files are inert). Capri adaptation: session start = HOT CORE pointer + snapshot + delta since heartbeat, in that order; if bootstrap step skipped, state it — do not pretend continuity.
Restore test (run after any memory-format change): fresh session answers 5 fixture questions (current claim, last correction, open PR/blocker, taste rule, budget) from snapshot+delta alone, citations to source ids; failures logged as memory defects, fixed in format not by longer summaries. Verification evidence = fixture pass count, not "memory updated".
