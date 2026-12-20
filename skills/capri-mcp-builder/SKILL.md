---
name: capri-mcp-builder
description: "Design and build MCP servers/connectors with host-owned auth, least-privilege tools, evaluation and provenance. Use for new integrations."
license: Apache-2.0
metadata:
  cluster: design
  depth: router
  version: "2"
---
# Capri MCP Builder
**When:** building/wiring an MCP server or connector so Capri can use a service safely and repeatedly.
**Workflow:** 1) Research API first: auth model, rate limits, pagination, error shapes, idempotency; host owns secrets, model output never authority. 2) Tool design: few composable tools, typed schemas, dry-run for writes, explicit approval for consequential/external actions. 3) Fail closed: timeouts, bounded retries, 429 = hard stop with no endpoint switching, least-privilege scopes. 4) Test in isolation with fixtures + adversarial inputs before wiring into real workflows.
**Gates/evidence:** fixture tasks pass, token cost per successful task measured, connector + skill documented with provenance/license.
**Anti-patterns:** one tool per endpoint sprawl; env-selected network backends; credentials in code/prompts; silent write retries.
**Capri:** claim before build, ledger envelope after; network off by default, explicit host opt-in; new integration needs Hamudi's explicit connection action.
**Done when:** fixture + adversarial tests pass in isolation and connector docs match real behavior.
Provenance: adapted pattern from anthropics/skills mcp-builder, Apache-2.0, https://github.com/anthropics/skills. Installed 2026-12-19, rewritten.

## Depth 2026-12-20
Failure modes: schema drift between tool description and real API; write tool without dry-run/idempotency key double-applies on retry; 429 retried via other endpoint (hard stop violated); secrets leaking into tool args/logs; pagination cursor silently truncating results.
Eval fixture: fixture MCP server with one read + one write tool -> adversarial inputs (oversized payload, missing auth, 429) all fail closed, write dry-run shows diff without applying; pass = zero silent writes + typed errors, fail = any unapproved external effect.
Stop rule: no live wiring until isolation tests pass; auth model unclear -> stop and ask Hamudi, never guess credentials flow.
DE triggers: mcp server bauen, connector anbinden, tool schnittstelle, api anbindung, werkzeug server.
