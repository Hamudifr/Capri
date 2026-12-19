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
python -m capri_runtime.eval_harness --journal-db capri.db --outcomes outcomes.json
```

## Usage-journal wiring

`capri_runtime/eval_journal.py` adapts the real provider usage journal
(`SQLiteProviderUsageJournal`, `provider_usage_events`) into task records:
actual tokens summed per `(agent_id, task_id)`, duration from provider
latency (`None` when any event lacks it), evidence from event hashes.
The journal records no outcome or task type by design, so the host
supplies `--outcomes` JSON: `{"task_id": {"success": true,
"task_type": "merge", "tokens_estimated": 123}}`. Tasks without a valid
outcome are counted unresolved and excluded from denominators;
unattributed and malformed events are counted by category, never
repaired into fake actuals. Database access is read-only.

## Honesty rules

- Unavailable stays unavailable in JSON (`null`) and Markdown.
- Estimates are labeled estimated; actuals preferred when present.
- A gate passing is a text check, not proof the work is correct.
- Evolution claims require measured tokens/success and retrieval scores
  over time; one fixture run proves the harness, not improvement.
