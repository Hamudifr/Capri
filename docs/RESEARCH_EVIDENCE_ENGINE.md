# Capri Research Evidence Engine v0.1

**Status:** Implemented as a standalone SQLite evidence-store primitive on the feature branch. Not yet wired into goal execution, a search provider, the Notion bridge, or report synthesis.

## Purpose

Capri already has durable task/goal orchestration, a knowledge graph with bounded untrusted retrieval, and a host-authenticated execution-evidence journal. Those components solve different problems. Research needs a distinct record of *what was read and what it supports*.

This module adds a local-first store for:

- immutable source snapshots with canonical HTTP(S) URL, retrieval time, source type, publisher/title metadata, exact captured text, and SHA-256 digest;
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

This is a storage primitive, not a complete deep-research agent. It does not yet provide source acquisition, source deduplication, independent-source clustering, contradiction detection, report rendering, cross-store migration, checkpoint scheduling, or authenticated multi-principal access. The caller must enforce principal scoping and host authorization.

Next increments should be separately tested:

1. Define a provider-neutral acquisition protocol and bounded source-fetch result contract. Keep network/browser access in injected host providers.
2. Add source identity/deduplication and explicit revision/supersession semantics without overwriting snapshots.
3. Add a claim/evidence query projection that keeps supporting and contradicting material visible together.
4. Bind the store to the existing host runtime with authenticated principal scope and a trusted resolver. Do not expose raw SQLite or store methods as model tools.
5. Add report synthesis as a projection over evidence records. Every material report claim must point to its claim ID and supporting/counter evidence.
6. Add adversarial tests for malicious source text, cross-principal access, checkpoint crash/restart, digest tampering, malformed metadata, and source revision drift.

## Verification

The feature branch includes focused unit tests for immutable snapshots, exact whitespace preservation, URL/timestamp validation, claim-history retention, supporting and contradicting evidence, exact excerpt matching, explainable source assessments, duplicate-link rejection, and idempotent checkpoints. These tests are not evidence of live acquisition, host integration, multi-principal isolation, or production readiness.
