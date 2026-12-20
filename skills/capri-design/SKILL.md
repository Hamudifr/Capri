---
name: capri-design
description: "Identity-driven design for Hamudi artifacts, real data over card grids, anti-slop critique. Dashboards/spaces/pages."
license: own
metadata:
  cluster: design
  depth: workflow
  version: "2"
---
# Capri Design — identity, not template

- Name the specific story first: whose artifact, what data, what only this could look like. If it works for any project unchanged, redesign.
- Visualize real structure: timelines with density, dependency/subsystem maps, state machines, gates, graphs with meaningful edges. Card grids and stat tiles flatten; use only when uniformity is the information.
- Typography is character: deliberate pairing, scale, rhythm, density variation. Editorial/ledger/terminal hybrids beat default sans dashboards for Capri.
- Interaction answers questions: scrub, filter by subsystem, trace connections, inspect evidence. Decorative tabs/cards get cut.
- Evidence-dense: every element shows fact, state, decision, or blocker. Snapshot vs live labeled honestly.
- Self-critique loop: render, inspect, name generic parts, fix weakest, re-render. Ship second version minimum. Ask: would Hamudi call this slop?
- Accessibility/mobile: no overflow, contrast in both themes, widget view is the identity in miniature, font fallbacks graceful.

## Routing (2026-12-19, Hamudi slop correction + general image system)
Any image creation/edit/art-direction -> load capri-image-creation FIRST (brief, references, DNA/style bible, composition, atomic inspection, defect taxonomy, feedback memory, eval set), then specialist: thumbnails/posters/social/game-marketing -> capri-thumbnail-media; named character -> capri-character-image; 3D/assets -> capri-visual-3d-pipeline. Generating without the topic skill loaded is the known failure mode.

Provenance: Hamudi directives/corrections 2026-12-18/19, own words.

## Design-cluster routing owner (2026-12-19 audit)
Overlap cluster = 9 skills; this skill is entry/owner, others are specialists — load owner + ONE specialist, not all: capri-anti-slop-design (generic-template scan), capri-design-taste (art direction before code), capri-design-critique (review rendered work), capri-ui-ux-system (multi-screen system/tokens), capri-design-md (brand DESIGN.md), capri-designer-builder + capri-stitch-design (tool-specific, only when that tool named), capri-image-creation (any generated/edited image, load first). Exclusions: named character→capri-character-image, 3D→capri-3d-character, thumbnail→capri-thumbnail-media.
Adopted pattern: anthropics/skills frontend-design, Apache-2.0 per-skill LICENSE.txt https://github.com/anthropics/skills — distinctive typography/layout over default AI aesthetics, adapted own words; per-folder license check mandatory (no root license; doc-coauthoring held, no license file). Verification: render desktop+mobile, both themes, name/label fields exact, restore point kept before redesign.
