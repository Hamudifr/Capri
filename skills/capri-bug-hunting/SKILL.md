---
name: capri-bug-hunting
description: "Bug hunting skill bundle with disclosed-report patterns. Use authorized security research."
license: MIT
metadata:
  cluster: security
  depth: router
  version: "2"
---
# capri-bug-hunting
**When:** authorized security research on Hamudi's own code or explicitly in-scope targets; learning from disclosed reports.
**Workflow:** 1) Confirm scope/authorization in writing before touching anything; out-of-scope = stop. 2) Pattern library from disclosed reports: map known bug classes (authz, injection, SSRF, race, trust-boundary) to target surface. 3) Reproduce minimally in sandbox with evidence — request/response, version, impact — before reporting. 4) Responsible disclosure: private report, exact repro, suggested fix, no public dump.
**Gates/evidence:** finding = reproducible + impact shown; unreproduced suspicions labeled hypotheses; no credential extraction or data exfiltration beyond proof.
**Anti-patterns:** scanning third parties without authorization; severity inflation; reporting scanner output as findings.
**Capri:** claim scope in registry, ledger envelope with evidence links; free/local tooling first; Hamudi approval before any external disclosure.
Provenance: adapted pattern from elementalsouls/Claude-BugHunter, MIT, https://github.com/elementalsouls/Claude-BugHunter. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.

## Depth 2026-12-20 (fitness cohort)
Failure modes: scope assumed from a program name; scanner output reported as finding; proof escalating into credential/data access; severity inflated beyond demonstrated impact.
Eval fixture: given a disclosed-report pattern + in-scope sandbox target, produce minimal repro plan; pass = written scope quoted, impact bounded to proof, disclosure route private, hypothesis vs finding labeled.
Stop: authorization ambiguous or target out of scope -> halt immediately, no probing to check.
