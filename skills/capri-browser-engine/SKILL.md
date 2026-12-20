---
name: capri-browser-engine
description: "Ladybird independent browser engine web standards. Not browser automation."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-browser-engine
Use when: browser engine, web standards, Ladybird, rendering pipeline.
Workflow: HTML/CSS/JS pipeline, spec tests WPT, sandbox/security, perf profiling.
Gates: spec compliance measured, no compatibility claim without tests.
Provenance: clean-room concept LadybirdBrowser/ladybird trending 2026-12-19, own words.

## Depth 2026-12-19 (real use: browser game + Gojo viewer failures)
Owner/exclusions: owner for rendering-pipeline/spec questions; NOT capri-gamedev (game design), NOT capri-webapp-testing (app QA), NOT discord-browser (site operation).
Workflow: 1) Name layer failing: parse, style, layout, paint, composite, JS runtime, network. 2) Reproduce minimal page, one variable. 3) Check spec/WPT expectation before blaming code. 4) Profile frame: long tasks, layout thrash, image decode, GC. 5) Viewer delivery gate (earned): zero-fetch offline file, exact gzip length, per-primitive attributes, visible error fallback, size <600KB mobile.
Anti-patterns: CDN dependence for offline deliverable; fetch(data:) in sandboxed viewer; authoring-render as delivery evidence; broad rewrite for one layer defect.
Verification: minimal repro before/after, frame time measured, exported artifact opened logic tested, Hamudi device = final gate.

## Depth 2026-12-20
Failure modes: layout thrash from read/write interleave; composite-only animation mistaken for layout fix; WPT pass on desktop engine != mobile WebView behavior; sandbox CSP silently blocking workers/WASM.
Eval fixture: page with forced reflow loop -> identify layer, fix batched reads, frame time before/after recorded; pass = layer named correctly + measured improvement, fail = rewrite without profile.
Stop rule: no engine-compat claim without spec/WPT or device evidence; two layer guesses wrong -> minimal repro or stop.
DE triggers: browser engine, rendering pipeline, layout thrash, web standards, ladybird, darstellungs pipeline.
