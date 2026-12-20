---
name: capri-fetch-core
description: "Fast-fetch index: task to skill routing, Notion IDs, local tool paths, gates, token budgets. Read FETCH-CORE.md first."
license: own
metadata:
  cluster: memory
  depth: router
  version: "2"
---
# capri-fetch-core — fetch fast index, where is everything, routing, token economy start
Use when: starting any task, unsure where knowledge/skills/Notion/tools live, optimizing fetch/token cost. FIRST read ~/workspace/FETCH-CORE.md (one page: identity, task→skill routing for 92 skills, Notion IDs, local paths, gates), then fetch ONLY the routed slice. Never fetch whole ledger/pages, search before fetch, sections not pages. Update FETCH-CORE.md whenever a skill/tool/path/Notion surface is added or moved — stale index = slow fetch = slop. Budgets start ~1.5k/topic ~4k/deep ~8k tokens, estimates unproven until journal records tokens per successful task.
Provenance: Hamudi 2026-12-19 "save to your memory to fetch fast, everything necessary, optimize to the max". Builds on Notion HOT CORE fetch architecture v1 + capri-notion-architecture + token economy protocol.

Owner/exclusions: this skill owns *where to look first*; capri-operations owns execution/claims, capri-learning owns capture/review, capri-notion-architecture owns Notion structure. Do not duplicate their content here — route to them.
Workflow: (1) read FETCH-CORE.md; (2) pick exactly one task row, load only its skills; (3) fetch only the routed slice (search/section, never whole ledger/page); (4) if no row fits, muse.skill_search, then add the missing route to FETCH-CORE.md in the same session.
Drift check (run on every skill add/remove and weekly): count dirs in ~/workspace/custom-skills, compare FETCH-CORE total + fetch-core skill count + routed names; every skill dir must appear in FETCH-CORE or be explicitly excluded with reason. Count drifted 88→90→92 on 2026-12-19 because adds skipped this step — that is the failure this check prevents.
Verification: `python3 ~/workspace/custom-skills/capri-skill-creator/scripts/validate_skills.py` clean + scripted FETCH coverage check (0 unrouted) before claiming index current. Honest tier: router/index, fitness unproven (no journal tokens/success yet).

Check: `scripts/drift_check.py` CAPRI/FETCH-CORE skill-count drift.
