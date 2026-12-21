---
name: capri-session-memory
description: "Persistent context across sessions, capture compress restore agent work. Use memory systems."
---
# capri-session-memory
**When:** capturing/compressing/restoring context across Capri sessions so the user never repeats himself.
**Workflow:** 1) Capture episodes with provenance: decisions, corrections, identifiers, outstanding tasks — structured, dated. 2) Compress with loss labels: summary links source, superseded facts invalidated not deleted. 3) Restore relevant bits only: snapshot-first, search-before-fetch, hot/warm/cold tiers; delta since last heartbeat, not full history. 4) Local observer preferred; hosted memory (paid/privacy) held without the user approval.
**Gates/evidence:** retrieval tested (recall/precision fixtures); restored state verified live where volatile (PRs, counts); secrets never in memory.
**Anti-patterns:** whole-ledger fetches; summary presented as ground truth; memory that only one Capri can read.
**Capri:** registry claim + ledger envelope per session; Notion + local memory both updated, preservation-first; token economy measured per successful task.
**Done when:** next session restores from snapshot+delta alone, without the user repeating himself.
Provenance: adapted pattern from thedotmack/claude-mem, Apache-2.0, https://github.com/thedotmack/claude-mem. Installed from GitHub Trending monthly, rewritten for Capri/the user, no copied text.

## Restore-test delta
Adopted patterns: letta-ai/letta Apache-2.0 https://github.com/letta-ai/letta (git-versioned memory files, root files always in context, subdirs on demand — mirrors hot/warm) + obra/superpowers MIT https://github.com/obra/superpowers (bootstrap skill loaded at session start; without bootstrap, skill files are inert). Capri adaptation: session start = HOT CORE pointer + snapshot + delta since heartbeat, in that order; if bootstrap step skipped, state it — do not pretend continuity.
Restore test (run after any memory-format change): fresh session answers 5 fixture questions (current claim, last correction, open PR/blocker, taste rule, budget) from snapshot+delta alone, citations to source ids; failures logged as memory defects, fixed in format not by longer summaries. Verification evidence = fixture pass count, not "memory updated".

## Session branching decision (ingest 2026-12-20)
At turn boundaries choose by context worth carrying: continue (same task); rewind to before failed attempt + re-prompt with lesson (corrections pollute context; summarize-from-here first if attempt taught something); compact-with-focus (mid-task, fuzzy detail ok); clear+brief (new task/high-stakes, you control carry-over); subagent (side task). Third correction in same polluted context is a branching failure, not persistence.
Eval fixture: {query:"failed approach twice, corrections piling up", expect:rewind/summarize+re-prompt} · {query:"new unrelated task same session", expect:clear+brief}
