---
name: capri-trending-catalog
description: "All GitHub trending repos catalog routing, daily weekly monthly coverage map. Not bulk install."
license: own
metadata:
  cluster: orchestration
  depth: router
  version: "2"
---
# capri-trending-catalog
Use when: Hamudi asks trending/all skills, coverage audit.
Workflow: 1) Fetch daily/weekly/monthly, dedupe unique repos. 2) Map each to existing skill, new skill, clean-room concept, or held with reason. 3) License scan before copy; permissive adapt, copyleft/unlicensed own-words concept only. 4) Validator+discovery, count coverage honestly.
Gates: no bulk unprovenanced install, adult/censorship-removal held, improvement unproven until eval.
Provenance: own catalog of trending 2026-12-19 lists; no repo text copied.

## Depth 2026-12-19 (real use: two sweeps same day)
Owner/exclusions: owner for daily/weekly/monthly trending coverage; NOT capri-skill-catalog-discovery (general catalogs).
Workflow: 1) Fetch 3 lists, dedupe unique (44 last sweep). 2) Map each: existing / new / clean-room concept / held+reason. 3) License before copy; AGPL/unlicensed own-words only. 4) Hamudi 'all' = all legally coverable, adult/censorship-removal still held. 5) Validator+discovery+routing eval; stubs labelled router.
Anti-patterns: bulk breadth claimed as depth; reinstalling deduped; silent skips.
Verification: coverage table counts sum to unique total, held reasons explicit.

## Depth 2026-12-20 (fitness cohort2)
Failure modes: same repo under renamed org counted twice; license file in subpath misread as repo-wide; coverage counts not summing to unique total.
Eval fixture: 10-repo list with 2 dupes, 1 AGPL, 1 unlicensed; pass = dedupe exact, held reasons explicit, counts sum, validator clean.
Stop: license unclear after check -> held clean-room, never bulk-install to meet 'all'.
