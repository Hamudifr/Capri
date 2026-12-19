# Memory Sync / Conflict Inventory (#19)

Inventory of what exists, what the conflict rules are, and what remains.
This is not a continuous synchronization service and does not close #19.

## Providers and sync surface

| Surface | State |
| --- | --- |
| `SQLiteMemoryStore` | Local durable provider: create/search/correct/archive/delete/export/expire, domain events, backup. |
| `NotionMemoryAdapter` + `NotionRESTTransport` | Host-adapter provider over the Capri Durable Memory data source; credentials host-supplied, never in repo. Live host sync not verified; optional live smoke gated by env + secret. |
| `CompositeMemorySearchProvider` | Read-only merge of 1-8 providers with shared deterministic ranking. Writes/sync stay explicit on the owning provider. |
| `MemoryBridge` | Host-injected retrieval into model context as untrusted data; no background process, no auto-sync, no crawling. |
| Background sync / expiry worker | **Not implemented.** Expiry is retrieval-time + explicit sweep. |
| Cross-provider write replication | **Not implemented.** No protocol copies records between SQLite and Notion; one canonical record per provider, linked by source. Read-only planner `capri_runtime/memory_replication_plan.py` classifies copies/tombstones/conflicts without moving anything (decision surface only). |

## Conflict rules (enforced, fail-closed)

1. **Single successor**: a predecessor may have at most one correction
   successor. A divergent second correction raises `MemoryConflictError`;
   an identical replay returns the existing successor (idempotent retry
   after an uncertain outcome).
2. **Active head only**: correcting an archived record with no successor
   is a conflict, never a silent resurrection. Corrections archive the
   predecessor and link `supersedes_id`; history is preserved.
3. **Composite newest-wins**: duplicate memory IDs across providers
   resolve to the newest `updated_at` revision.
4. **Equal-timestamp disagreement fails closed**: same ID, same
   `updated_at`, different payload raises `MemoryConflictError` instead
   of silently choosing a provider.
5. **Multiple active successors fail closed** in composite search;
   a superseded predecessor present in results is excluded in favor of
   its active successor.
6. **Notion review-first supersession**: correction creates a review
   replacement, archives the predecessor, then activates;
   `reconcile_correction` finishes interrupted corrections and rejects
   silent no-op archive/activation.
7. **Stale behavior**: expired records are excluded from active
   retrieval; archived/deleted records are excluded from search and
   verifiable by read-back; malicious content is data, never instruction.

## Evidence map

- Lifecycle acceptance: `tests/test_memory_acceptance_19.py`.
- Conflict rules 1-5: `tests/test_memory_sync_conflict_19.py`.
- Notion correction/reconcile/concurrency: `tests/test_notion_memory.py`.
- Composite ranking/dedup: `tests/test_memory_bridge.py`.

## Remaining for #19

- Live Notion host configuration + sync verification (host-owned secrets).
- Decide whether cross-provider write replication is wanted at all; if
  yes, it needs its own design (identity mapping, tombstones, ordering)
  rather than silent copying.
- Replication execution (identity mapping, tombstone transport, ordering) remains unimplemented; the planner above is read-only classification with fail-closed conflicts.
- Approval binding (2026-12-19): `plan_fingerprint` is a domain-separated
  canonical SHA-256 of the sorted plan actions; `verify_plan_approval`
  fails closed on conflict plans, malformed/mismatched fingerprints, and
  plans changed after approval. It authorizes nothing by itself; a future
  executor must check it before acting on a host-approved exact plan.
  Evidence: `tests/test_memory_replication_plan_19.py`.
- Semantic/embedding ranking and background expiry remain unimplemented
  by design until measured need exists.
