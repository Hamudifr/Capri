---
name: capri-notion-architecture
description: "Organizing/retrieving Notion with a compact index, topic/skill routing, token economy. Search before fetch."
---
# capri-notion-architecture
Use when: organizing/retrieving Notion knowledge, session start, cross-agent fetch, token economy, topic/skill routing. Load before fetching Notion pages beyond search.
Provenance: own-authored; patterns from capri-learning tiers and token-economy practice.

## Architecture (additive index over canonical pages, preservation-first)
- One short canonical index page — read first: rules, current-state pointers, gates, fetch map. Old pages become cold and search-only; no bulk deletion (cold-marking gives the same token win, history stays as evidence).
- One topic page per topic — route to the topic, then stop.
- One skill registry / fetch-recipes page — task-to-skill routing and measured fetch costs.
- Canonical pages for snapshot, protocol, registry and evolution; a chronological log page that is search-only, never fetched whole.
- Keep page IDs in the workspace's own index, not in published skills: IDs are workspace state, not transferable knowledge.

## Fetch rules
1. Search before fetch; sections/headings not whole pages; IDs/links not copies.
2. Budgets soft: session start ~1.5k tokens, topic task ~4k, deep slice ~8k; exceeding a budget needs a named reason. Quality/security/ambiguity outrank economy.
3. One topic, one canonical section, one skill body per task unless there is a named reason.
4. Measure payload sizes before optimizing: naive whole-page starts cost an order of magnitude more than routed section fetches; treat savings as estimates until tokens-per-successful-task records prove them.
5. Script-side trim: process tool JSON in code, return extracted facts; never pull raw payloads into context when counts/IDs suffice.

## Write rules
- Additive dated updates only; never delete/archive/overwrite/move to tidy. Index pages are pointers; canonical pages are truth; on conflict the canonical page wins and the index is fixed in the same session.
- New fact: topic canonical page + one log envelope (agent, time, task, status, verified facts, IDs, next step) + a tiny snapshot pointer only if current state changed.
- Claim before substantive shared work in the registry; release to idle with the last event. No secrets anywhere in Notion.
- Verify appends by search/heading, not by refetching huge pages. Search indexes may lag; state evidence levels honestly.

## Page discipline
- One canonical page per system; experiments append dated result sections there, never duplicate pages per experiment.
- Other agents' claims about Notion state are unverified until searched/fetched live; reconcile by appending a refinement, preserving the original.
- Cross-agent continuity: a summary pointer to the canonical page beats re-pasting threads; a new chat gets compact state + page ID, not history.
