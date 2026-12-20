---
name: capri-skill-catalog-discovery
description: "Agentic awesome skills catalog discovery selection preview metadata license. Faehigkeiten durchsuchen Katalog. Not bulk install."
license: own
metadata:
  cluster: orchestration
  depth: router
  version: "2"
---
# capri-skill-catalog-discovery
Use when: huge skill catalogs, discovery, selection, plan preview.
Workflow: index metadata only, relevance+license+scan filter, per-skill provenance, bounded install batch, eval after.
Gates: never bulk install thousands, routing pollution check.
Provenance: clean-room concept sickn33/agentic-awesome-skills trending 2026-12-19, own words.

## Depth 2026-12-19 (real use: trending sweeps, 83 skills)
Owner/exclusions: owner for catalog-scale selection; NOT capri-trending-catalog (trending lists specifically), NOT capri-quantum-control (runtime selection among installed).
Workflow: 1) Metadata index only, never load bodies to browse. 2) Filter license -> scan -> relevance -> overlap vs installed. 3) Plan preview: install/deepen/held with reasons before writes. 4) Bounded batch, validator+routing eval after each. 5) Coverage count honest: covered != deep != proven.
Anti-patterns: 3823-skill bulk; routing pollution; count as capability; duplicate clusters without owner.
Verification: routing recall@1/@3 fixture, validator, held list with reasons.

## Depth 2026-12-20 (held-out routing failure)
Failure modes: metadata relevance without license/scan; near-duplicate clusters; install batch pollutes routing recall. Eval fixture: shortlist preview with install/deepen/held reasons, routing recall before/after bounded batch. Stop: recall@1 drops or provenance missing = rollback batch.
