---
name: capri-local-inference
description: "Local LLM inference engines, quantization, Metal CUDA ROCm CPU offload, tokens/sec memory budgets. Not hosted API use."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-local-inference
Use when: running LLMs locally, choosing quantization/engine, GPU RAM SSD offload, inference speed/memory tuning, offline Capri models.
Workflow: 1) Hardware inventory VRAM/RAM/CPU, model license + size. 2) Quant ladder Q4/Q5/Q8 quality-vs-speed measured same prompts. 3) Benchmark tokens/sec, time-to-first-token, memory, perplexity/quality spot eval; thermal/power noted. 4) Context/KV-cache budget explicit; offload only measured win. 5) Pin engine/model hashes, reproducible launch config.
Gates: no speedup claim without same-prompt bench, quality regression checked, free/local first, no paid GPU without approval.
Anti-patterns: biggest model that loads, quant chosen by vibes, ignoring KV cache memory.
Provenance: patterns adapted antirez/ds4 MIT https://github.com/antirez/ds4 + magnitudedev/magnitude (license unverified, concept only) trending 2026-12-19; own words.

## Depth 2026-12-20 (workflow-deepened, fitness unproven — no local model run logged)
Failure modes: KV-cache OOM at long context despite weights fitting (budget weights+KV+overhead separately); quant quality cliff on code/math (spot-eval those, not chat vibes); thermal throttle skews bench (report sustained, not burst, tok/s).
Eval fixture: fixed 20-prompt set (chat/code/math/DE) across Q4/Q5/Q8 same engine: tok/s, TTFT, peak RAM, quality rubric. Pass = chosen quant within 5% quality of Q8 at measured speed win, else stay higher quant.
Hamudi context: tiny local LLM for token saving already rejected 2026-12-20 — do not re-propose without new evidence.
