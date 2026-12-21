---
name: capri-notion-architecture
description: "Organizing/retrieving Notion, HOT CORE fetch, topic/skill routing, token economy. Search before fetch."
---
# capri-notion-architecture
Use when: organizing/retrieving Capri Notion knowledge, session start, cross-AI fetch, token economy, topic/skill routing. Load before fetching Notion pages beyond search.
Provenance: created capri-muse from the user directive; patterns capri-learning tiers + Protocol Token Economy v2/v3. Own workspace material.

## Architecture (additive index over canonical pages, preservation-first)
- CAPRI short canonical (MD) `43cac690-5d26-8198-9dc1-c8a0a3476378` — read FIRST (~3k chars rules/state/gates/fetch map, MD-optimize). Old pages = cold search-only; no bulk deletion (cold-marking = same token win, history = evidence).
- HOT CORE index `43bac690-5d26-81c5-bd07-e7e750111996` — fetch first, session recipe + hard rules + budgets.
- Topic Channels `43bac690-5d26-8109-a7c2-dfe9e0f786ea` — one channel per topic, route then stop.
- Skill Registry & Fetch Recipes `43bac690-5d26-81c0-ac0e-fab37656ed9b` — task->skill, recipes, measured costs.
- Canonical: Snapshot v5 `43aac690-5d26-81a9-8873-f6a00440f042`, Protocol `43aac690-5d26-81e3-8960-fee36553c913`, Registry `43aac690-5d26-81d6-aed5-f81528d12187`, Atlas `437ac690-5d26-8107-888a-e24d1f1846d1`, Evolution `43aac690-5d26-81fd-b9e3-dde49b727db7`, Ledger hub `40eac690-5d26-8196-827a-e1c5fa49cc6d` (search-only, never fetch whole).

## Fetch rules
1. Search before fetch; sections/headings not whole pages; IDs/links not copies.
2. Budgets soft: session start ~1.5k tok, topic task ~4k, deep slice ~8k; exceed = named reason in ledger. Quality/security/ambiguity outrank economy.
3. One channel, one canonical section, one skill body per task unless named reason.
4. Measured payload chars: Snapshot ~44k, Protocol ~95k, Evolution ~39k, Atlas ~22k, search ~10k, enabled-skills ~29k, HOT CORE fetch ~16k (metadata/duplication overhead included). Naive start ~35k est tok vs routed ~1.5-4k target — estimate until tokens/successful-task records prove it.
5. Script-side trim: process tool JSON in code, return extracted facts; never pull raw payloads into context when counts/IDs suffice.

## Write rules
- Additive dated updates only; never delete/archive/overwrite/move to tidy. Index pages = pointers; canonical pages = truth; conflict = canonical wins, fix index same session.
- New fact: channel canonical page + one ledger envelope (agent, Berlin time, task, status, verified facts, IDs, next step) + Snapshot tiny pointer only if current state changed.
- Claim before substantive work in Registry; release idle with last event. No secrets anywhere in Notion.
- Verify appends by search/heading, not refetching huge pages. Search index may lag; write ok + later search = evidence levels stated honestly.

## Genesis page discipline (2026-12-20)
- One canonical page per system (Genesis `43cac690-5d26-816f-ab46-f597356dcc86`); experiments append dated verdict sections there, never duplicate pages per experiment. Local records mirror pointers, Notion is cross-AI truth.
- Other-AI claims about Notion state are unverified until searched/fetched live; reconcile by appending refinement, preserving the original.
- Cross-AI continuity: summary pointer to canonical page beats re-pasting threads; new chat/context-full = send compact state + page ID, not history.
