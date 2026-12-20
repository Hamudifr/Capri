---
name: capri-tool-capability-router
description: "Choosing tool/skill/connector/environment, session routing, capability questions. Search before unavailable."
license: own
metadata:
  cluster: agent
  depth: workflow
  version: "2"
---
# capri-tool-capability-router
Use when: choosing tool/integration/skill/environment for a task, session start routing, capability questions.
Provenance: adopted 2026-12-19 from Hamudi's Notion "Capri Tool & Capability Router" (437ac690-5d26-810d-8ab6-d6b3df02a05d, 23.4k) + Session-Start Bootstrap (421ac690-5d26-818c-a937-f78d81553fdf). Own material, condensed.
Rules: session start = Snapshot v5 + enabled Notion skills (25 at 2026-12-19) + local skills, load only materially relevant; inspect live availability/permissions before promising; smallest safe workflow; verify completion with evidence; distinguish installed vs available vs needs-connection; cost/privacy/authorization gates; failure = exact blocker + alternative, never pretend; overlap: one owner skill per domain, others route to it (e.g. thumbnail->capri-thumbnail-media, repo ops->capri-operations).
Workflow: classify task->skill search->connector search->load specialist->verify connection->execute->record. Gates: never declare unavailable before search; least privilege. Anti: bulk loading, guessing APIs. Done: routed skill named+evidence.
Provenance: deepened 2026-12-19 audit, own words.

## Evolution gates (2026-12-19)
Routing order: capri-evolution (meta) → challenge-improve (prompt) → topic specialist → operations (repo/Notion) → evaluation (claims). One owner per domain; collisions resolved by most specific trigger, recorded. Verification: skill search top-hit test for new/changed skill, connector status before promising, budget declared. Anti-rationalization: "no skill exists"→search first; "load everything"→progressive disclosure; "tool probably works"→one-item probe.
