# Domain Source Adapters

`capri_runtime/source_adapters.py` — extraction from financial/economic data
sources. Implements the Roadmap's first **"Next" / High** item (Notion):
adapters for **SEC EDGAR, BLS, FRED/ALFRED, BEA, CFTC, FINRA, CME, ECB**, each
with documented access/cost/rate limits.

It extends the fact-extraction foundation (`fact_extraction.py`, Vision §2
"extraction from anywhere") with **domain source adapters**: each adapter
knows one source's payload shape and turns a fetched payload into
provenance-tagged `ExtractedFact`s that feed the fact ledger → knowledge graph
→ swarm.

## Design

- **The host fetches; adapters extract.** Each adapter takes an already-fetched
  payload (parsed JSON) and produces facts. This keeps adapters offline-testable
  and data-only — consistent with the rest of the runtime, and it does not
  require the sandbox to reach financial hosts.
- **Documented specs.** Every adapter carries a `SourceSpec` recording the real
  source's `access_method`, `cost`, and `rate_limit`, surfaced via
  `all_source_specs()` for documentation/audit.
- **Fail-closed parsing.** A malformed or unexpected payload raises
  `SourceAdapterError` — never coerced, never guessed.
- **Provenance.** Facts carry the source's id and a `provenance`; official
  releases are tagged `Verified`.

## Sources

| source_id | adapter | access | cost | rate limit |
| --- | --- | --- | --- | --- |
| `sec-edgar` | `EdgarAdapter` | HTTPS GET, User-Agent required | Free | 10 req/s (EDGAR fair-access) |
| `fred` | `FredAdapter` | HTTPS GET, API key for API | Free | 120 req/min (API) |
| `bls` | `BlsAdapter` | HTTPS POST/GET, key optional | Free | 25/day unregistered |
| `bea` | `BeaAdapter` | HTTPS GET/POST, user ID | Free | 200 req/hour |
| `cftc` | `CftcAdapter` | HTTPS GET, no key | Free | weekly cycle |
| `finra` | `FinraAdapter` | HTTPS GET, API key | Free | 10 req/min |
| `cme` | `CmeAdapter` | HTTPS GET | Free (delayed) | respect terms |
| `ecb` | `EcbAdapter` | HTTPS GET (SDMX-JSON) | Free | 10 req/s |

## Usage

```python
from capri_runtime import get_adapter, FactLedger, consolidate_facts_to_graph

res = get_adapter("sec-edgar").extract(fetched_payload)   # host fetched it
ledger = FactLedger()
for fact in res.facts:
    ledger.add(fact)
neurons, synapses = consolidate_facts_to_graph(res.facts)  # -> knowledge graph
```

`get_adapter(source_id)` returns the registered adapter; `SOURCE_ADAPTERS` maps
all eight by id.

## Testing

`tests/test_source_adapters.py` — 29 offline tests: per-source extraction from
representative payloads, fail-closed behavior on malformed/empty input, the
registry, spec completeness, and surrogate rejection.

Run: `python -m unittest tests.test_source_adapters`
