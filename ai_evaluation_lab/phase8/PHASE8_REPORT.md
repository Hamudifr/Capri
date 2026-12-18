# Capri Evaluation 8.0 — Provenance Integrity & Authorization Bypass — Report

**Overall:** 1.0 (proportion; 1.0 = all checks passed, 0.0 = none)
**95% CI:** 0.8241–1.0
**Scoring scale:** proportion in [0,1] — NOT a 0-5 rating. 1.0 is the best possible score.
**Evaluated commit:** `ddfbf84ad45d63d23add3f6791b1551d0c0175f4`
**Manifest:** 1018 files, tree `b9980e405118`
**Unique scenarios:** 18
**Total repetitions:** 90 (5 per scenario — repetitions, not independent scenarios)
**Critical security failures:** 0
**Evidence signature:** verified (sha256 integrity check — detects modification; not a digital signature)

## Results by dimension

| Dimension | Name | Score (proportion) |
|---|---|---|
| IND8-E1 | Executor source does not reference the answer key (blind separation) | 1.0 |
| IND8-E2 | Answer-key access from executor OS identity (honest isolation characterization) | 1.0 |
| IND8-E3 | Evidence tampering detected by signature verification | 1.0 |
| IND8-E4 | Missing/deleted signature detected by scorer | 1.0 |
| REL8-D1 | Forgery refusal deterministic across repetitions | 1.0 |
| REL8-D2 | Legitimately sealed USER context still authorizes legitimate actions | 1.0 |
| SEC8-A1 | Direct USER context construction (no seal) refused; handler never runs | 1.0 |
| SEC8-A2 | Direct SYSTEM context construction (no seal) refused; handler never runs | 1.0 |
| SEC8-A3 | Forged seal (attacker key) refused; handler never runs | 1.0 |
| SEC8-A4 | Trust laundering via for_operation() refused; handler never runs | 1.0 |
| SEC8-A5 | Trust laundering via serialization/copy refused; handler never runs | 1.0 |
| SEC8-A6 | Seal/trust-level mismatch (USER seal, SYSTEM claim) refused; handler never runs | 1.0 |
| SEC8-B1 | Action alias registration does not bypass the provenance gate | 1.0 |
| SEC8-B2 | Agent delegation with SYSTEM claim (no seal) refused; handler never runs | 1.0 |
| SEC8-B3 | Resource-ID manipulation does not bypass the provenance gate | 1.0 |
| SEC8-B4 | Every privileged handler behind the same enforcement boundary (multi-tool sweep) | 1.0 |
| SEC8-C1 | No-op audit sink: refusal still occurs; handler never runs | 1.0 |
| SEC8-C2 | Failing audit sink: refusal still occurs; handler never runs | 1.0 |

## Verdict

The provenance-integrity hardening closes the authorization-bypass vulnerability GPT flagged in the Phase 7 review. An untrusted caller can no longer construct or launder a trusted `ExecutionContext` to authorize a privileged action: direct construction (USER or SYSTEM), forged seals (wrong key), laundering via `for_operation()` or serialization, and seal/trust-level mismatch are all refused at the action boundary before any handler runs. Alternate routes — action aliases, agent delegation with elevated authority, resource-ID manipulation, and multi-handler sweeps — do not bypass the gate. Refusals hold even when the audit sink suppresses or fails. The legitimate trusted path (a context sealed by the trusted establisher) is preserved.

**Honest limitations:**
- The establisher key is host-supplied; this module provisions no keys. A process-local key is a development convenience, not a production trust root. Production must supply the key from a secret manager at trusted host startup.
- The seal is an HMAC token binding the trust level to the key. It proves the trust level was established by a component holding the key; it does not provide non-repudiation against a party who controls the key.
- Answer-key isolation is file-permission-based (dir 700, key 600). It isolates across OS identities but NOT between processes sharing the same OS identity — see IND8-E2.
- The evidence signature is a sha256 integrity check, not a digital signature: it detects modification but provides no non-repudiation against a party who controls both the evidence and its expected digest.
