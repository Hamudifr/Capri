---
name: capri-train-small-llm
description: "Train tiny LLM from scratch, tokenizer pretraining SFT DPO distillation on small GPU/CPU, learning transformer internals. Not production model training."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-train-small-llm
Use when: Hamudi wants learn/train small LLM from scratch, transformer internals, tokenizer, pretrain/SFT/DPO/distill experiments, local tiny models.
Workflow: 1) Goal first: learning vs usable model; budget GPU-hours/cost free-first. 2) Data license + dedup + held-out split before training; never train on eval. 3) Baseline loss/perplexity + tiny overfit-one-batch sanity. 4) Scale ladder 1M->10M->64M, checkpoint/resume, log loss/tokens/sec/memory. 5) Eval held-out + qualitative prompts, compare baseline; report data/compute honestly, no capability inflation.
Gates: reproducible seed/config, checkpoint loads, eval not leaked, cost recorded. Stop if loss plateaus 2 evals or budget hit.
Anti-patterns: training before data audit, claiming intelligence from loss curve, paid compute without approval.
Provenance: pattern adapted jingyaogong/minimind Apache-2.0 https://github.com/jingyaogong/minimind trending 2026-12-19; own words.

## Depth 2026-12-20 (workflow-deepened, fitness unproven — no training run logged)
Failure modes: data leakage inflates eval (hash-check train/eval overlap); loss drops but generation garbage (qualitative prompts every checkpoint); checkpoint corruption (load-test each save).
Eval fixture: overfit-one-batch to near-zero loss before any scale-up; held-out perplexity vs bigram baseline; 10 fixed generation prompts scored blind vs previous checkpoint.
Stop rule: two evals without held-out improvement = stop, diagnose data/LR before more compute. Free/local first; paid compute needs Hamudi approval.
