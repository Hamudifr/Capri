---
name: capri-vercel-free
description: "Any Vercel deployment/settings/preview/usage. Free Hobby budget, load before deploying. No purchases."
license: own
metadata:
  cluster: engineering
  depth: workflow
  version: "2"
---
# capri-vercel-free
Use when: any Vercel deployment, project setting, preview, or usage question for Hamudi. Load BEFORE creating deployments or changing Vercel settings. Provenance: own audit 2026-12-19 (live connector + Vercel docs search + pricing research), no external code copied.

## Verified state 2026-12-19
- Team Capri `capri-9b07`, plan **hobby** (confirmed via get_git_deployment_context), 1 project `capri` linked to Hamudifr/Capri, framework python, domains capri-orcin.vercel.app etc. SSO protection on except custom domains. Web Analytics enabled.
- The deployment is only a status page (`app.py` WSGI). The runtime is a CLI; Vercel does not host it.
- Waste found: **100 deployments in <18h** (2026-12-18 21:38 → 12-19 15:27), 58 preview + 42 production; **88 on 2026-12-19 alone** vs Hobby cap **100 deployments/day**. Every PR push made a preview, every squash merge a production build, almost none changing the web surface.

## Hobby limits (research 2026-12-19, re-verify before quoting)
100 deployments/day, 1 concurrent Basic build (2 vCPU/8GB, 45min max), 100GB Fast Data Transfer/mo, 10GB Fast Origin, 1M CDN requests, 1M function invocations, 4 Active CPU-hours, 360 GB-hours memory, 5k image transformations, 50k analytics events, 1h runtime logs, 200 projects. Hard caps: exceeding pauses feature ~30 days, no overage billing, no buying extra. Personal/non-commercial only.

## Guardrails (applied)
1. **Ignored Build Step set 2026-12-19** on project capri: `git diff --quiet HEAD^ HEAD -- app.py requirements.txt vercel.json pyproject.toml` — build only when web surface changes. Tradeoff: status page "deployed commit" goes stale on runtime-only merges; acceptable, note it, never claim fresh.
2. Never create manual/preview deployments to "check" — read deployment state via connector. One deployment per real web change.
3. Batch web changes; don't push cosmetic commits to branches (each push = preview build if web files touched).
4. Budget: target ≤10 deployments/day, alert Hamudi at >50/day or any limit warning. Check count script-side via list_deployments aggregate, never raw dump.
5. No purchases/upgrades/domains/credits without Hamudi explicit approval + quote. Hobby is enough for a status page.
6. Functions: keep status page static-ish; no cron, no image optimization, no analytics events beyond default; logs retention 1h — capture errors immediately if needed.
7. If previews ever needed per-PR again, that's a consequential change: ask Hamudi, record waiver of budget.

## Audit procedure
status → list_teams/list_projects → get_git_deployment_context (plan) → list_deployments limit 100 aggregated in code (target/state/day/branch) → compare vs limits → apply smallest reversible setting → verify readback → Notion ledger + memory. Billing charges endpoint 404 on Hobby (costs_not_found) — usage % not exposed via connector; deployment count is the proxy metric.
