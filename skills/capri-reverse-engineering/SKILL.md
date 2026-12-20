---
name: capri-reverse-engineering
description: "Reverse engineering apps and binaries with agent skills. Use authorized RE analysis."
license: MIT
metadata:
  cluster: security
  depth: router
  version: "2"
---
# capri-reverse-engineering
**When:** understanding an authorized binary/app/protocol Hamudi owns or may analyze — interop, debugging, security learning.
**Workflow:** 1) Behavior first: black-box inputs/outputs, network/file traces in sandbox. 2) Static next: strings, imports, disassembly/decompilation of relevant functions only — search/hunks, not whole-binary dumps. 3) Native/dynamic last: debugger, hooks, controlled inputs; hypothesis -> experiment -> evidence per claim. 4) Document format/protocol with confidence labels.
**Gates/evidence:** every claim tied to offset/trace/repro; sandbox execution, no credential extraction, no bypassing protections on others' software.
**Anti-patterns:** running unknown binaries on host; treating decompiler output as truth; copying proprietary code into Capri.
**Capri:** claim + ledger, token economy via targeted ranges; license/provenance checked before reusing any pattern; waivers named.
**Done when:** documented behavior reproduces from evidence; unknowns labeled, nothing copied beyond license.
**Failure modes:** executing unknown binary outside sandbox; decompiler output treated as ground truth; scope creep into credential extraction or protection bypass on others' software; whole-binary dumps burning context.
**Eval fixture:** analyze a known small binary/protocol capture; pass = documented behavior reproduces from offset/trace evidence with confidence labels; fail = claim without repro or unsandboxed execution.
**Stop rule:** authorization unclear = stop and ask Hamudi; two hypotheses failing experiments = document unknowns, do not guess further.
**DE triggers:** binary analysieren, protokoll verstehen, dateiformat knacken, reverse engineering, dekompilieren.
Provenance: adapted pattern from morluto/rea, MIT, https://github.com/morluto/rea. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
