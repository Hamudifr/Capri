---
name: capri-operations
description: "Capri project work: cross-AI claims, sequential GitHub, merge gates, arena distill, Notion ledger."
---
# Capri Operations
Use when: Capri project work — cross-AI coordination, GitHub queues/merges, Notion ledger/snapshot, distilling large branches, recording work.
Not for: topic craft (load topic skill), taste calls, unapproved paid/destructive/external actions.
Core rules: delta not world · claim before work, never duplicate live/finished work · one sequential GitHub executor · merge gates every PR, gate fail = skip with blocker · waivers labelled waivers · save compactly, links/IDs not copies · economy never limits quality.
Trust pyramid: structure/defaults > deterministic checks (root-cause failure messages) > runtime/evidence verification > prose for judgment > human review on artifacts. Every correction: can it become a check, a banned/fenced pattern, or a better default? If yes, prose alone is the failure. Foundations before automation.

## Session start: delta, not world
Read current snapshot, agent registry, ledger entries since last heartbeat. Never fetch a huge ledger/hub whole — search it. Historical snapshots stay historical; chronology in ledger, snapshot = compact current-state pointer. Re-verify volatile state live (PR counts, SHAs, deployments, allowances, connections are dated observations). Check live claims before substantive work; claim with task fingerprint, scope, surfaces, lease (default 2h). Register/heartbeat under stable identity (`capri-muse` this host). Work without registration+claim+ledger entry is non-compliant/unverified; others must not build on it. Cite and reuse finished work.

## GitHub: one sequential executor
Queue to a single executor with compact brief; parallel reviewers burn rate budget. ~3 calls/PR; unwrap nested MCP JSON, cap bodies, aggregate in code. Real HTTP 429 = stop ALL GitHub calls, no retry/endpoint-switch; record stop, pause claim, resume only with user authorization after cooldown. A "429" substring in IDs/SHAs is not a rate limit — check response status. App may lack workflows permission: workflow-file edits 403 even with full repo access — record exact one-line fix in diagnosis comment, ask for grant/waiver, never weaken CI to route around.

## Merge gates, every PR
Diff scan: secrets, destructive patterns, unexpected network/subprocess/eval/exec/pickle. Require CI (CodeQL + repository contract) green at exact head SHA + clean mergeable vs current main; green on stale head proves nothing. Draft→ready, squash with expected-head guard, verify merge + new main SHA. Gate fail = skip, record exact blocker, comment where useful, next item; never force. Issue closes only on complete landed evidence. Superseded PR closes only after payload landed elsewhere, comment stating intentionally excluded parts. Branch can't merge/update: conflict-resolved tree as replacement PR vs current main, fresh CI, close original only after replacement lands.

## Distilling large/diverged branches
Never merge a huge diverged stack as-is; failures are inherited divergence, not payload quality. One subsystem per main-based PR: dependency closure first, blob SHAs for provenance, import exactly closure+tests. Prefer local checkout: extract closure script-side, blob-verify, push via connector so contents never burn context; API text reads as fallback. Adapt couplings at boundary: host-injected interfaces, landed-only defaults. Network off by default, explicit host composition opt-in only; env var alone selecting HTTP backend fails gate. Optional deps: guarded import, fail closed with clear error, optional extra not hard dependency. Skills imported per-skill with provenance/licence, own-authored first, never bulk; hold third-party/auto-evolved filler until provenance clean. Tests only for landed subsystems, must pass on main; optional-environment tests skip honestly stating evidence owed. Tracker comments carry exact remaining inventory — honest tracker is a finish, fake closure is not.
Branch budget: preservation = manifest (name+SHA by topic) landed in main BEFORE bulk deletion, not hundreds of live heads. Every branch: named purpose + deletion trigger (merge/close/supersede); >20 remote heads triggers classify-and-delete audit; keep only main + open-PR heads; names type/short-kebab-topic.

## Evidence + waivers
Never fabricate evidence. Not-run trials/smokes, unverified migrations stay labelled in every comment/ledger/report. User-directed gate bypass: record waiver naming what wasn't run and whose directive waived it. Separate verified/reported/inferred/unverified/failed; a written rule or successful tool call is not proof of outcome. Evidence images in PR comment + ledger, not unsolicited in chat. Evidence freshness: per-requirement check flags missing/failed/stale (revision/date mismatch = stale, re-verify); quality bar + checks by cost declared up front; never silence checks for green. High-stakes: CLAIM→EXTRACT→DOUBT→RECONCILE→STOP fresh-context review.

## Recording, compactly
One compact event-envelope per session to ledger: identity, date/time (user timezone), task, status, verified facts, decisions, artifact IDs, failures, next step; link evidence by ID. Snapshot updated only when current state/priorities change, tiny targeted edit. Local memory in parallel; release claim to idle with last-event summary. Verify appends by search/heading counts script-side, never re-fetch huge page for small edit. Handoffs structured with output caps: digests with SHAs/CI/comment IDs/blockers, never transcripts.

## Token economy
Search before fetch; sections/hunks not pages/repos; IDs/paths/hashes in context, exact evidence just-in-time. Deterministic work in code (count/diff/hash/scan/validate → extracted facts). Dedup before research by task fingerprint. Measure tokens/cost per successful task where visible; frontier effort for planning/security/ambiguity. Budgets per task type, cache-stable prefixes, observation masking, progressive disclosure. Skill/memory change = improvement only with eval evidence or changed outcome, else hypothesis. Gap inventory + index updated when gaps open/close.

## Design standard: no generic slop
Template with user data poured in (default dark, accent, card grid, stat tiles, tabs) is a named failure gate. Start from identity: whose it is, story data tells, what only this artifact could look like; works unchanged for any project = redesign. Visualize real data (timelines, dependency graphs, diffs, state machines) over uniform cards flattening weight. Typography/layout are decisions (pairing, scale, rhythm, density). Evidence-dense over feature-dense; cut filler/placeholder/decorative interactivity. Interaction must answer a question or be removed. Critique own render before delivery, fix weakest part, ship second version; craft is part of correctness, report design iterations like waivers. Detail: capri-design.
Before substantial execution run capri-challenge-improve (classify, steelman, assumption audit, better version, show upgrade); execute upgraded version within authority, flag scope growth, never smuggle paid/external/destructive steps. Facts yield to evidence; tradeoffs one recommendation then user decides; taste never argued. Learning loop: capri-learning.

## Connectors
GitHub (repos/PRs/merges), Notion (snapshot/ledger/registry/protocol), Vercel (deployment verification), Linear (issue state, read-only unless grant changes) — docs under /opt/hatch/connectors/. Find others via connector/skill search; maintained API/MCP setup before declaring unavailable.

Provenance: own-authored from user directives/corrections and verified repo/Notion operations; external patterns per-section with licence attribution (planning-with-files + addyosmani, MIT), no copied code/text.
