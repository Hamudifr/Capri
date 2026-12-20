---
name: capri-designer-builder
description: "Agent skills for designers and builders using coding agents. Use design-to-build workflows."
---
# capri-designer-builder
**When:** the user wants a designed thing built, not a mockup handoff — pages, widgets, dashboards, prototypes.
**Workflow:** 1) One loop: direction -> build -> render -> critique -> polish, same session, no design-doc detour. 2) Prototype fast with real data/structure, then polish with evidence: hierarchy, spacing, states (empty/error/loading), mobile. 3) Pre-delivery surface check: names, labels, overflow, contrast, widget/miniature view. 4) Ship editable source + rendered artifact; label snapshot vs live.
**Gates/evidence:** rendered output inspected, interactions actually work, second version visibly better than first or say why not.
**Anti-patterns:** pretty static mock with dead controls; generic card-grid filler; bloated nameplates/labels (simple surface mistakes irritate most).
**Capri:** the user taste gate, restore-on-miss; claim/ledger for substantial builds; free/local tooling, no paid design services without approval.
**Done when:** built artifact works, surface check clean, source editable, snapshot/live labeled.
**Failure modes:** polish before structure (pretty, wrong hierarchy); desktop-only check, mobile overflow/nameplate bloat ships; interactive-looking dead controls; snapshot data presented as live.
**Eval fixture:** dashboard with empty/error/loading states at phone width. Pass = all states render, labels fit, controls work, snapshot/live labeled, the user taste gate recorded verbatim.
**Stop rule:** two taste rejects in same direction = stop varianting, restore accepted version, ask for reference/example before next build.
Provenance: adapted pattern from MengTo/Skills, MIT, https://github.com/MengTo/Skills. Installed from GitHub Trending monthly, rewritten for Capri/the user, no copied text.
