---
name: capri-systems-programming
description: "C/Rust systems, ownership, concurrency, FFI, sanitizers, performance. Benchmark before claims."
license: own
metadata:
  cluster: engineering
  depth: workflow
  version: "2"
---
# capri-systems-programming
Use when: C/Rust systems code, memory ownership, concurrency, OS interfaces, performance, FFI.
Provenance: adopted 2026-12-19 from Hamudi's Notion "Capri — Systems Programming, C/Rust & FFI Engineering" (422ac690-5d26-8105-b87d-f9e19639096d). Own material, condensed.
Rules: ownership/lifetime explicit before code; bounds/overflow checked; concurrency invariants stated; FFI boundary = trust boundary (validate lengths, nulls, encoding); benchmark before performance claims, profile before optimizing; sanitizers/tests at boundaries; smallest correct version first; report compiler/flags/target actually tested (Hamudi env reported Alpine/musl/aarch64, Clang — re-verify, don't assume).
Workflow: spec ABI/memory ownership->minimal C/Rust->sanitizers/valgrind->fuzz boundaries->bench. Gates: no UB, error paths tested, portable flags. Anti: clever macros, unchecked alloc. Done: tests+sanitizer clean+README build.
Provenance: deepened 2026-12-19 audit, own words.

## Evolution gates (2026-12-19)
Verification: build exact compiler/flags/target stated; ASan/UBSan+tests boundary cases (0,1,max,overflow,null); bench baseline vs candidate same input, median+spread, no perf claim from one run. Anti-rationalization: "works on my machine"→target env re-verified; "fast enough"→profile; "C is simple"→ownership/UB audit. Fitness: record uses/failures in ledger; deepen only on real failure.
