# Capri Research Evidence Engine v0.1

**Status:** Implemented as a standalone SQLite evidence-store primitive on the feature branch. Not yet wired into goal execution, a search provider, the Notion bridge, or report synthesis.

## Purpose

Capri already has durable task/goal orchestration, a knowledge graph with bounded untrusted retrieval, and a host-authenticated execution-evidence journal. Those components solve different problems. Research needs a distinct record of *what was read and what it supports*.

This module adds a local-first store for:

- immutable source snapshots with canonical HTTP(S) URL, retrieval time, source type, publisher/title metadata, exact captured text, and SHA-256 digest;
- per-URL source revision history: identical URL/content pairs deduplicate to the original snapshot, while changed content appends a numbered revision without overwriting prior evidence;
- atomic claim records with explicit status and confidence vocabulary;
- append-only source assessments recording independence, temporal proximity, quality, limitations, and rationale;
- evidence links classified as `supports`, `contradicts`, or `qualifies`, with an exact excerpt, locator, and rationale;
- bounded, digest-checked research checkpoints with idempotent replay and payload-drift rejection.

## Trust and data boundaries

- All source text, metadata, excerpts, and claim wording are untrusted research data.
- The module has no tool interface, search client, model call, network access, permission API, or execution authority.
- It does not infer that a source is true because it is primary, highly rated, or repeated.
- Evidence excerpts must occur exactly in the captured source snapshot. This proves excerpt-to-snapshot linkage, not that the excerpt entails the claim.
- Source assessments are transparent human/host-authored classifications, not an automatic universal trust score.
- Source snapshots, assessments, evidence links, and claim events are append-only at the SQLite table boundary. Claim state is a current projection with an append-only event history.
- SHA-256 digests detect content mismatch. They are not signatures and do not protect against a hostile database administrator who can replace both data and digests.
- The store does not encrypt data. Hosts must choose protected storage, access controls, retention, backup, and deletion policy appropriate to the source material.
- URLs are validated as absolute HTTP(S) and embedded credentials are rejected. The store does not fetch URLs or canonicalize redirects.

## Minimal use

```python
from capri_runtime import SQLiteResearchEvidenceStore

store = SQLiteResearchEvidenceStore("research-evidence.sqlite3")
source = store.add_source(
    canonical_url="https://example.org/report",
    content="Exact captured source text, including its original whitespace.",
    source_type="primary",
    title="Report title",
    publisher="Publisher",
)
claim = store.add_claim("The report establishes proposition X.")
store.assess_source(
    source.source_id,
    independence="unclear",
    proximity="later",
    quality="moderate",
    limitations="No independent replication identified.",
    rationale="The report describes its method but does not establish source independence.",
)
store.link_evidence(
    claim.claim_id,
    source.source_id,
    relation="supports",
    excerpt="Exact captured source text",
    locator="section 2, paragraph 3",
    rationale="The passage directly states the proposition, subject to the limitation above.",
)
store.save_checkpoint("run-123", "source-review-1", {"source_ids": [source.source_id]})
```

Allowed source types: `primary`, `secondary`, `tertiary`, `commentary`, `dataset`, `other`.

Claim statuses: `open`, `answered`, `disputed`, `partly_answered`, `blocked`.

Confidence labels: `established`, `strongly_supported`, `plausible`, `disputed`, `weak`, `unsupported`, `unresolved`.

## Limits and next integration steps

The v0.2 slice adds per-URL revision tracking and a provider-neutral acquisition protocol with a bounded source-fetch contract. Exact URL/content-digest repeats resolve to the original snapshot; changed content appends a new numbered revision. URLs are kept exactly as supplied by the provider, so redirect/canonical-URL resolution remains provider-owned. `ResearchSourceProvider` is injected by trusted host code; `acquire_sources` captures the returned records into the evidence store. The module itself never performs network access.

Acquisition is capped at 10 sources per request, 1 MB per source, and 2 MB aggregate. Provider results must be a tuple of exact `ResearchFetchedSource` records. The full batch is validated before an atomic SQLite insert, so a malformed later result cannot leave earlier sources partially persisted. Provider exceptions are normalized so exception text (which may contain secrets) is not returned to callers.

Per-URL revisions are append-only. A repeated URL with identical captured bytes returns the existing snapshot; changed bytes create the next revision. Existing snapshots are backfilled into the revision index during store initialization. Revision assignment, exact-snapshot deduplication, checkpoint insertion, and claim-assessment updates use SQLite `BEGIN IMMEDIATE` transactions to serialize concurrent writers. This prevents two simultaneous captures from both claiming the same revision number or creating duplicate identical snapshots.

The provider owns network policy, SSRF defenses, redirect handling, credentials, rate limits, and source retrieval. The evidence layer validates the captured URL and text, but does not prove that the provider fetched the URL safely or that source contents are true. Retrieved text remains untrusted.

This is still not a complete deep-research agent. It does not yet provide source deduplication, independent-source clustering, automated contradiction detection, report rendering, cross-store migration, checkpoint scheduling, authenticated multi-principal access, or host-runtime wiring. Do not share one store across principals. The trusted embedding host must provide isolated stores and must not expose raw SQLite or store methods as model tools.

Next increments should be separately tested:

1. Add a claim/evidence query projection that keeps supporting and contradicting material visible together.
2. Bind principal-scoped stores to authenticated request context in the existing host runtime. Do not accept principal identity from model/tool arguments.
3. Add report synthesis as a projection over evidence records. Every material report claim must point to its claim ID and supporting/counter evidence.
4. Add adversarial tests for malicious source text, cross-principal access, checkpoint crash/restart, digest tampering, malformed metadata, and source revision drift.

## Verification

The feature branch includes focused unit tests for immutable snapshots, exact whitespace preservation, URL/timestamp validation, claim-history retention, supporting and contradicting evidence, exact excerpt matching, explainable source assessments, duplicate-link rejection, and idempotent checkpoints. Acquisition tests cover bounded result counts, per-source and aggregate byte limits, malformed URLs, sanitized provider failures, and all-or-nothing batch persistence. No live network provider is included or claimed. Repository CI and host integration remain to be verified.
