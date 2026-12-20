# AI Atlas — read this before the tree

Generated deterministically by `capri_runtime/repo_atlas.py`.
Token costs are chars/4 estimates.

Repo: **457 files, ~1,000,149 tokens** naive full read.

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
| ci | 7 | 3,896 | workflows permission: App cannot edit; record fix, never weaken CI |
| coordination | 9 | 46,346 | claims coordinate, never authorize; bounded orchestration; leases/idempotency |
| core-cli | 19 | 83,172 | entry: capri = capri_core.__main__:main |
| docs | 51 | 33,629 | subordinate to AGENTS.md + Protocol v1 |
| eval | 3 | 9,812 | unavailable actuals stay unavailable |
| host | 5 | 29,021 | host owns identity/secrets/budgets |
| memory | 13 | 44,675 | provenance required; preservation-first; invalidate, never delete; additive dated updates only |
| research | 1 | 7,109 | primary sources; evidence vs inference |
| root | 24 | 23,149 |  |
| runtime | 52 | 234,515 |  |
| skills | 139 | 99,518 | per-skill provenance; never bulk import |
| tests | 127 | 344,056 | tests only for landed subsystems |
| token-economy | 4 | 14,124 | fail-closed when set; actuals from provider telemetry; estimator, not tokenizer |
| trust | 3 | 27,127 | fail-closed pattern layer; host composition explicit; guard+verifier before handler; issue #324 gate; PyNaCl optional, fail-closed |

## Task routes

| task | start files | tokens~ |
|---|---|---|
| trust-security | `capri_runtime/trust_boundary.py`, `capri_runtime/instruction_override_guard.py`, `capri_runtime/tools.py`, `tests/test_instruction_override_guard.py`, `tests/test_provenance_lifecycle.py` | 33,724 |
| eval-token | `capri_runtime/eval_harness.py`, `capri_runtime/eval_journal.py`, `capri_runtime/eval_recording.py`, `capri_runtime/token_estimate.py`, `capri_runtime/budgets.py`, `docs/EVAL_HARNESS.md` | 17,734 |
| memory-notion | `capri_runtime/memory.py`, `capri_runtime/memory_bridge.py`, `capri_runtime/notion_memory.py`, `AGENTS.md` | 25,149 |
| notion-ledger | `capri_runtime/notion_memory.py`, `capri_runtime/memory.py`, `AGENTS.md` | 21,617 |
| skills | `docs/principles/search-optimization.md`, `docs/principles/orchestration.md`, `capri_core/skill_validation.py` | 4,236 |
| quantum-control | `capri_runtime/quantum_control.py`, `docs/QUANTUM_CONTROL.md`, `tests/test_quantum_control.py` | 13,015 |
| coordination-lease | `capri_runtime/worker_registry.py`, `capri_runtime/sqlite_worker_registry.py`, `tests/test_worker_registry.py` | 32,467 |
| ci-pr | `AGENTS.md`, `.github/workflows/quality.yml` | 1,248 |

## Lessons -> eval loop

Every lesson names the eval/test that catches its regression. Packet includes matching lessons.

- **L1-sequential-github**: Parallel GitHub reviewers burn rate budget into 429; one sequential executor, ~3 calls/PR. Eval: tests/test_eval_harness.py quality gates; tokens/successful-task
- **L2-429-substring**: '429' substring in comment IDs/SHAs is not a rate limit; check response status. Eval: eval_harness quality gate: evidence required
- **L3-workflows-403**: GitHub App lacks workflows permission; record exact fix, never weaken CI. Eval: atlas gate note on .github/
- **L4-waiver-honesty**: Not-run trials/smokes and unverified migrations recorded as waived/unverified, never verified. Eval: capri_runtime/eval_harness.py waiver-honesty gate
- **L5-network-opt-in**: Network off by default; env-selected HTTP backend fails host opt-in gate; NullLLM default. Eval: host opt-in gate tests: env never enables HTTP
- **L6-optional-dep**: Heavy deps optional: guarded import, fail closed, optional extra (PyNaCl pattern). Eval: tests/test_provenance_lifecycle.py skip-honest
- **L7-distill-closure**: One subsystem per main-based PR; closure + blob SHAs; decouple unlanded imports host-injected. Eval: tracker inventory; one subsystem per PR
- **L8-evidence-record**: Evidence images in PR comment/ledger, not unsolicited in chat. Eval: eval_harness evidence-link gate
- **L9-atlas-first**: Read atlas + context packet before tree; smallest high-signal context; search before fetch. Eval: tests/test_repo_atlas.py packet savings vs naive read

## Branch hygiene

Projects are separate repos; main holds sections/groups; branches are
short-lived PR branches deleted after merge. Keep main + open-PR heads only.
