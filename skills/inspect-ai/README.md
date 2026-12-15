# Inspect AI — Source Preservation

Verbatim source preserved from [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai)
(MIT License, Copyright (c) 2024 UK AI Security Institute), the evaluation
framework for large language models created by the UK AI Security Institute.

## What is preserved

The core **evaluation methodology** documentation, which is the reusable
substance:

- `tasks.qmd` — Task definition: the fundamental unit of integration
  (dataset + solver + scorer), task options, parameters, solver-independent
  task design, and task reuse.
- `scorers.qmd` — Scorer selection: the four scorer forms (extract answer,
  text similarity, model-graded, custom rubric) and metric definition.
- `metrics.qmd` — Scoring metrics: accuracy, mean, var, std, stderr,
  bootstrap_stderr, ci, ci_wilson, frequency, categorical, krippendorff_alpha,
  and headline-metric selection.
- `scoring-workflow.qmd` — Deferred scoring (`--no-score`), re-scoring logs,
  and append-vs-overwrite score actions.
- `eval-logs.qmd` — Eval-log reproducibility: identity, metadata, log format,
  and analysis tools.
- `standard-scorers.qmd` — The built-in scorer catalog.
- `scoring-policy.qmd` — Scoring policy and failure tolerance.
- `README-UPSTREAM.md` — the upstream README.

## What is NOT reproduced

The `inspect_ai` Python engine (`src/inspect_ai/`, a full evaluation runtime
with model providers, solvers, the log viewer, and 200+ pre-built evals). The
reusable substance is the **evaluation discipline** — how to define tasks,
select scorers, compute metrics, manage the scoring workflow, and preserve
reproducible eval logs — which is adapted into the Capri pattern module
`capri_runtime/inspect_ai_patterns.py` (S758). The engine is external to the
adaptation.

## License

MIT — see the upstream [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai)
repository. This preservation is for attribution and reference; the adapted
pattern module is Capri's own deterministic distillation.
