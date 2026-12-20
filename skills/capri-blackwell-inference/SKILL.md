---
name: capri-blackwell-inference
description: "Basalt local inference NVIDIA Blackwell optimization. Not generic local inference."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-blackwell-inference
Use when: Blackwell GPU inference, basalt engine, kernel tuning.
Workflow: hardware capability check, precision formats, kernel bench, memory bandwidth, quality eval same prompts.
Gates: no speedup without bench, fallback non-Blackwell.
Provenance: clean-room concept jesdga95/basalt trending 2026-12-19, own words.
Honest tier: workflow-deepened 2026-12-20, still no real use (fitness unproven). Exclusions/owner: capri-local-inference (general) — this only Blackwell kernels.

## Deepened 2026-12-20 (workflow, no Blackwell hardware available here)
1. Capability probe first: GPU arch, VRAM, driver/CUDA, supported precisions (FP8/FP4) — no probe, no plan.
2. Baseline before kernels: same model/prompts/seed on current stack; record tok/s, TTFT, peak VRAM, quality set score.
3. One variable per bench: precision, batch, kernel, cache; report median of >=5 runs, warmup excluded, thermals noted.
4. Quality gate: perplexity or task eval delta vs FP16 baseline; faster-but-worse is a tradeoff to label, not a win.
5. Fallback path for non-Blackwell hosts must stay working; arch-specific code behind capability check.
Failure modes: benching cold cache, comparing different quantizations as kernel wins, VRAM OOM at long context only.
Eval fixture: given bench table with confounded precision+kernel change, pass = refuses speedup claim, names confound, proposes isolated rerun.
