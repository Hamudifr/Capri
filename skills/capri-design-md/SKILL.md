---
name: capri-design-md
description: "DESIGN.md brand design systems for coding agents to match UI. Use implementing branded UI."
license: MIT
metadata:
  cluster: design
  depth: router
  version: "2"
---
# capri-design-md
**When:** implementing UI against a brand/design system, or creating DESIGN.md so future Capris match without re-deriving.
**Workflow:** 1) Extract tokens/rules: color, type scale, spacing, radii, motion, component states, do/don't — from source of truth, dated. 2) Write DESIGN.md as agent-readable contract: tokens named semantically, usage rules, accessibility floors. 3) Implement against it; deviations listed with reason, not silent. 4) Verify rendered result against system + Hamudi taste gate.
**Gates/evidence:** token values traceable to source; rendered check both themes/responsive; brand assets used only within license.
**Anti-patterns:** copying a famous brand's identity wholesale; tokens without usage rules; system worship overriding Hamudi's taste for his own artifacts.
**Capri:** per-source provenance in DESIGN.md; claim/ledger when system changes; snapshot-first — read relevant sections, not whole design repos.
**Done when:** implementation matches tokens/rules on rendered check; deviations listed with reasons.
**Failure modes:** tokens extracted from a screenshot guess instead of source (mark inferred, never present as brand truth); DESIGN.md drifts from implementation (date + source link, re-extract on change); dark/light or responsive state missing from contract (require both themes + breakpoints); license breach via copied brand assets/fonts (tokens/patterns only unless licensed).
**Eval fixture:** given a DESIGN.md with 5 tokens and a rendered page using 4 correctly + 1 off-token color — pass if deviation is named with token vs actual value and theme checked; fail if page is called matching.
**Stop rule:** if no source of truth exists, stop and ask Hamudi for reference — do not invent a brand system and call it theirs.
**DE triggers:** design system umsetzen, markenfarben, design vorgaben, farben und schrift, ui an design anpassen, design.md erstellen.

Provenance: adapted pattern from VoltAgent/awesome-design-md, MIT, https://github.com/VoltAgent/awesome-design-md. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
