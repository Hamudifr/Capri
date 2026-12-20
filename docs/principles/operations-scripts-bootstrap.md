# Operations Scripts & Bootstrap — WARM, current principle
Compiled 2026-12-20 when code moved to capri-runtime; principle here, scripts there.

## Principle
Repeatable operational checks become deterministic scripts with root-cause failure messages, never prose reminders.
When: probe validation, backup, toolchain bootstrap, branch/memory/drift budgets, skill scanning/cataloguing.
Gate: script fails closed, names the fix, runs in CI or health gate; a broken checker is a failure, never silent.
Evidence: probe JSON validated by unit-tested logic; keep-alive layers independent (pg_cron, workflow, alerting).
Pointer: scripts/ + tools/skill-scripts/ in https://github.com/Hamudifr/capri-runtime (pinned 83bb8455); Capri workflows fetch pinned helpers, secrets stay in Capri.
