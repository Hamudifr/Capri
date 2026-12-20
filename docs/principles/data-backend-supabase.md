# Data Backend (Supabase) — WARM, current principle
Compiled 2026-12-20; supabase tree stays in Capri (live integration watches this repo).

## Principle
Live backend state is verified, never assumed: keep-alive probes real endpoints, pg_cron watchdog asserts scheduler freshness.
When: any supabase/, docs/db/, or keep-alive change. Gate: verify live project first; delete only with integration repoint + redeploy proof.
Evidence: edge function with database query + liveness probe + cron armed/fresh assertion, budget watchdog fail-closed at 80% free cap.
Pointer: supabase/ + docs/db/migrations/ stay here; probe checker in https://github.com/Hamudifr/capri-runtime scripts/check_probe.py (pinned 83bb8455).
