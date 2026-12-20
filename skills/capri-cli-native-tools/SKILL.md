---
name: capri-cli-native-tools
description: "Making software agent-native via CLI interfaces. Use designing agent tool interfaces."
license: Apache-2.0
metadata:
  cluster: agent
  depth: router
  version: "2"
---
# capri-cli-native-tools
**When:** designing/building CLI tools Capri (or any agent) will drive — Capri runtime commands, wrappers, automation.
**Workflow:** 1) Contract first: deterministic behavior, machine-readable output (JSON mode), meaningful exit codes, --dry-run for writes, --help that teaches. 2) Least-privilege commands, host-injected credentials, no env-selected network backends — explicit host opt-in only. 3) Idempotent where possible; bounded output with fields/limit flags for token economy. 4) Test via real entry points: success, failure, adversarial input, timeout.
**Gates/evidence:** contract tests pass; error shapes stable and documented; no secrets in args/logs/output.
**Anti-patterns:** human-only prose output agents must scrape; interactive prompts in automation paths; silent partial success.
**Capri:** claim/ledger for substantial tools; waiver honesty for untested platforms; free/local first, no paid APIs without approval.
**Done when:** contract tests pass through real entry points; output bounded and parseable.
**Failure modes:** JSON mode drifts from human mode; exit 0 on partial failure; unbounded list output burns context; dry-run still writes via a side path; argv leaks secrets into process lists/logs.
**Eval fixture:** one write command run four ways — success, invalid input, dry-run (assert no state change), forced downstream failure — pass iff exit codes differ correctly, stdout parses as JSON in all four, output stays under the declared field/limit bound.
**Stop rule:** if a command cannot be made idempotent or dry-runnable, stop and surface the risk to Hamudi before wiring it into automation; never paper over with retries.
Provenance: adapted pattern from HKUDS/CLI-Anything, Apache-2.0, https://github.com/HKUDS/CLI-Anything. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
