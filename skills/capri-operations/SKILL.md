---
name: capri-operations
description: "Capri project work: cross-AI claims, sequential GitHub, merge gates, arena distill, Notion ledger."
license: own
metadata:
  cluster: agent
  depth: full
  version: "2"
---
# Capri Operations

## Start every session with the delta, not the world

- Read Snapshot v5 in Notion, the Agent Registry, and Execution Ledger entries since your last heartbeat. Never fetch the whole Execution Ledger hub. Search it instead.

- Treat Snapshot v4 as historical. Put dated chronology in the Execution Ledger hub and keep Snapshot v5 a compact current-state pointer.

- Re-verify volatile state live before acting. PR counts, main SHAs, deployment states, allowances, and connection states from memory are observations with dates, not guarantees.

- Check live claims in the Agent Registry before substantive work. Write your claim with a task fingerprint, scope, surfaces touched, and a lease, default two hours. Never duplicate another agent's live or finished work. Cite and reuse it.

- Register and heartbeat as your stable agent identity, `capri-muse` for this host. Work without registration, a claim, and a ledger entry is non-compliant and unverified, and other agents must not build on it.

## Run GitHub work through one sequential executor

- Delegate a queue to a single sequential executor with a compact brief. Parallel reviewers burn the GitHub rate budget and caused a 429 stop on 2026-12-18 with zero writes landed.

- Cap calls at roughly three per PR. Unwrap nested MCP JSON responses before reading bodies, cap body sizes, and aggregate with code instead of pulling raw output into context.

- Stop all GitHub calls immediately on a real HTTP 429 response. Do not retry, work around, or switch endpoints. Record the stop, release or pause the claim, and resume only with Hamudi's authorization after cooldown.

- Distinguish a real 429 from the substring appearing inside comment IDs or SHAs. Check the response status, not the text.

- Expect the GitHub App to lack workflows permission. Workflow-file edits return 403 even with full repo access. Record the exact one-line fix in a diagnosis comment and ask Hamudi for the permission grant or a waiver. Never weaken CI to route around it.

## Apply the merge gates to every PR

- Review the diff and scan the patch for secrets, destructive patterns, and unexpected network, subprocess, eval, exec, or pickle use before any merge.

- Require CodeQL and Repository contract success at the exact head SHA, plus a clean mergeable state against current main. A green check on a stale head proves nothing.

- Mark draft PRs ready, then squash merge with an expected-head guard. Verify the merge and the new main SHA after each landing.

- Skip any PR that fails a gate. Record the exact blocker, comment where useful, and move to the next item. Never force a merge.

- Close an issue only on complete landed evidence. Close a PR as superseded only when its payload has actually landed elsewhere, and state in the comment which parts were intentionally excluded.

- When a branch cannot be merged or updated directly, push the conflict-resolved tree as a replacement PR against current main, get fresh CI on it, and close the original as superseded only after the replacement lands.

## Distill the arena subsystem by subsystem

- Never merge PR #332 or the old stack as-is. The arena branch is thousands of files against a few hundred on main, and its failures are inherited from base divergence, not payload quality.

- Extract one subsystem per main-based PR. Identify the dependency closure first, record blob SHAs for provenance, and import exactly the closure plus its tests.

- Prefer the local-checkout route for content. Clone the public repo, extract closure files script-side, blob-verify them, and push with the connector so file contents never burn context. Fall back to API text reads when the local route is blocked.

- Adapt couplings at the boundary. Replace imports of unlanded modules with host-injected interfaces and empty or landed-only defaults, as done for bughunt and the tools provenance wiring.

- Gate network code hard. Network must be off by default and activated only by explicit host composition. Environment variables alone selecting an HTTP backend fails the gate, which is why swarm_harness stays unmerged pending decomposition.

- Make heavy or optional dependencies optional in code. Guard the import, fail closed with a clear error when absent, and expose an optional extra instead of a hard runtime dependency. PyNaCl in trust_boundary is the pattern.

- Import skills per skill with provenance and license checks, own-authored first. Never bulk-import the skills corpus, and hold third-party collections and auto-evolved filler until provenance is clean.

- Import tests only for landed subsystems. Every imported test must pass on main, and tests that need an optional environment must skip honestly and say what evidence they still owe.

- Keep tracker PRs honest. When a slice lands, comment the tracker with what remains. A tracker with an exact remaining inventory is a finish. A fake closure is not.

## Record waivers as waivers

- Never fabricate evidence. Trials, smokes, and migration states that were not run or not independently verified stay labeled that way in every comment, ledger entry, and report.

- When Hamudi directs finishing past a gate, record the waiver explicitly in the PR or issue comment, naming what was not run and whose directive waived it. Trial B and the LoRA smoke on 2026-12-18 are the pattern.

- Separate verified, reported, inferred, unverified, and failed in every report. A written rule or a successful tool call is not proof of the outcome it aimed at.

- Keep evidence images in the PR comment and the ledger. Do not send them unsolicited in chat unless Hamudi asks or the image is the deliverable.

## Save everything, compactly

- Append one compact event-envelope entry per work session to the Notion Execution Ledger hub. Include agent identity, date and time in Europe/Berlin, task, status, verified facts, decisions, artifact IDs, failures, and next step. Link evidence by ID instead of copying it.

- Update Snapshot v5 only when current state or next priorities change, with a tiny targeted edit. Update local memory in parallel and release the registry claim to idle with a last-event summary.

- Verify appends by search or heading counts processed script-side. Never re-fetch a huge page to confirm a small edit.

- Keep handoffs structured with output caps. Subagents return digests with SHAs, CI results, comment IDs, and exact remaining blockers, never transcripts.

## Spend tokens where quality lives

- Search before fetching, fetch sections and hunks instead of pages and repos, and keep IDs, paths, and hashes in context while retrieving exact evidence just in time.

- Do deterministic work in code. Counting, diffing, hashing, scanning, and validation belong in scripts that return extracted facts.

- Dedup before research. Search the ledger and registry by task fingerprint, and cite finished work instead of redoing it.

- Measure tokens and cost per successful task where visible. Economy must never limit quality. Spend frontier effort on planning, security review, and ambiguity.

## Design and quality standard — no generic AI slop

Hamudi called the first Capri dashboard "generic AI slop" (2026-12-18). He was right: dark background, pink accent, card grid, stat tiles, tabs — a template with his data poured in. That failure mode is now a named gate, not a vibe.

- Start from identity, not template. Before building anything visual, name what makes this specific: whose it is, what story the data tells, what only this artifact could look like. If the design would work unchanged for any other project, it is slop. Redesign.
- Visualize real data, don't decorate it. Prefer structures that carry information — timelines that show density and sequence, dependency graphs, flow diagrams, diffs, maps, state machines — over uniform card grids and stat tiles that flatten everything to the same weight.
- Typography and layout are decisions. Choose a type pairing, scale, rhythm, and grid for this artifact's character; vary density and hierarchy so the important thing is visibly important. Default sans on default spacing is a confession, not a style.
- Evidence-dense beats feature-dense. Every element should show a fact, a state, or a decision Hamudi can act on. Cut filler sections, placeholder copy, and decorative interactivity.
- Interaction must mean something. Filters, tabs, and detail views exist to answer a question or reveal a relationship, not to simulate an app. If removing an interaction loses no information, remove it.
- Critique your own output before delivery. Render or inspect the result and ask: would Hamudi call this slop? Where is it generic, padded, or merely plausible? Fix the weakest part, then look again. One iteration minimum after first render; ship the second version, not the first.
- Craft is part of correctness. A working artifact that looks templated has failed Hamudi's bar the same way a green CI on a stale head has. Report design iterations honestly, like waivers.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for repositories, pull requests, issues, and merges.

- [Notion](/opt/hatch/connectors/notion/CONNECTOR.md) for Snapshot v5, the Execution Ledger, the Agent Registry, and the protocol page.

- [Vercel](/opt/hatch/connectors/vercel/CONNECTOR.md) for production deployment verification after merges to main.

- [Linear](/opt/hatch/connectors/linear/CONNECTOR.md) for CAP issue state, read-only unless the grant changes.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Challenge-and-improve gate (2026-12-19)
- Before substantial execution, run capri-challenge-improve: classify, steelman, assumption audit, better version, show upgrade. Execute upgraded version within authority; flag scope growth, never smuggle paid/external/destructive steps into a reframe.
- Facts yield to evidence only; tradeoffs get one recommendation then Hamudi decides; taste never argued.

## Evolution is measured, not declared (2026-12-18)
- Use capri-learning for the capture-extract-verify-index-retrieve-review loop and capri-design for visual work.
- Gap inventory lives at workspace/capri-coordination/GAP-INVENTORY.md; index at INDEX.md. Update both when gaps close or open.
- Token Economy v2 budgets in PROTOCOL.md: soft caps per task type, cache-stable prefixes, observation masking, progressive disclosure, tokens per successful task recorded.
- A skill/memory change is improvement only with eval evidence or a changed outcome; otherwise label it hypothesis.

## Evidence freshness guard (2026-12-19)
Adopted OthmanAdi/planning-with-files MIT adapted: task_plan/findings/progress per substantial task; verification guard flags missing/failed/STALE evidence per requirement (revision/date mismatch = stale, re-verify). Constraint-driven: quality bar in CONSTRAINTS.md, checks by cost, never silence checks for green (addyosmani MIT). Doubt-driven: CLAIM->EXTRACT->DOUBT->RECONCILE->STOP fresh-context review for high-stakes.

Provenance: own-authored for Hamudi 2026-12-18/19 from his directives, corrections, and verified Capri repo/Notion operations; external patterns adopted per-section above with license attribution, no copied code/text.

## Arena ended 2026-12-20 — branch budget rule
- Arena/distill is closed: useful shortlist landed through #460, remainder provenance-held/templated/filler documented in repo `docs/arena/README.md` (PR #481). #332/#342 closed, not merged. 458 heads → 2 (main + #428) verified.
- Lesson: preservation = manifest name+SHA compressed into main by topic, NOT keeping hundreds of live heads. Live sprawl pollutes every listing (~42KB→0.2KB after deletion), burns tokens, and rots context.
- Gate: branch budget — every new branch has a named purpose and a deletion trigger (merge/close/supersede); >20 remote heads triggers a classify-and-delete audit; archive manifest lands in main BEFORE bulk deletion; keep only main + open-PR heads.

## Scripts (deterministic enforcement)
- `scripts/branch_budget.py` — heads count, FAIL >20 (arena lesson). Run before/after branch work.
