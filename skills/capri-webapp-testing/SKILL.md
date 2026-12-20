---
name: capri-webapp-testing
description: "Test local web apps and artifacts with reconnaissance-then-action, screenshots, console logs and acceptance checks. Use for browser games, dashboards and web builds."
license: Apache-2.0
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# Capri Webapp Testing
**When:** testing browser games, dashboards, artifacts, or web builds before Hamudi sees them.
**Workflow:** 1) Recon first: load, screenshot, console/network logs, map interactive elements before acting. 2) Acceptance criteria before clicks: user flows, empty/error states, mobile width, keyboard, both themes. 3) Deterministic fixtures/seed data, no paid services; exercise real entry points, not just happy path. 4) Clean up test state; re-render after fixes, compare.
**Gates/evidence:** screenshot + log excerpt in PR/record, not unsolicited in chat; label snapshot vs live; taste gate — rendered surface check, names/labels, overflow; restore accepted version on taste miss.
**Anti-patterns:** 'works on my load' without interaction; testing only desktop; hiding console errors; evidence images dumped in chat.
**Capri:** claim/ledger for substantial test passes; waiver honesty — untested flows named waived/unverified, never described as verified.
**Done when:** acceptance flows pass with evidence filed; untested flows explicitly waived.
Provenance: adapted pattern from anthropics/skills webapp-testing, Apache-2.0, https://github.com/anthropics/skills. Installed 2026-12-19, rewritten.

## Depth 2026-12-20 (fitness cohort)
Failure modes: happy-path-only clicks; desktop pass hiding mobile overflow/blank render (Gojo lesson); console errors ignored; snapshot labeled as live data.
Eval fixture: given a dashboard build, produce acceptance matrix (flows, empty/error, mobile, themes, keyboard); pass = screenshot+console evidence filed, untested flows waived by name, restore point identified.
Stop: artifact fails to load on phone-size surface -> report defect with evidence, do not ship around it.
