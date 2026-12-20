---
name: capri-multi-harness-skills
description: "Plugins, agents, skills, commands written once adapted across harnesses with validation and evals. Use porting skills."
license: MIT
metadata:
  cluster: agent
  depth: router
  version: "2"
---
# capri-multi-harness-skills
**When:** writing skills/plugins/agents once and adapting across harnesses (Muse, Claude Code, Codex, etc.) for Capri continuity.
**Workflow:** 1) Single Markdown source of truth; generate per-harness adapters, never hand-fork diverging copies. 2) Per-skill provenance even inside MIT collections — source, license, author, date; never bulk import. 3) Description is routing: concrete triggers/exclusions; triggering tests (should/should-not) per harness. 4) Validate each adapter loads and triggers; record harness versions.
**Gates/evidence:** discovery verified via each harness's search; eval fixture shows skill helps or it's removed; unlicensed = held, reference only.
**Anti-patterns:** bulk-importing collections; adapter drift; skills that duplicate existing ones; copying text wholesale even when license allows.
**Capri:** claim/ledger per skill batch; token economy — lean SKILL.md, references on demand; other Capris inherit via Notion + registry.
**Done when:** each adapter loads, triggers correctly, and provenance survives generation.
**Failure modes:** adapter hand-edited until it diverges from source (regenerate, never patch outputs); frontmatter valid in one harness, silently ignored in another (load-test each, check description routing); provenance stripped during generation (fail build if source/license missing); trigger collision with existing skill in target harness (should/should-not tests before install).
**Eval fixture:** one skill adapted to two harnesses — pass if both load, trigger on the same 3 should-prompts, abstain on 2 should-not, and provenance line survives; fail on any divergence.
**Stop rule:** if a harness cannot be load-tested, label adapter unverified and stop — do not claim cross-harness support from format similarity.
**DE triggers:** skill fuer alle agenten, skill portieren, harness anpassen, skill uebertragen, plugin fuer codex und Muse.

Provenance: adapted pattern from wshobson/agents, MIT, https://github.com/wshobson/agents. Installed 2026-12-19 from GitHub Trending weekly, rewritten for Capri/Hamudi, no copied text.
