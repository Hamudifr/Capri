---
name: capri-production-engineering
description: "Production-grade engineering skills for AI coding agents. Use production web software."
license: MIT
metadata:
  cluster: engineering
  depth: router
  version: "2"
---
# capri-production-engineering
**When:** anything user-facing or long-running: web apps, services, Capri runtime paths touching real state.
**Workflow:** 1) Budgets first: latency, error, token/cost, bundle/size. 2) Build with accessibility, security, observability as gates — structured logs, metrics, traces at boundaries, no secrets in logs. 3) Measure before optimizing: profile/benchmark, fix hottest proven bottleneck, re-measure. 4) Failure drills: timeouts, retries bounded, idempotency, rollback path.
**Gates/evidence:** benchmark numbers before/after, a11y + security checks run, dashboards/alerts named; unverified load claims labeled as such.
**Anti-patterns:** optimizing by intuition; observability added after incident; silent retries; paid infra without Hamudi approval.
**Capri:** free/local path first; claim before substantive work, ledger envelope with measurements; 429/block = hard stop, report, no endpoint switching.
**Done when:** budgets met with measurements, failure paths drilled, rollback named and tested or waived.
**Failure modes:** budgets declared but never measured; retries amplify an outage; observability logs secrets or nothing useful; rollback exists on paper, untested under real state; a11y/security treated as post-launch polish.
**Eval fixture:** one user-facing path drilled end-to-end — pass iff latency/error/token budgets are measured numbers, a forced timeout/failure degrades gracefully with bounded retries, and rollback restores prior state in the drill or is explicitly waived.
**Stop rule:** no rollback path or no measurement = stop before launch/merge and say so; never ship on intuition benchmarks.
Provenance: adapted pattern from addyosmani/agent-skills, MIT, https://github.com/addyosmani/agent-skills. Installed 2026-12-19 from GitHub Trending weekly/monthly, rewritten for Capri/Hamudi, no copied text.
