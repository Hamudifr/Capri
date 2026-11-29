# Hash-Chained Provenance Ledger

`capri_runtime/provenance.py` — implements **Notion skill S18** ("Build
provenance and artifact trust boundaries", Delivery, source-backed).

S18 prescribes modelling an artifact's provenance — subject, builder, build
definition, external parameters, resolved dependencies — and defining a
consumer verification policy for artifact digest, trusted builder and expected
source/build parameters, testing mismatches before accepting.

This module turns that into a **tamper-evident hash chain**. A
`ProvenanceChain` is an ordered sequence of `ProvenanceStep` nodes where each
step's digest is computed over its payload **and the previous step's digest**.
Changing, reordering, inserting or dropping any step breaks the chain, so a
consumer can verify the entire trace of a claim — from source adapter through
extraction, consolidation, verification and dispatch — with a single
recomputation.

## Why a hash chain

Each step's digest = `sha256(prev_digest + step_payload)`. The first step
links to an empty genesis digest. This means:

- **Integrity** — any mutation of a payload invalidates every subsequent
  digest and the anchor.
- **Order** — reordering steps breaks the linkage.
- **Completeness** — dropping a step breaks the chain.
- **No trust in storage** — verification recomputes from the steps alone; the
  stored anchor is checked, not trusted.

## The trust boundary

The chain makes the whole Agent Intelligence stack auditable end-to-end: a
swarm result or proof claim can carry its `ProvenanceChain`, and
`verify_chain()` confirms the trace is intact. It **verifies** provenance; it
does not grant trust — authority stays with the host, consistent with the rest
of the runtime.

## Usage

```python
from capri_runtime import build_chain, verify_chain

chain = build_chain([
    {"step_type": "source",    "actor": "edgar-adapter",   "payload": {"entity": "Apple"}},
    {"step_type": "extract",   "actor": "fact-extraction", "payload": {"facts": 2}},
    {"step_type": "consolidate","actor": "consolidation",  "payload": {"neurons": 2}},
    {"step_type": "verify",    "actor": "proof",           "payload": {"status": "verified"}},
    {"step_type": "dispatch",  "actor": "swarm",           "payload": {"outcome": "verified"}},
])
assert verify_chain(chain)          # True — trace intact
# A tampered payload mid-chain makes verify_chain return False.
```

`tamper_check(chain, index=, payload=)` answers whether a step would still
verify if its payload were replaced — used to test mismatch rejection.

## Testing

`tests/test_provenance.py` — 26 offline tests: digest linkage, chain assembly,
genesis, verification, and tamper detection (changed payload, reordered step,
dropped step, wrong anchor, wrong genesis flag), plus bounds and surrogate
rejection.

Run: `python -m unittest tests.test_provenance`
