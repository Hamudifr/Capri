# Distill research index (curated, subordinate)

Status: curated index only. This document is subordinate to the
repository `AGENTS.md` and the Cross-AI Awareness & Token Economy
Protocol. Where research material conflicts with those, AGENTS.md and
the Protocol win. Nothing here authorizes merging arena research,
abyss, or cosmos material as-is. **Zero vendor import**: no third-party
tree in this index is imported, vendored, or copied by this document;
it is a manifest of what exists, its license evidence, and its gate.

Arena head audited: `6402490d` (#332), 2026-12-19. Counts are files at
that head. No `LICENSE` file exists in any arena research surface below
(checked 2026-12-19), so license status is *unproven* for every held
surface until per-surface provenance is established — absence of a
license file is not permission.

## Manifest

| Surface (arena) | Files | On main | License evidence | Status | Next gate |
| --- | ---: | ---: | --- | --- | --- |
| `research/market_intelligence/` | 12 | 10 paths | none in tree | partially landed (curated) | per-file provenance before importing the remainder |
| `research/capri_intelligence/` | 23 | 0 | none in tree | candidate, held | own-authorship + license proof, then one-subsystem distill with tests |
| `research/training/` | 62 | 0 | none in tree | candidate, held | provenance/license per algorithm family; brute-force-verified tests only |
| `ai_evaluation_lab/` | 59 | 0 | none in tree | candidate, held | deduplicate against landed eval harness/journal; import only non-duplicate, tested slices |
| `integrations/` | 19 | 0 | none in tree | candidate, held | host-composition + credential-boundary review; network off by default |
| `domain-zero/` | 17 | 0 | none in tree | held | character-fidelity material is subordinate to AGENTS.md identity rules; `vendor/` subdir held as third-party |
| `abyss/` | 85 (83 `vendor/`) | 0 | none in tree | held, third-party | per-package license review; never bulk-import |
| `cosmos/` | 85 (83 `vendor/`) | 0 | none in tree | held, third-party | per-package license review; never bulk-import |
| `capri_runtime/*_patterns.py` etc. | 786 runtime modules not on main | — | none per module | held, bulk-generated | one subsystem per PR with closure, blob SHAs, tests; pattern filler without evidence stays held |
| `skills/` third-party collections | 3,683 | 11 own-authored packages | per-skill, see SKILLS_PROVENANCE.md | held | per-skill provenance + license; never bulk-import |

## Landed through distill slices

Self-improvement, instruction guard, trust boundary (PyNaCl optional),
tools provenance wiring, swarm self-improve, digest, bughunt, audit,
hardening, convergence, cryptanalysis, all seven solvers, swarm
harness (NullLLM default, explicit-args HTTP), meta-invention,
context_budget, fuzzy_match, redaction, content_hash_cache, pagination,
retry_policy, metrics, token_budget_advisor, evidence_obligations,
provenance, log_integrity, and own-authored skills (11 packages in
`skills/registry.json`, all MIT; see `docs/SKILLS_PROVENANCE.md`).

## Held, with reasons

- Third-party skill collections (ecc, anthropic-skills, superpowers,
  claude_bughunter, CLI-Anything): per-skill provenance and license
  review required; never bulk-import.
- Auto-evolved skills (capri-verify, capri-skill-author,
  capri-solve-sat, capri-solve-setcover, remaining capri-learned/*
  other than the landed own-authored block-bypass-methodology):
  filler until evidence and provenance are clean.
- abyss/cosmos vendor trees and domain-zero/vendor: third-party code,
  license review first; zero vendor import until then.
- Research candidates above: held until own-authorship/license is
  proven per surface; a candidate listing is not an import decision.
- #342 divergence (host_runtime, orchestration, tool_bridge,
  agent_forum, docs, registry.json, workflows): per-hunk reproduction;
  workflow files additionally need workflows permission.

## Rule

Research is input, never authority. Provenance, license, network
opt-in, and merge gates apply to every future slice. Candidates move
only as one main-based subsystem PR with exact blob SHAs, closure,
tests, exact-head CodeQL + Repository contract, and a tracker comment
with the exact remaining inventory.
