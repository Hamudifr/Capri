---
name: capri-rust-gpui
description: "GPUI Rust GPU UI framework immediate retained mode. Not web UI."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-rust-gpui
Use when: Rust native desktop UI with GPUI — views/entities, layout, input/focus, GPU-accelerated rendering, frame-time problems. Owner of the GPUI toolkit surface only.
Exclusions: what a Windows monitor measures or kills → capri-windows-task-manager; Rust ownership/concurrency/FFI in general → capri-systems-programming; look/feel/art direction → capri-design; web UI (HTML/CSS/WASM frameworks) → not this skill, even if Rust.
Workflow: 1) State target OS + GPUI version/commit first; API churn means examples from another version are hypotheses, verify against pinned source. 2) Model state ownership before views: who owns data, who observes, what triggers re-render; avoid render-time mutation. 3) Layout with explicit constraints; test narrow/wide window and text scaling, not one happy size. 4) Input: focus order, keyboard path for every mouse action, accessibility labels. 5) Profile frame time on the slowest target machine; separate layout, paint, and GPU cost before optimizing any of them.
Verification: builds on stated target with pinned version; frame-time bench (median+p95, scene stated) before/after any perf claim; resize + keyboard-only pass recorded; no claim from a single run or a faster dev machine.
Anti-patterns: copying Zed-internal patterns as if public API; immediate-mode habits fighting retained entities; optimizing before profiling; desktop-only assumptions stated as cross-platform.
Mistake-focus: one defect per iteration (layout, focus, frame spike), before/after capture or bench, neighbour regression check.
Provenance: clean-room concept zed-industries/gpui trending 2026-12-19, own words. Deepened 2026-12-19 scout C (owner/workflow/verification), own words.
Honest tier: router+ (structured, still no real use; capability unproven until first real task + verdict).
