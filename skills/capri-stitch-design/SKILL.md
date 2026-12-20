---
name: capri-stitch-design
description: "Agent skills for Stitch MCP design generation. Use Stitch design workflows."
license: Apache-2.0
metadata:
  cluster: design
  depth: router
  version: "2"
---
# capri-stitch-design
**When:** generating/iterating screens via Stitch MCP, or exporting its tokens/code into a real build.
**Workflow:** 1) Brief precisely: purpose, real content/data, constraints, Hamudi taste direction — vague prompts yield generic screens. 2) Iterate screens in small steps; compare variants against anti-slop test. 3) Export tokens/code, then rebuild/refine in editable source; generator output is draft, not deliverable. 4) Render final in browser, surface-check names/labels/overflow/themes.
**Gates/evidence:** final rendered artifact inspected; license/terms for generated assets checked; snapshot vs live labeled.
**Anti-patterns:** shipping generator claims unverified; template polish; paid tiers/credits without Hamudi approval (free allowance verified first).
**Capri:** claim/ledger for substantial design work; evidence in record, not unsolicited chat images; restore accepted version on taste miss.
**Done when:** final browser render — not generator preview — passes surface + taste checks.
**Failure modes:** generator invents content Hamudi never gave; exported code is uneditable soup; preview looks fine but real viewport/theme breaks; free allowance silently exhausted into paid credits.
**Eval fixture:** one screen brief with real data — pass iff exported tokens/code rebuild in editable source, final browser render matches at mobile+desktop in both themes, and no placeholder content survives.
**Stop rule:** two variant rounds still generic = stop generating, return to art direction/references (capri-design-taste); never spend credits to escape a weak brief.
Provenance: adapted pattern from google-labs-code/stitch-skills, Apache-2.0, https://github.com/google-labs-code/stitch-skills. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
