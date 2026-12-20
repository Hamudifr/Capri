---
name: capri-plugin-systems
description: "OpenAI Cursor plugin specification multi-harness bundle manifest permissions. Erweiterung Paketformat Berechtigungen. Not single skill."
license: own
metadata:
  cluster: orchestration
  depth: router
  version: "2"
---
# capri-plugin-systems
Use when: plugin specs, OpenAI/Cursor plugins, packaging skills/tools.
Workflow: manifest, permissions least-privilege, versioning, compatibility matrix, sandbox test, provenance.
Gates: scan before install, no credential access by default.
Provenance: clean-room concepts openai/plugins + cursor/plugins trending 2026-12-19, own words.

## Depth 2026-12-19 (real use: 83-skill catalog)
Owner/exclusions: owner for manifest/packaging/permissions of plugins+skills; NOT capri-skill-creator (authoring one skill), NOT capri-mcp-builder (server build).
Workflow: 1) Manifest: name, version, triggers, exclusions, permissions, provenance, license. 2) Least-privilege default: no credentials, no network, no exec unless declared+scanned. 3) Compatibility matrix host x version. 4) Sandbox install one, discovery+eval, then batch bounded. 5) Rollback path recorded.
Anti-patterns: bulk install; manifest/body mismatch; permission creep; unversioned updates.
Verification: scan_skill SAFE/CAUTION recorded, validator clean, routing fixture before/after.

## Depth 2026-12-20 (held-out routing failure)
Failure modes: manifest declares fewer permissions than code uses; host version drift; update without rollback; trigger overlap stealing single-skill authoring. Eval fixture: two paraphrase queries (EN+DE) must route top-3, sandbox install records scan+validator+rollback. Stop: any undeclared credential/network/exec permission = hold, do not install.
