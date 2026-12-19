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

## Host composition (recording real runs)

Nothing records by default and nothing reads the environment. A trusted
host explicitly constructs `EvalRecorder` (`capri_runtime/eval_recording.py`)
with a `SQLiteProviderUsageJournal`, an outcomes file path, and its agent
identity; passes `recorder.usage_observer` to `ToolOrchestrator`; and wraps
each unit of work in `with recorder.task(task_id, task_type):`. Provider
actuals are journaled with host-bound attribution, and the outcome is
persisted atomically when the task ends, success or failure. Usage observed
outside an active task and duplicate outcomes fail closed; recording
failures propagate instead of being swallowed. Longitudinal numbers start
only when a host actually runs this composition.

## Reliability: pass^k and regression gate (2026-12-19)

Repeated trials of the same case group by `case_id` (host-supplied in
outcomes JSON, fallback `task_id`). `reliability()` reports pass@1 and
pass^k (all first k trials succeed; tau-bench pattern adapted) with
eligible-case denominators — cases with fewer than k trials never count.
`regression_gate(baseline, candidate)` reports FAIL_TO_PASS,
PASS_TO_PASS, regressed, still-failing, new and missing cases; the gate
fails on any regression. One successful run is not reliability.
