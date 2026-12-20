---
name: capri-ui-ux-system
description: "UI UX design intelligence across platforms, design systems generation. Use product UI design."
license: MIT
metadata:
  cluster: design
  depth: workflow
  version: "2"
---
# capri-ui-ux-system
**When:** a product needs a coherent UI system — new app/game/dashboard, or inconsistent screens need unification.
**Workflow:** 1) Inputs: product purpose, audience (Hamudi first), platform constraints, real data shapes. 2) Generate system: layout grid, type, color (both themes), spacing, components + states, motion rules, accessibility targets. 3) Apply to hardest screen first (densest data), then simplest; fix system where screens strain. 4) Verify rendered: responsive, keyboard, contrast, overflow, empty/error states.
**Gates/evidence:** system doc + rendered screens inspected; claims of consistency checked across screens, not asserted.
**Anti-patterns:** system as decoration unused by screens; one-theme-only; component zoo with no real data; generic SaaS template for Capri artifacts.
**Capri:** Hamudi taste over system defaults; claim/ledger for system changes; token economy — reuse tokens/components, don't regenerate per screen.
Provenance: adapted pattern from nextlevelbuilder/ui-ux-pro-max-skill, MIT, https://github.com/nextlevelbuilder/ui-ux-pro-max-skill. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.

## System verification delta (2026-12-19)
Adopted pattern: addyosmani/agent-skills MIT https://github.com/addyosmani/agent-skills — anti-rationalization table + non-negotiable Verification section per skill, adapted own words. For UI systems: excuse "tokens defined"→rebuttal: hardest screen rendered with them?; "consistent"→same component/state compared across 3 screens; "accessible"→contrast ratios + focus order measured, not asserted.
Done-when checklist: tokens (color both themes/type/spacing) in one source file, component states (default/hover/focus/disabled/empty/error/loading) rendered, 320px + desktop no overflow, tap targets ≥44px, Hamudi taste gate or labelled unjudged. Exclusion: single artifact/page→capri-design owner, not a system; generated imagery→capri-image-creation first.
