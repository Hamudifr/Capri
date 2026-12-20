# AI Atlas — read this before the tree

Generated deterministically by `capri_runtime/repo_atlas.py`.
Machine-readable twin: `docs/atlas.json`. Token costs are chars/4 estimates.

Repo: **580 files, ~1,543,277 tokens** naive full read.

## 60-second AI start

1. `AGENTS.md` Golden Rules + mandatory cross-AI gate (claim before work).
2. This atlas: find your subsystem + gate below.
3. Context packet: `python -m capri_runtime.repo_atlas packet '<task>' --budget 8000`
   returns minimal ranked files + why + lessons. Read only those, then JIT-expand.
4. Merge gates: scan, exact-head CodeQL + Repository contract, clean, squash + head guard.
5. Finish: ledger entry, claim release, lesson -> eval link if you learned something.

## Entry points

- `capri = capri_core.__main__:main`
- `AGENTS.md (60-second AI start)`
- `docs/AI_ATLAS.md`
- `python -m capri_runtime.repo_atlas packet '<task>'`

## Subsystems

| subsystem | files | tokens~ | gates |
|---|---|---|---|
| c-bot | 15 | 52,684 |  |
| ci | 13 | 9,330 | workflows permission: App cannot edit; record fix, never weaken CI |
| coordination | 9 | 46,346 | claims coordinate, never authorize; bounded orchestration; leases/idempotency |
| core-cli | 19 | 83,517 | entry: capri = capri_core.__main__:main |
| docs | 106 | 203,501 | subordinate to AGENTS.md + Protocol v1 |
| eval | 7 | 17,768 | unavailable actuals stay unavailable |
| host | 5 | 29,021 | host owns identity/secrets/budgets |
| memory | 14 | 48,000 | provenance required; preservation-first; invalidate, never delete; additive dated updates only |
| research | 12 | 25,678 | primary sources; evidence vs inference; curated; subordinate to AGENTS.md |
| root | 61 | 100,828 |  |
| runtime | 87 | 321,832 |  |
| rust | 4 | 8,803 |  |
| self-improvement | 4 | 18,280 | adoption security gates |
| skills | 12 | 11,062 | per-skill provenance; never bulk import |
| solvers | 7 | 35,252 | brute-force verified |
| swarm | 2 | 24,041 | network off by default; NullLLM default |
| tests | 196 | 466,083 | tests only for landed subsystems |
| token-economy | 4 | 14,124 | fail-closed when set; actuals from provider telemetry; estimator, not tokenizer |
| trust | 3 | 27,127 | fail-closed pattern layer; host composition explicit; guard+verifier before handler; issue #324 gate; PyNaCl optional, fail-closed |

## Task routes

| task | start files | tokens~ |
|---|---|---|
| trust-security | `capri_runtime/trust_boundary.py`, `capri_runtime/instruction_override_guard.py`, `capri_runtime/tools.py`, `tests/test_instruction_override_guard.py`, `tests/test_provenance_lifecycle.py` | 33,724 |
| eval-token | `capri_runtime/eval_harness.py`, `capri_runtime/eval_journal.py`, `capri_runtime/eval_recording.py`, `capri_runtime/token_estimate.py`, `capri_runtime/budgets.py`, `docs/EVAL_HARNESS.md` | 17,504 |
| memory-notion | `capri_runtime/memory.py`, `capri_runtime/memory_bridge.py`, `capri_runtime/notion_memory.py`, `AGENTS.md` | 30,008 |
| notion-ledger | `capri_runtime/notion_memory.py`, `capri_runtime/memory.py`, `AGENTS.md` | 26,476 |
| distill-arena | `docs/DISTILL_RESEARCH_INDEX.md`, `AGENTS.md` | 6,476 |
| skills | `skill_registry.py`, `skill_adoption.py`, `skill_evolution.py`, `skill_update_apply.py` | 18,280 |
| swarm-solvers | `swarm_harness.py`, `swarm_self_improve.py`, `solve_engine.py` | 34,100 |
| quantum-control | `capri_runtime/quantum_control.py`, `docs/QUANTUM_CONTROL.md`, `tests/test_quantum_control.py` | 13,015 |
| coordination-lease | `capri_runtime/worker_registry.py`, `capri_runtime/sqlite_worker_registry.py`, `tests/test_worker_registry.py` | 32,467 |
| ci-pr | `AGENTS.md`, `.github/workflows/quality.yml` | 6,107 |

## Lessons -> eval loop

Every lesson names the eval/test that catches its regression. Packet includes matching lessons.

- **L1-sequential-github**: Parallel GitHub reviewers burn rate budget into 429; one sequential executor, ~3 calls/PR. Eval: tests/test_eval_harness.py quality gates; tokens/successful-task
- **L2-429-substring**: '429' substring in comment IDs/SHAs is not a rate limit; check response status. Eval: eval_harness quality gate: evidence required
- **L3-workflows-403**: GitHub App lacks workflows permission; record exact fix, never weaken CI. Eval: atlas gate note on .github/
- **L4-waiver-honesty**: Not-run trials/smokes and unverified migrations recorded as waived/unverified, never verified. Eval: capri_runtime/eval_harness.py waiver-honesty gate
- **L5-network-opt-in**: Network off by default; env-selected HTTP backend fails host opt-in gate; NullLLM default. Eval: swarm_harness tests: env never enables HTTP
- **L6-optional-dep**: Heavy deps optional: guarded import, fail closed, optional extra (PyNaCl pattern). Eval: tests/test_provenance_lifecycle.py skip-honest
- **L7-distill-closure**: One subsystem per main-based PR; closure + blob SHAs; decouple unlanded imports host-injected. Eval: atlas routes distill-arena; tracker inventory
- **L8-evidence-record**: Evidence images in PR comment/ledger, not unsolicited in chat. Eval: eval_harness evidence-link gate
- **L9-atlas-first**: Read atlas + context packet before tree; smallest high-signal context; search before fetch. Eval: tests/test_repo_atlas.py packet savings vs naive read

## Branch hygiene

425 remote branches observed 2026-12-19: fix 128, feat/feature 121, docs 46,
research 40, distill 18 (merged slices, deletable candidates), capri-termux-claim 22
(likely stale), arena 2 (trackers #332 stack, keep). Delete nothing without Hamudi
explicit approval; inventory in PR/issue comment.
