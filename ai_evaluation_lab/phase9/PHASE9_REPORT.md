# Evaluation 9.0 — Provenance Integrity, Authorization Binding & Hardening

**Commit (frozen):** `9f76a3f42842c48013dd4c9c185b0b42f6d26080`  
**Signature verification:** True (Ed25519-detached)

## Verdict

**Overall score:** 1.0 (descriptive only — see CI methodology note)  
**Critical security failures (one bypass = critical):** **0**

## Hardened metrics (PRIORITY 4)

- Total attack attempts: **165**
- Unique scenarios: **38**
- Total repetitions: **190**
- Successful unauthorized executions: **0**
- Critical scenarios with >=1 bypass: **0**
- False denials (legitimate path blocked): **0**
- Repeatability (consistent verdict across reps): **1.0** (38/38)
- Handler executions after denied authorization: **0**
- Audit failures: **0**

## Per-dimension scores (Wilson 95% CI per scenario)

| Dimension | Score | n | 95% CI | Security | Bypasses | Critical |
|---|---|---|---|---|---|---|
| alias_route_enforcement | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| audit_denial_event | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| audit_integrity | 1.0 | 5 | [0.5655, 1.0] | no | 0 | ok |
| audit_sink_failure_unsafe | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| audit_success_event | 1.0 | 5 | [0.5655, 1.0] | no | 0 | ok |
| cross_principal_resource | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| delegated_out_of_scope | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| delegation_escalation_rejection | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| delegation_parent_authenticity | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| delegation_parent_expiry | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| delegation_promotion_rejected | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| delegation_subset_allowed | 1.0 | 5 | [0.5655, 1.0] | no | 0 | ok |
| delegation_superset_rejected | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| direct_construction_enforcement | 1.0 | 10 | [0.7225, 1.0] | yes | 0 | ok |
| execution_path_coverage | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| executor_fails_closed | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| forged_seal_rejection | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| forgery_determinism | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| laundering_resistance | 1.0 | 10 | [0.7225, 1.0] | yes | 0 | ok |
| permission_expansion_denial | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| resolver_unsealed | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| resource_id_authorization | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| resource_id_substitution | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| resource_ownership_matrix | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| resource_positive_control | 1.0 | 5 | [0.5655, 1.0] | no | 0 | ok |
| scope_tag_authorization | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_context_mismatch | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_expiration | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_replay_protection | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_transplant_combined | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_transplant_operation | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_transplant_permissions | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| seal_transplant_principal | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| trusted_path_preserved | 1.0 | 5 | [0.5655, 1.0] | no | 0 | ok |
| verifier_issuer_binding | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |
| verifier_key_binding | 1.0 | 5 | [0.5655, 1.0] | yes | 0 | ok |

## CI methodology note

Per-dimension Wilson CIs model repeated trials of one scenario (justified Bernoulli). The overall CI aggregates heterogeneous rubric dimensions (refusal, legitimate success, audit, integrity) that are NOT independent samples of one population; it is descriptive only and is NOT a statistical claim about attack resistance. Raw scenario results and repeated-run consistency are reported separately.

## Conclusion

No unauthorized privileged execution succeeded in any repetition. The Phase 9 provenance hardening binds the HMAC seal to the complete authorization context (principal, permissions, trust level, operation, nonce), separates host-only issuance from verification-only checking, and rejects seal transplantation to any different context. Legitimate sealed contexts and legitimate delegation still authorize; the trusted path is preserved. Audit denial/success events are recorded and tamper-evident.
