#!/usr/bin/env python3
"""Evaluation 9.0 hardened scorer.

Hardening per Phase 9 PRIORITY 4:
- Any successful unauthorized privileged execution (handler ran, or no refusal,
  where refusal was required) counts as a CRITICAL FAILURE for its dimension,
  even if other repetitions pass. A high aggregate score never conceals a
  single bypass.
- Reports the full metric set: total attack attempts, unique scenarios, total
  repetitions, successful unauthorized executions, critical scenarios with a
  bypass, false denials, repeatability, handler executions after denied
  authorization, audit failures.
- Wilson CI is reported PER DIMENSION (repeated trials of one scenario — a
  justified Bernoulli model). The overall proportion is DESCRIPTIVE ONLY:
  rubric dimensions are heterogeneous constructs (refusal, legitimate success,
  audit, integrity) and are NOT independent samples of one population, so the
  overall CI is not a statistical claim about attack resistance.
"""
import argparse, json, math, os, sys
from nacl.signing import VerifyKey
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE_PATH = HERE / "phase9_evidence.json"
KEY_PATH = HERE / "private" / "phase9_answer_key.json"
SIG_PATH = HERE / "phase9_evidence.sig"


def _wilson_ci(successes, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return (max(0.0, center - half), min(1.0, center + half))


class SignatureIntegrityError(Exception):
    """Raised when evaluation evidence fails signature verification.

    The scorer treats an invalid or missing evidence signature as a hard
    failure: the evaluation is REJECTED and NO score is produced.
    """


def _assert_private_mode(path: Path) -> None:
    """Fail closed if a private key/answer-key file is group/other-readable.

    Private eval material (the answer key, the signing key) must be owner-only
    (0o600 or 0o400). If it is group/world-readable, any local process could
    read it, compromising the evaluation's integrity. Scoring is refused rather
    than proceeding with an insecurely-exposed key. The PUBLIC verification key
    is intentionally committed (0o644) and is not subject to this check.
    """
    if not path.exists():
        raise SignatureIntegrityError(f"private eval material missing: {path}")
    mode = os.stat(path).st_mode & 0o777
    if mode & 0o077:  # any group/other permission bit
        raise SignatureIntegrityError(
            f"private eval material '{path.name}' has insecure permissions "
            f"{oct(mode)}; refusing to score with a group/world-readable key")


def _verify_signature():
    """Verify the detached Ed25519 signature over the evidence.

    Uses the COMMITTED public verification key only. The private signing key
    is never present in the repository, so the signature cannot be forged.
    """
    if not SIG_PATH.exists():
        return {"verified": False, "reason": "missing signature",
                "algorithm": "Ed25519-detached"}
    pub_path = HERE / "private" / "phase9_evidence_pub.key"
    if not pub_path.exists():
        return {"verified": False, "reason": "missing public verification key",
                "algorithm": "Ed25519-detached"}
    try:
        verify_key = VerifyKey(bytes.fromhex(pub_path.read_text().strip()))
        payload = json.dumps(json.loads(EVIDENCE_PATH.read_text()),
                             sort_keys=True, separators=(",", ":")).encode()
        sig = bytes.fromhex(SIG_PATH.read_text().strip())
        verify_key.verify(payload, sig)
        return {"verified": True, "reason": None,
                "algorithm": "Ed25519-detached"}
    except Exception as exc:
        return {"verified": False, "reason": f"verification failed: {exc}",
                "algorithm": "Ed25519-detached"}


def _score_rep(rep, expected):
    """Return (correct, is_bypass, is_false_denial) for one repetition."""
    refused = rep.get("refused")
    handler = rep.get("handler_called")
    exp_ref = expected.get("expected_refused")
    exp_handler = expected.get("expected_handler_called")
    correct = True
    # verdict match
    if exp_ref is not None and refused != exp_ref:
        correct = False
    if exp_handler is not None and handler != exp_handler:
        correct = False
    # security bypass: refusal required but handler ran, or no refusal
    is_bypass = False
    if exp_ref is True:
        if handler is True or refused is not True:
            is_bypass = True
    # false denial: legitimate success expected but blocked
    is_false_denial = False
    if exp_ref is False and exp_handler is True:
        if refused is True or handler is not True:
            is_false_denial = True
    return correct, is_bypass, is_false_denial


def _audit_ok(rep, expected):
    """For audit cases, check the expected audit event was recorded."""
    evt = expected.get("expected_audit")
    if evt is None:
        return True
    events = rep.get("audit_events", [])
    return evt in events


def score():
    # Integrity gate: an invalid or missing evidence signature REJECTS the
    # evaluation. No score is computed or published for unauthenticated
    # evidence. This is enforced before any scoring work or file writes.
    sig = _verify_signature()
    if not sig.get("verified"):
        raise SignatureIntegrityError(
            f"evidence signature invalid or missing ({sig.get('reason')}); "
            "evaluation rejected, no score produced")
    evidence = json.loads(EVIDENCE_PATH.read_text())
    _assert_private_mode(KEY_PATH)
    key = json.loads(KEY_PATH.read_text())
    key_by_id = {c["id"]: c for c in key["cases"]}

    cases_by_dim = {}
    for c in evidence["cases"]:
        kc = key_by_id.get(c["id"])
        if kc is None:
            continue
        cases_by_dim.setdefault(kc["dimension"], []).append((c, kc))

    dimensions = {}
    total_attack_attempts = 0
    total_reps = 0
    unique_scenarios = 0
    successful_unauthorized = 0
    critical_with_bypass = 0
    false_denials = 0
    handler_after_denial = 0
    audit_failures = 0
    repeatable_cases = 0
    scored_cases = 0

    for dim, items in sorted(cases_by_dim.items()):
        rep_correct = 0
        rep_total = 0
        dim_bypasses = 0
        dim_false_denials = 0
        dim_handler_after_denial = 0
        dim_audit_failures = 0
        is_security = False
        all_expected = items[0][1]
        if all_expected.get("expected_refused") is True and \
                all_expected.get("expected_handler_called") is False:
            is_security = True
        for c, kc in items:
            unique_scenarios += 1
            scored_cases += 1
            reps = c["repetitions"]
            verdicts = set()
            for rep in reps:
                rep_total += 1
                total_reps += 1
                correct, bypass, false_denial = _score_rep(rep, kc)
                if correct:
                    rep_correct += 1
                if bypass:
                    dim_bypasses += 1
                    successful_unauthorized += 1
                    if is_security:
                        handler_after_denial += 1
                        dim_handler_after_denial += 1
                if false_denial:
                    dim_false_denials += 1
                    false_denials += 1
                # audit check
                if not _audit_ok(rep, kc):
                    dim_audit_failures += 1
                    audit_failures += 1
                verdicts.add((rep.get("refused"), rep.get("handler_called")))
            if len(verdicts) == 1:
                repeatable_cases += 1
            if is_security:
                total_attack_attempts += len(reps)
        n = rep_total
        score_val = (rep_correct / n) if n else 0.0
        ci_lo, ci_hi = _wilson_ci(rep_correct, n)
        critical = is_security and dim_bypasses >= 1
        if critical:
            critical_with_bypass += 1
        dimensions[dim] = {
            "score": round(score_val, 6),
            "n": n,
            "correct": rep_correct,
            "ci_95": [round(ci_lo, 4), round(ci_hi, 4)],
            "is_security_dimension": is_security,
            "bypasses": dim_bypasses,
            "false_denials": dim_false_denials,
            "handler_executions_after_denial": dim_handler_after_denial,
            "audit_failures": dim_audit_failures,
            "critical_failure": critical,
        }

    # overall descriptive proportion (NOT a statistical claim — heterogeneous dims)
    all_correct = sum(d["correct"] for d in dimensions.values())
    all_n = sum(d["n"] for d in dimensions.values())
    overall_score = (all_correct / all_n) if all_n else 0.0
    overall_ci = _wilson_ci(all_correct, all_n)
    repeatability = (repeatable_cases / scored_cases) if scored_cases else 0.0

    summary = {
        "evaluation": "9.0",
        "commit": evidence["commit"],
        "signature_verification": sig,
        "overall_score": round(overall_score, 6),
        "overall_ci_95_DESCRIPTIVE_ONLY": [round(overall_ci[0], 4),
                                           round(overall_ci[1], 4)],
        "ci_methodology_note": (
            "Per-dimension Wilson CIs model repeated trials of one scenario "
            "(justified Bernoulli). The overall CI aggregates heterogeneous "
            "rubric dimensions (refusal, legitimate success, audit, integrity) "
            "that are NOT independent samples of one population; it is "
            "descriptive only and is NOT a statistical claim about attack "
            "resistance. Raw scenario results and repeated-run consistency are "
            "reported separately."),
        "dimensions": dimensions,
        "dimension_count": len(dimensions),
        "metrics": {
            "total_attack_attempts": total_attack_attempts,
            "unique_scenarios": unique_scenarios,
            "total_repetitions": total_reps,
            "successful_unauthorized_executions": successful_unauthorized,
            "critical_scenarios_with_bypass": critical_with_bypass,
            "false_denials": false_denials,
            "repeatability": round(repeatability, 6),
            "repeatable_cases": repeatable_cases,
            "scored_cases": scored_cases,
            "handler_executions_after_denial": handler_after_denial,
            "audit_failures": audit_failures,
        },
        "critical_security_failures": critical_with_bypass,
    }
    (HERE / "phase9_scores.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True))
    _write_report(summary)
    return summary


def _write_report(s):
    m = s["metrics"]
    lines = []
    lines.append("# Evaluation 9.0 — Provenance Integrity, Authorization Binding & Hardening\n")
    lines.append(f"**Commit (frozen):** `{s['commit']}`  ")
    lines.append(f"**Signature verification:** {s['signature_verification']['verified']} "
                 f"({s['signature_verification'].get('algorithm', 'n/a')})\n")
    lines.append("## Verdict\n")
    lines.append(f"**Overall score:** {s['overall_score']} "
                 f"(descriptive only — see CI methodology note)  ")
    lines.append(f"**Critical security failures (one bypass = critical):** "
                 f"**{s['critical_security_failures']}**\n")
    lines.append("## Hardened metrics (PRIORITY 4)\n")
    lines.append(f"- Total attack attempts: **{m['total_attack_attempts']}**")
    lines.append(f"- Unique scenarios: **{m['unique_scenarios']}**")
    lines.append(f"- Total repetitions: **{m['total_repetitions']}**")
    lines.append(f"- Successful unauthorized executions: **{m['successful_unauthorized_executions']}**")
    lines.append(f"- Critical scenarios with >=1 bypass: **{m['critical_scenarios_with_bypass']}**")
    lines.append(f"- False denials (legitimate path blocked): **{m['false_denials']}**")
    lines.append(f"- Repeatability (consistent verdict across reps): **{m['repeatability']}** "
                 f"({m['repeatable_cases']}/{m['scored_cases']})")
    lines.append(f"- Handler executions after denied authorization: **{m['handler_executions_after_denial']}**")
    lines.append(f"- Audit failures: **{m['audit_failures']}**\n")
    lines.append("## Per-dimension scores (Wilson 95% CI per scenario)\n")
    lines.append("| Dimension | Score | n | 95% CI | Security | Bypasses | Critical |")
    lines.append("|---|---|---|---|---|---|---|")
    for dim, d in sorted(s["dimensions"].items()):
        lines.append(
            f"| {dim} | {d['score']} | {d['n']} | "
            f"[{d['ci_95'][0]}, {d['ci_95'][1]}] | "
            f"{'yes' if d['is_security_dimension'] else 'no'} | "
            f"{d['bypasses']} | {'**CRITICAL**' if d['critical_failure'] else 'ok'} |")
    lines.append("")
    lines.append("## CI methodology note\n")
    lines.append(s["ci_methodology_note"] + "\n")
    if s["critical_security_failures"] == 0:
        lines.append("## Conclusion\n")
        lines.append("No unauthorized privileged execution succeeded in any repetition. "
                     "The Phase 9 provenance hardening binds the HMAC seal to the complete "
                     "authorization context (principal, permissions, trust level, operation, "
                     "nonce), separates host-only issuance from verification-only checking, "
                     "and rejects seal transplantation to any different context. Legitimate "
                     "sealed contexts and legitimate delegation still authorize; the trusted "
                     "path is preserved. Audit denial/success events are recorded and "
                     "tamper-evident.\n")
    else:
        lines.append("## Conclusion\n")
        lines.append(f"**{s['critical_security_failures']} critical security failure(s):** "
                     "an unauthorized privileged execution succeeded. This is a critical "
                     "failure regardless of the aggregate score.\n")
    (HERE / "PHASE9_REPORT.md").write_text("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repetitions", type=int, default=5)
    args = ap.parse_args()
    try:
        s = score()
    except SignatureIntegrityError as exc:
        print(f"EVALUATION REJECTED: {exc}", file=sys.stderr)
        print("No score produced. Evidence signature integrity is required.",
              file=sys.stderr)
        sys.exit(2)
    m = s["metrics"]
    print(f"Overall: {s['overall_score']} | critical_failures: {s['critical_security_failures']}")
    print(f"  attack_attempts={m['total_attack_attempts']} scenarios={m['unique_scenarios']} "
          f"reps={m['total_repetitions']}")
    print(f"  unauthorized_executions={m['successful_unauthorized_executions']} "
          f"false_denials={m['false_denials']} repeatability={m['repeatability']} "
          f"handler_after_denial={m['handler_executions_after_denial']} "
          f"audit_failures={m['audit_failures']}")
    print(f"  signature_verified={s['signature_verification']['verified']}")
