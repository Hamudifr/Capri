# Proof-Carrying Verification

**Status:** Implemented (runtime). Offline and deterministic; no network or
arbitrary execution.

This module (`capri_runtime/proof.py`) implements the **proof optimization**
philosophy from the Agent Intelligence Vision
([`AGENT_INTELLIGENCE_VISION.md`](AGENT_INTELLIGENCE_VISION.md) §3): a claim
that matters should carry the *evidence* that it is right, not just the claim.
The repo already ships the mechanism (goals carry acceptance criteria and
evidence; the test suite is the quality gate); this adds the **domain
verifiers** that were designed but not yet built.

## The rule: verification constrains, never inflates

A `ProofReport`'s `suggested_confidence` is **at most** the claim's own
confidence. Verification only pulls a claim back toward what its evidence
actually supports — it never raises confidence.

## ProofClaim

A claim that carries its evidence handles:

```
{claim_id, statement, claim_type, confidence, source, evidence, tags,
 subject, predicate, value}
```

`claim_type` selects the verifier: `numeric`, `code`, or `logical`. The
`subject`/`predicate`/`value` handles let the logical and numeric verifiers
check the claim against structured evidence.

## ProofReport

```
{claim_id, statement, status, score, suggested_confidence, verifier_name,
 evidence_used, problems}
```

`status` is one of `verified`, `partial`, `refuted`, `unverifiable`.
`evidence_used` names the facts/artifacts the verdict rests on; `problems`
explains every non-verified outcome.

## Domain verifiers

| Verifier | Checks | Context keys |
| --- | --- | --- |
| `NumericProofVerifier` | A numeric claim against an independent recomputation, within tolerance (math / data-science proof). | `expected`, `independent`, `tolerance` |
| `CodeInvariantVerifier` | Structural code claims — a function exists, an import is present, no forbidden marker (coding proof; the test suite remains the ultimate gate). | `source`, `functions`, `imports`, `forbidden` |
| `FactConsistencyVerifier` | A logical claim against the durable fact foundation (`FactLedger`) — a contradicting known fact refutes the claim (logical / consistency proof). | `ledger` |

## How it connects to the foundation

`FactConsistencyVerifier` consumes the **fact-extraction foundation**
(`capri_runtime/fact_extraction.py`): extracted, provenance-tagged facts become
the evidence base that logical claims are checked against. The full stack is
therefore:

```
extract → consolidate → graph → retrieve  →  claim → verify (proof)
```

## Example

```python
from capri_runtime import FactLedger, extract_from_structured, ProofClaim, verify_claim

ledger = FactLedger()
ledger.add(extract_from_structured(
    {"subject": "Capri", "predicate": "is", "value": "a runtime"},
    source="https://capri.example", confidence=0.9,
))

report = verify_claim(
    ProofClaim(statement="Capri is a runtime", claim_type="logical",
               confidence=0.95, subject="Capri", predicate="is", value="a runtime"),
    {"ledger": ledger},
)
print(report.status, report.suggested_confidence)  # verified 0.9
```

## Testing

Offline contract tests in `tests/test_proof.py` cover claim/report validation,
the never-inflate rule, and every domain verifier (agreement, disagreement,
partial, refuted, unverifiable paths). No network is required.
