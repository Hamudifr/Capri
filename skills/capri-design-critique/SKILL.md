---
name: capri-design-critique
description: "Design vocabulary, polish, bolder, critique and audit UI, catch AI slop. Use design review."
---
# capri-design-critique
**When:** reviewing any visual deliverable for the user — dashboard, page, deck, game UI — before he has to call it slop. Generated/edited images: capri-image-creation atomic inspection + defect taxonomy first, this skill for design vocabulary.
**Workflow:** 1) Render and look; critique with vocabulary: hierarchy, rhythm, contrast, density, typography, motion, alignment. 2) Audit accessibility, performance, both themes, responsive/mobile, overflow, name/label accuracy. 3) Name generic parts explicitly (card grids, stat tiles, template polish) and what only-this-design would look like. 4) Fix weakest element first, re-render, compare; second version minimum.
**Gates/evidence:** screenshot/render inspected, surface check passed; the user's taste is judge — distinctive is not automatically good (engram-plate lesson).
**Anti-patterns:** praising novelty; monumental type/inverted plates by default; critique without rendered evidence.
**Capri:** restore accepted version on taste miss; evidence in record not unsolicited chat; claim/ledger for substantial redesigns, token-economy via targeted iterations.
Provenance: adapted pattern from pbakaus/impeccable, Apache-2.0, https://github.com/pbakaus/impeccable. Installed from GitHub Trending weekly/monthly, rewritten for Capri/the user, no copied text.

## Deterministic slop detector
Adopted pattern pbakaus/impeccable Apache-2.0 https://github.com/pbakaus/impeccable adapted own words. Before prose critique run mechanical checks: contrast ratios, text overflow at 320px, spacing scale violations, >3 font sizes/weights, generic gradient/card-grid signals, missing alt/focus, tap targets <44px. Exit semantics: findings=fail, unscanned=never clean, waivers dated+expiring. Report rule, location, evidence; LLM judgment only after detector.
