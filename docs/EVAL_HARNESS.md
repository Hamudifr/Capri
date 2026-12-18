# Eval harness

`capri_runtime/eval_harness.py` measures Capri evolution honestly.
Stdlib-only; no network; deterministic.

## Components

1. **Task records** — `TaskRecord` with `agent_id`, `task_id`, `task_type`,
   success, duration, estimated tokens, and actual tokens. Actual tokens are
   `None` when unavailable and are never invented. `summarize_tasks` reports
   tokens per successful task overall and by type, with measured/unmeasured
   denominators and token sources (actual / estimated / unavailable). This
   complements the token budgets and usage journal attribution: budgets
   reserve, the harness evaluates.
2. **Retrieval benchmark** — precision/recall@k for any search callable
   returning ranked ids, over a fixture corpus by default. Wire
   `memory.search_active` (or any store) by adapting its results to ids.
3. **Quality gates** — deterministic checks over report text: no
   fake-closure markers, evidence link/id present, waiver-honesty language
   when waivers are expected.

## Run

```sh
python -m capri_runtime.eval_harness --format markdown
python -m capri_runtime.eval_harness --format json --k 2
```

## Honesty rules

- Unavailable stays unavailable in JSON (`null`) and Markdown.
- Estimates are labeled estimated; actuals preferred when present.
- A gate passing is a text check, not proof the work is correct.
- Evolution claims require measured tokens/success and retrieval scores
  over time; one fixture run proves the harness, not improvement.
