---
name: capri-offensive-security-mcp
description: "Authorized pentest red team MCP orchestration scope evidence cleanup. Sicherheitstest Umfang Beweise. Not unauthorized."
license: own
metadata:
  cluster: security
  depth: router
  version: "2"
---
# capri-offensive-security-mcp
Use when: authorized pentest/red team tool orchestration, evidence-backed findings.
Workflow: written scope, asset allowlist, tool plan, evidence capture, severity, remediation, cleanup.
Gates: authorization first, no unauthorized targets, no destructive payloads, human approval consequential actions.
Provenance: clean-room concepts 0x4m4/hexstrike-ai, BaaRai/ARTEX AGPL, BitterSecurity/Decepticon trending 2026-12-19; own words no code.

## Depth 2026-12-19 (real use: security learning track)
Owner/exclusions: owner for authorized pentest orchestration; NOT capri-security-audit (own codebase), NOT capri-bug-hunting (disclosed programs).
Workflow: 1) Written scope + asset allowlist before any tool. 2) Recon read-only first, one target class. 3) Evidence per finding: request/response, severity, remediation. 4) Cleanup + report; consequential actions human-approved.
Anti-patterns: scope creep; destructive payloads; tool output as finding without verification; unauthorized targets ever.
Verification: scope doc exists, findings reproduced, cleanup confirmed.

## Depth 2026-12-20 (held-out routing failure)
Failure modes: scope creep beyond allowlist; scanner output reported unverified; cleanup skipped; destructive action without approval. Eval fixture: scope doc, reproduced finding with evidence, remediation, cleanup confirmation. Stop: authorization ambiguous = no tool runs.
