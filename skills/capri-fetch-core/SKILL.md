---
name: capri-fetch-core
description: "Fast-fetch index: task to skill routing, catalog routing, gates, token budgets. Search before fetch."
---
# capri-fetch-core — fetch fast index, where is everything, routing, token economy start
Use when: starting any task, unsure where knowledge/skills/tools live, or optimizing fetch/token cost. Start from the skills catalog (`skills/CATALOG.md`) and the docs index (`docs/README.md`), then fetch ONLY the routed slice. Never fetch a whole log/page collection; search before fetch, sections not pages. Keep the catalog and docs index current whenever a skill/doc is added or moved — a stale index means slow fetch and wrong routing. Budgets start ~1.5k/topic, ~4k/deep, ~8k tokens as soft targets; quality, security and ambiguity outrank economy.

Owner/exclusions: this skill owns *where to look first*; capri-operations owns execution/claims, capri-learning owns capture/review, capri-notion-architecture owns Notion structure. Do not duplicate their content here — route to them.
Workflow: (1) check the catalog/docs index; (2) pick exactly one route, load only its skill/doc; (3) fetch only the routed slice (search/section, never a whole collection); (4) if no route fits, search the skill catalog, then add the missing route to the index in the same session.
Drift check (on every skill add/remove): count skill directories, compare with the catalog total and routed names; every skill must appear in the catalog or be explicitly excluded with a reason. Count drift from skipped index updates is the failure this check prevents.
Verification: catalog sync check clean and every skill routed (0 unrouted) before claiming the index is current. Honest tier: router/index; token savings are a hypothesis until tokens-per-successful-task records prove them.

Provenance: own-authored, own words.
