# Skills provenance inventory

Per-skill provenance gate: own-authored first, never bulk-import. Arena head `6402490d` audited 2026-12-19.

## Landed on main (11, in skills/registry.json)
block-bypass-methodology, capri-audit, capri-bughunt, capri-converge, capri-digest, capri-github, capri-harden, capri-local-web-audit, capri-notion, capri-solve, visual-production. Own-authored; all 11 declare `license: MIT` in frontmatter (consistency completed 2026-12-19).

`block-bypass-methodology` is own-authored (arena `skills/capri-learned/block-bypass-methodology/SKILL.md`, blob `858f08e9a20e0397d1df395aeb215032f8df1649`), landed trimmed (Mindset section cut, deliberate-gate boundary added) with MIT frontmatter. It is not auto-evolved filler and must not be listed as held.

## Held: auto-evolved filler (no license, template evidence)
capri-skill-author, capri-verify, capri-solve-sat, capri-solve-setcover, and the remaining capri-learned/* skills other than block-bypass-methodology — 'Auto-evolved skill proposed from real swarm findings' templates. Held until individually rewritten with real evidence and license; never bulk-imported.

## Held: third-party collections
All other arena skills/ directories (vendor/framework collections) held pending per-skill license/provenance review. Registry validation fails closed on unregistered packages; vendor dirs are ignored, not imported.
