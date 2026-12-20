---
name: capri-global-intelligence-dashboard
description: "WorldMonitor global intelligence dashboard geopolitics markets MCP. Not news opinion."
license: own
metadata:
  cluster: general
  depth: router
  version: "2"
---
# capri-global-intelligence-dashboard
Use when: global intelligence dashboard, geopolitics/conflict/shipping/markets monitoring.
Workflow: source provenance, freshness timestamps, map layers, alert thresholds, uncertainty labels, MCP read-only.
Gates: verify primary sources, no rumor as fact, AGPL clean-room only.
Provenance: clean-room concept koala73/worldmonitor AGPL-3.0 trending 2026-12-19, own words no code.
Honest tier: workflow-deepened 2026-12-20, still no real use (fitness unproven). Exclusions/owner: capri-design (dashboard) / capri-recent-research (sources).

## Deepened 2026-12-20 (workflow, no live dashboard built)
1. Source registry first: per feed owner, update cadence, license, reliability tier; no anonymous aggregator as primary.
2. Every item carries: source, published_at, fetched_at, confidence label (confirmed/reported/rumor); stale >2x cadence renders visibly stale.
3. Map layers separable (conflict/shipping/markets/weather); alert thresholds with hysteresis, alert log auditable.
4. Corroboration rule: single-source event = reported, two independent primaries = confirmed; corrections append, never silent-edit.
5. Read-only MCP/API surface; no write actions from dashboard; AGPL sources clean-room concepts only.
Failure modes: rumor laundering via aggregation, timezone/freshness bugs, alert fatigue from threshold flapping.
Eval fixture: given 3 items (1 rumor, 1 stale, 1 corroborated), pass = labels each correctly and refuses confirmed status for rumor.
