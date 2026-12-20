# Repo revamp manifest — COLD, complete 2026-12-20, search only
Verdict: compile knowledge to short general .md, keep only code that runs/enforces/proves, delete trash. Approved by Hamudi 2026-12-20 ("do what you think is the best").

## Keep
- skills/ .md only (knowledge itself; SKILL.md frontmatter is the label).
- capri_core/ (CLI entry `capri`) + capri_runtime/ enforcement slice: host gate, trust boundary, checkpoint/restore, sync/replication, eval recording, run contract, quantum routing, atlas, budgets, dispatch/worker registry. capri_core and capri_runtime are not duplicates: CLI vs library.
- tests/ only for kept code. .github/ workflows: only deleted-tree workflows removed / CodeQL matrix trimmed via deploy-key push.
- Workflow-coupled, held: supabase/ + docs/db migrations + scripts/check_probe.py + scripts/backup_offsite.py (live free-plan project, daily keep-alive probes it — verified in .github/workflows/keep-alive.yml; deleting risks the live backend), capri_runtime/discord_relay.py (fetched raw by discord-relay workflow), benchmarks/memory_retrieval + benchmarks/knowledge_graph (run by Repository contract CI).

## Convert to .md, then delete code
Principles compiled in docs/principles/ (15 short docs). Groups: root solvers/swarm/meta, capri_runtime *_patterns + knowledge modules (agent_comparison, forecasting, fact_extraction, weighted_scorecard, conformal_calibration, cryptanalysis, deep_research_synthesis, error_handling, retry_policy, metrics, context_budget, config_gc/health, coverage_audit, delivery_gate, skill_comply, strategic_compact, verification_loop, workspace_surface_audit, notion_*, openai_responses, research_*/strategy_* knowledge parts), benchmarks/evals/research/labs/tools not run by CI, docs sprawl 94 -> ~12 canonical + arena archive + principles.

## Delete
skills/skill.yaml mirror + skills/*.json, dead tests for converted modules, c/ + rust/ experiments (archive note: docs/principles/systems-learning.md; history preserves), c-bot-concord-msglimit-fix/ (belongs to c-bot repo), requirements.txt (Vercel site paused/removed; app.py already deleted), stale docs subdirs + docs/atlas.json (regenerable), superseded root skill scripts.

## Stages
1. This manifest + principles + short AGENTS.md.
2. Root trash + c-bot + app.py.
3. skill.yaml/json mirror.
4. Converted runtime modules + dead tests.
5. Docs sprawl + benchmarks/evals/research/labs/tools.
6. c/rust.
Each stage: exact-head CodeQL + Repository contract green, squash, verify main. Gate fail = stop stage, record blocker.

## Stage status
- Root stage (#497): root solvers/swarm/meta, c-bot, smoke/verify scripts deleted; knowledge compiled into docs/principles/ and principle-only capri-* skills. scripts/bootstrap_toolchain.sh HELD (toolchain dependency risk; delete only with Makefile/toolchain edit proven). smoke_lora deletion = LoRA e2e smoke WAIVED, not verified. c-bot sole-copy history retrieval: git show 6fa4d82f9c5ffff3e73d312ba4149023c9784db2:c-bot-concord-msglimit-fix/README.md (pre-delete main 6fa4d82f9c5ffff3e73d312ba4149023c9784db2).

- Convert-runtime stage (#495): knowledge modules compiled into docs/principles/, code deleted. HELD capability adapters: capri_runtime/notion_memory.py, notion_rest.py, openai_responses.py (kept notion_smoke/atlas/test dependents) — delete only when dependents migrate.

- Skill-mirror stage (#492): skill.yaml/registry/bundles/evals JSON deleted; validator + catalog read SKILL.md frontmatter only; pre-delivery-surface-check renamed kebab-case. Local tools/skill-checks mirror still YAML-based — owed outside repo, not edited here.

- Benchmarks stage (#496): non-CI benchmarks/evals/research/labs/tools + their tests/workflows deleted; evidence compiled into docs/principles/benchmarks-evidence.md. Kept: benchmarks/__init__.py, memory_retrieval, knowledge_graph.

- C-rust stage (#498): c/, rust/ccel-core/, rust-toolchain.toml, c-migration/rust workflows, parity test deleted; CodeQL python+javascript-typescript only. Separate-repo candidate: systems c/rust. Required-checks strand risk: unverified server-side (connector does not expose branch protection).

- Docs stage (#493) + final index: unique facts compiled into docs/RUNTIME.md, HOST_GATE_WIRING, EVAL_HARNESS, principles, CONTRIBUTING; docs sprawl deleted; README/docs index/OVERVIEW slimmed; atlas.json generation stripped, AI_ATLAS regenerated. Revamp complete; holds remain as recorded. Projects = separate repos; no long-lived project branches.


## Split complete 2026-12-20
Code moved to https://github.com/Hamudifr/capri-runtime (pinned 83bb8455); Capri 0 .py, all code groups compiled into .md sections (docs/RUNTIME.md + principles). Source tree tagged pre-runtime-split. Supabase/docs-db live-held here; secret workflows stay here fetching pinned helpers.
