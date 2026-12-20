# Capri Skill Spec v2 (2026-12-20 big revamp)

Design copied-and-improved, license-honest. No bulk import, no copied text wholesale.

## Sources → what we took → improvement
| Source | License | Took | Capri improvement |
|---|---|---|---|
| agentskills.io spec | open standard | frontmatter name/description, progressive disclosure, scripts/references/assets | + license/metadata cluster/depth/version in frontmatter, validator-enforced |
| anthropics/skills | per-skill (Apache-2.0 many; check each) | template, skill-creator eval loop | + provenance footer + fitness real-use only, no synthetic logging |
| obra/superpowers | MIT | chaining, anti-rationalization, pressure evals | selective gates only (token budget), no mandatory 1% rule |
| MengTo/Skills | MIT | categories, demo/proof, references links-only | generated CATALOG.md+bundles.json; validator they lack |
| google-labs-code/stitch-skills | Apache-2.0 | bundles, executable enforcers, gold examples, allowed-tools idea | bundles generated from registry; no MCP/API-key dependency; kebab names enforced |
| google-research/harness2 | Apache-2.0 (third_party separate) | harness/eval framing | run-contract budget/stop/evidence binding per skill use |

## Folder contract
```
<skill-name>/            # kebab-case, = frontmatter name (legacy: pre_delivery_surface_check)
  SKILL.md               # frontmatter + lean body ≤500 lines, decision core only
  skill.yaml             # Muse host routing (name/title/description/category)
  scripts/               # deterministic enforcers (optional, preferred over prose rules)
  references/            # detail on demand, explicit "read when…" pointer in body
  examples/              # gold-standard output fixture (optional)
  evals/evals.json       # trigger + behavior cases (core/high-cost skills)
```
Frontmatter: `name`, `description` (what+when+exclusion, ≤170 chars local routing band), `license`, `metadata: {cluster, depth, version}`.

## Body contract
When/not · workflow · gates/evidence · failure modes · eval fixture · stop rule · DE triggers · provenance footer (source, license, date, held items). Anti-rationalization for high-cost skills. Defaults concrete, acceptance checks explicit, procedural not encyclopedic.

## System contract
- Registry (`capri-quantum-control/registry.json`): triggers EN+DE, cluster, cost, conflicts, permissions, soft-deps. Routing proof = held-out, same-author ceiling declared.
- Catalog/bundles generated deterministically (`build_catalog.py`), never hand-edited.
- Validator v2 (`validate_skills.py`): spec frontmatter, name=dir, desc sync skill.yaml, provenance, cross-refs, broken script/reference links, catalog sync. 0 issues gate.
- Pre-install scan + license read per skill; gap first; own words; attribution exact.
- Fitness: real use only; deepened ≠ proven; score claims need eval/verdict.
- GitHub mirror: `skills/` in Hamudifr/Capri is the published copy; local `custom-skills/` is installed copy; sync via PR, delete merged branch (branch budget).
