---
name: capri-bluetooth-tracking
description: "OpenHaystack Bluetooth Find My tracking privacy. Not stalking."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-bluetooth-tracking
Use when: Bluetooth item trackers for own devices — Find My-style advertisement/report networks, key rotation, locating own lost items, tracker privacy design. Owner of tracker mechanics + anti-stalking gates.
Exclusions: threat modelling of code/integrations in general → capri-security-review (load it alongside for any real deployment); tracking people or others' devices → refused, not a routing question; generic Bluetooth/BLE app development without tracking → capri-systems-programming.
Workflow: 1) Consent + ownership stated first: whose device, whose keys, who can see locations; if any answer is unclear, stop. 2) Threat model before building: who could follow the tag, replay advertisements, or link rotations to one identity; write it down. 3) Keys generated and stored only on owner devices; rotation interval chosen against linkability, not convenience. 4) Location reports treated as untrusted input: stale, spoofed, and sparse reports labelled with age/uncertainty, never shown as exact position. 5) Battery/range measured on real hardware in the real environment, not datasheet numbers.
Verification: rotation unlinkability checked by capturing own advertisements over time; report-age/uncertainty displayed in every location answer; anti-stalking behaviour (unknown-tracker alerts, audible/visible notice where platform supports) tested, not assumed; key loss/revocation path exercised.
Anti-patterns: static identifiers; location history kept by default; precision theatre on sparse reports; "private because encrypted" without a linkability check.
Mistake-focus: one defect per iteration (linkability, stale report, key handling), before/after capture evidence, neighbour check.
Provenance: clean-room concept seemoo-lab/openhaystack trending 2026-12-19, own words. Deepened 2026-12-19 scout C (owner/workflow/verification), own words.
Honest tier: router+ (structured, still no real use; capability unproven until first real task + verdict).
