---
name: capri-selfhosted-photos
description: "Immich self-hosted photo video management backup. Not cloud photo editing."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-selfhosted-photos
Use when: self-hosted photos, Immich, media backup/library.
Workflow: storage sizing, backup 3-2-1, import dedupe, ML search privacy, reverse proxy auth, restore drill.
Gates: private media aggregate/consent, tested restore before trust.
Provenance: clean-room concept immich-app/immich trending 2026-12-19, own words.
Honest tier: workflow-deepened 2026-12-20, still no real use (fitness unproven). Exclusions/owner: media-library skill (search) — this only self-host ops.

## Deepened 2026-12-20 (workflow, still no real deployment)
1. Inventory: count/size/formats, growth/yr -> storage = current*1.5 + 2yr growth; separate originals (immutable) from thumbnails/ML cache (regenerable).
2. Backup 3-2-1 before import: local disk + offsite/encrypted; backup DB and originals together, same snapshot timestamp or restore skews.
3. Import: copy never move, checksum dedupe (hash, not filename), keep folder/date metadata; test-import 100 files first.
4. Access: reverse proxy + auth + HTTPS only; never expose admin/DB ports; ML face/object search = biometric data, opt-in per person, local-only inference.
5. Restore drill (gate): restore to scratch, open 10 random originals + verify checksums + DB row counts; untested backup = no backup.
Failure modes: silent bit-rot (scrub schedule), DB/originals snapshot skew, dedupe deleting distinct edits, proxy auth bypass.
Eval fixture: given 2TB library + 300GB/yr, produce sizing, backup layout, drill steps; pass = all gates named, no port exposure.
