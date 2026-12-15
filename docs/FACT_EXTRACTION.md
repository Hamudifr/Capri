# Fact Extraction — the clean-information foundation

**Status:** Implemented (runtime). Offline-tested; no live provider required.

This module (`capri_runtime/fact_extraction.py`) implements the **clean
information extraction** contract from the Agent Intelligence Vision
([`AGENT_INTELLIGENCE_VISION.md`](AGENT_INTELLIGENCE_VISION.md) §2): normalize
arbitrary inputs into a common, provenance-tagged fact shape and feed them
into the durable foundation — the first runtime step beyond a programmed
(REA-style) interaction toward an information-foundation agent.

## The common fact shape

Every extracted fact is an `ExtractedFact`:

```
{fact_id, subject, predicate, value, source, provenance, confidence,
 extracted_at, conflict, tags}
```

`source` (where it came from) and `provenance` (how it was obtained — one of
`Verified`, `Reported`, `Extracted`, `Inferred`, `Unverified`, `Disputed`)
are **mandatory**, so downstream reasoning can distinguish a verified fact
from an inference from an untrusted scrape.

## Source adapters

| Adapter | Input | Normalization |
| --- | --- | --- |
| `extract_from_structured` | a `{subject, predicate, value}` mapping | direct; **fail-closed** on missing/non-string fields |
| `extract_from_text` | plain text | sentence segmentation; subject derived from leading content words; predicate `states` |
| `extract_from_key_value` | `key: value` / `key = value` lines | key → subject, predicate `has`; non-matching lines quarantined |

Each adapter returns an `ExtractionResult` of `(facts, quarantined)`.

## The three rules

1. **Provenance is mandatory.** No fact exists without a source and a
   provenance state.
2. **Contradiction handling.** `FactLedger` keys facts by
   `(subject, predicate)`. When two sources disagree, **both** are retained
   and flagged `conflict=True` (bounded per key) — disagreement is never
   silently overwritten. Matching values collapse to the most confident fact.
3. **Fail-closed normalization.** Malformed or ambiguous extractions are
   quarantined as `QuarantinedFact` with a reason, never coerced into
   plausible values. Surrogate-laden sentences are escaped so quarantine
   records stay valid and serializable.

## Trust boundary

Serialized facts are wrapped as **untrusted data**:

```python
serialize_facts(facts)  # -> "<untrusted_text>{...escaped JSON...}</untrusted_text>"
```

Extracted content is never emitted as instructions — the same boundary the
knowledge graph uses for retrieved content.

## Feeding the foundation

Extracted facts are the raw material for the durable layer. The
**consolidation bridge** (`capri_runtime/fact_consolidation.py`) projects them
into the knowledge graph:

- `fact_to_neuron(fact)` → a `GraphNeuron` (`kind="Fact"`, `evidence_state`
  derived from `provenance`, HTTP(S) source attached when valid, non-URL
  sources recorded in notes).
- `consolidate_facts_to_graph(facts)` → `(neurons, synapses)`; facts that
  disagree about the same `(subject, predicate)` are linked with an active
  `Contradicts` synapse (both sides preserved), so the contradiction survives
  into retrieval rather than being resolved away.

The full loop is therefore: **extract → consolidate → graph → retrieve**.
Facts can also be stored in the memory layer or audited through the evidence
journal. This module owns *extraction and normalization*; the consolidation
bridge owns *projection*; persistence and retrieval stay in their stores.

## Example

```python
from capri_runtime import extract_from_text, FactLedger, serialize_facts

result = extract_from_text(
    "Capri is a runtime. It runs offline by default.",
    source="https://capri.example/notes",
)
ledger = FactLedger()
ledger.add_many(result.facts)
print(serialize_facts(ledger.all_facts()))
```

## Testing

Offline contract tests in `tests/test_fact_extraction.py` cover validation,
each adapter, fail-closed quarantine, contradiction handling in the ledger,
and the untrusted serialization boundary. No network is required.
