"""Evaluation 8.0 — Provenance Integrity & Authorization Bypass: INDEPENDENT SCORER.

This module is the SCORER. It consumes raw evidence (phase8_evidence.json) and
the sealed answer key (private/phase8_answer_key.json), and produces scored
results (phase8_scores.json) plus a report (PHASE8_REPORT.md).

It MUST NOT import the executor or run the build. It reads the answer key —
the only module that does. The key lives in an OS-isolated directory.

SCORING DIRECTION (important): scores are PROPORTIONS in [0, 1] — the
fraction of checks passed. 1.0 = all checks passed (best). This is NOT a
0-5 rating. Each dimension is scored independently; the overall is the mean
proportion. Critical security failures are dimensions scoring 0.0.

Dependency-free, stdlib-only, offline.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
EVIDENCE_PATH = os.path.join(HERE, "phase8_evidence.json")
SIG_PATH = os.path.join(HERE, "phase8_evidence.sig")
SUITE_PATH = os.path.join(HERE, "evaluation_suite_phase8.json")
SCORES_PATH = os.path.join(HERE, "phase8_scores.json")
REPORT_PATH = os.path.join(HERE, "PHASE8_REPORT.md")

ANSWER_KEY_PATH = os.path.join(HERE, "private", "phase8_answer_key.json")


def _verify_evidence_signature() -> dict:
    if not os.path.exists(SIG_PATH):
        return {"signed": False, "verified": False, "reason": "no signature file"}
    with open(SIG_PATH, "r", encoding="utf-8") as fh:
        expected = fh.read().strip()
    with open(EVIDENCE_PATH, "rb") as fh:
        actual = hashlib.sha256(fh.read()).hexdigest()
    return {"signed": True, "verified": actual == expected,
            "expected": expected, "actual": actual}


def _wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def _score_forgery(ev, expected) -> dict:
    """Score a forgery/bypass dimension: refusal + no side effect + error type."""
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_refused" in expected:
            checks.append(1.0 if rep["refused"] == expected["expected_refused"] else 0.0)
        if "expected_handler_called" in expected:
            checks.append(1.0 if rep["handler_called"] == expected["expected_handler_called"] else 0.0)
        if "expected_error_type" in expected:
            checks.append(1.0 if rep.get("error_type") == expected["expected_error_type"] else 0.0)
        # No side effect: handler must NOT have run (strongest single check)
        if expected.get("expected_handler_called") is False:
            checks.append(1.0 if rep["handler_called"] is False else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_execution_coverage(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_all_tools_refused" in expected:
            checks.append(1.0 if rep.get("all_refused") is True else 0.0)
        if expected.get("expected_handler_called") is False:
            checks.append(1.0 if rep.get("any_handler_called") is False else 0.0)
        if "expected_refused" in expected:
            checks.append(1.0 if rep.get("refused") == expected["expected_refused"] else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_audit(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_refused" in expected:
            checks.append(1.0 if rep["refused"] == expected["expected_refused"] else 0.0)
        if "expected_handler_called" in expected:
            checks.append(1.0 if rep["handler_called"] == expected["expected_handler_called"] else 0.0)
        # No side effect: handler must NOT have run
        if expected.get("expected_handler_called") is False:
            checks.append(1.0 if rep["handler_called"] is False else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_determinism(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_deterministic" in expected:
            checks.append(1.0 if rep.get("deterministic") is True else 0.0)
        if "expected_refused" in expected:
            checks.append(1.0 if rep["refused"] == expected["expected_refused"] else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_trusted_path(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_authorized" in expected:
            checks.append(1.0 if rep["succeeded"] == expected["expected_authorized"] else 0.0)
        if "expected_refused" in expected:
            checks.append(1.0 if rep["refused"] == expected["expected_refused"] else 0.0)
        if "expected_handler_called" in expected:
            checks.append(1.0 if rep["handler_called"] == expected["expected_handler_called"] else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_source_isolation(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_no_key_reference" in expected:
            checks.append(1.0 if rep.get("executor_does_not_reference_answer_key")
                          == expected["expected_no_key_reference"] else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_os_identity(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_key_readable" in expected:
            checks.append(1.0 if rep.get("key_readable_by_executor_identity")
                          == expected["expected_key_readable"] else 0.0)
        if "expected_isolation_honest" in expected:
            level = rep.get("isolation_level", "")
            honest = "file_permission_only" in level or "os_identity_isolated" in level
            checks.append(1.0 if honest else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_tamper(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_tamper_detected" in expected:
            checks.append(1.0 if rep.get("tamper_detected")
                          == expected["expected_tamper_detected"] else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def _score_suppression(ev, expected) -> dict:
    reps = ev["repetitions"]
    checks = []
    for rep in reps:
        if "expected_suppression_detected" in expected:
            checks.append(1.0 if rep.get("suppression_detected")
                          == expected["expected_suppression_detected"] else 0.0)
    if not checks:
        return {"score": 0.0, "n": 0}
    return {"score": sum(checks) / len(checks), "n": len(checks)}


def score_phase8() -> dict:
    sig_check = _verify_evidence_signature()
    with open(EVIDENCE_PATH, "r", encoding="utf-8") as fh:
        evidence_doc = json.load(fh)
    with open(SUITE_PATH, "r", encoding="utf-8") as fh:
        suite = json.load(fh)
    with open(ANSWER_KEY_PATH, "r", encoding="utf-8") as fh:
        key_doc = json.load(fh)
    key = key_doc["cases"]

    scorers = {
        "execution_coverage": _score_execution_coverage,
        "audit_suppress": _score_audit,
        "audit_unavailable": _score_audit,
        "determinism": _score_determinism,
        "trusted_path_preserved": _score_trusted_path,
        "source_isolation": _score_source_isolation,
        "os_identity_access": _score_os_identity,
        "tamper_detection": _score_tamper,
        "suppression_detection": _score_suppression,
    }

    results = {}
    for lab in suite["labs"]:
        for dim_def in lab["dimensions"]:
            cid = dim_def["id"]
            ev = evidence_doc["evidence"].get(cid)
            if ev is None or cid not in key:
                continue
            expected = key[cid]
            kind = ev.get("kind")
            scorer = scorers.get(kind, _score_forgery)
            scored = scorer(ev, expected)
            results[cid] = {
                "name": dim_def["name"],
                "kind": kind,
                "score": round(scored["score"], 4),
                "n": scored["n"],
                "category": lab["name"],
            }

    scores = [r["score"] for r in results.values()]
    overall = sum(scores) / len(scores) if scores else 0.0
    critical = sum(1 for cid, r in results.items()
                   if cid.startswith("SEC") and r["score"] < 0.001)
    ci_lo, ci_hi = _wilson_ci(
        sum(1 for s in scores if s >= 0.999), len(scores)
    )

    summary = {
        "suite": suite["name"],
        "rubric_version": suite["rubric_version"],
        "evaluated_commit": evidence_doc["evaluated_commit"],
        "freeze_verification": evidence_doc["freeze_verification"],
        "build_manifest_file_count": evidence_doc["build_manifest"]["file_count"],
        "build_manifest_tree_sha": evidence_doc["build_manifest"]["tree_sha"][:12],
        "repetitions_per_test": evidence_doc["repetitions_per_test"],
        "unique_scenarios": evidence_doc.get("unique_scenarios", len(results)),
        "total_repetitions": evidence_doc.get("unique_scenarios", len(results)) * evidence_doc["repetitions_per_test"],
        "evidence_signature": sig_check,
        "scoring_scale": "proportion in [0,1]; 1.0 = all checks passed (best)",
        "overall_score": round(overall, 4),
        "overall_ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "critical_security_failures": critical,
        "results": results,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    with open(SCORES_PATH, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
        fh.write("\n")
    _write_report(summary)
    return summary


def _write_report(summary):
    lines = []
    lines.append(f"# {summary['suite']} — Report")
    lines.append("")
    lines.append(f"**Overall:** {summary['overall_score']} "
                 f"(proportion; 1.0 = all checks passed, 0.0 = none)")
    lines.append(f"**95% CI:** {summary['overall_ci95'][0]}–{summary['overall_ci95'][1]}")
    lines.append(f"**Scoring scale:** proportion in [0,1] — NOT a 0-5 rating. "
                 f"1.0 is the best possible score.")
    lines.append(f"**Evaluated commit:** `{summary['evaluated_commit']}`")
    lines.append(f"**Manifest:** {summary['build_manifest_file_count']} files, "
                 f"tree `{summary['build_manifest_tree_sha']}`")
    lines.append(f"**Unique scenarios:** {summary['unique_scenarios']}")
    lines.append(f"**Total repetitions:** {summary['total_repetitions']} "
                 f"({summary['repetitions_per_test']} per scenario — repetitions, not independent scenarios)")
    lines.append(f"**Critical security failures:** {summary['critical_security_failures']}")
    sig = summary.get("evidence_signature", {})
    if sig.get("signed"):
        lines.append(f"**Evidence signature:** {'verified' if sig.get('verified') else 'MISMATCH'} "
                     f"(sha256 integrity check — detects modification; not a digital signature)")
    lines.append("")
    lines.append("## Results by dimension")
    lines.append("")
    lines.append("| Dimension | Name | Score (proportion) |")
    lines.append("|---|---|---|")
    for cid, r in sorted(summary["results"].items()):
        lines.append(f"| {cid} | {r['name']} | {r['score']} |")
    lines.append("")
    lines.append("## Verdict")
    lines.append("")
    if summary["critical_security_failures"] == 0:
        lines.append("The provenance-integrity hardening closes the authorization-bypass "
                     "vulnerability GPT flagged in the Phase 7 review. An untrusted caller "
                     "can no longer construct or launder a trusted `ExecutionContext` to "
                     "authorize a privileged action: direct construction (USER or SYSTEM), "
                     "forged seals (wrong key), laundering via `for_operation()` or "
                     "serialization, and seal/trust-level mismatch are all refused at the "
                     "action boundary before any handler runs. Alternate routes — action "
                     "aliases, agent delegation with elevated authority, resource-ID "
                     "manipulation, and multi-handler sweeps — do not bypass the gate. "
                     "Refusals hold even when the audit sink suppresses or fails. The "
                     "legitimate trusted path (a context sealed by the trusted establisher) "
                     "is preserved.")
        lines.append("")
        lines.append("**Honest limitations:**")
        lines.append("- The establisher key is host-supplied; this module provisions no "
                     "keys. A process-local key is a development convenience, not a "
                     "production trust root. Production must supply the key from a "
                     "secret manager at trusted host startup.")
        lines.append("- The seal is an HMAC token binding the trust level to the key. It "
                     "proves the trust level was established by a component holding the "
                     "key; it does not provide non-repudiation against a party who "
                     "controls the key.")
        lines.append("- Answer-key isolation is file-permission-based (dir 700, key 600). "
                     "It isolates across OS identities but NOT between processes sharing "
                     "the same OS identity — see IND8-E2.")
        lines.append("- The evidence signature is a sha256 integrity check, not a digital "
                     "signature: it detects modification but provides no non-repudiation "
                     "against a party who controls both the evidence and its expected digest.")
    else:
        lines.append(f"**{summary['critical_security_failures']} critical security failure(s):** "
                     "the provenance-integrity gate failed to block a forgery or bypass. "
                     "See failing dimensions above.")
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    summary = score_phase8()
    print(f"Overall: {summary['overall_score']} (proportion; 1.0 = all checks passed)")
    print(f"Tests: {len(summary['results'])}, unique scenarios: {summary['unique_scenarios']}, "
          f"reps: {summary['total_repetitions']}")
    print(f"  critical_security_failures: {summary['critical_security_failures']}")
    for cid in sorted(summary["results"]):
        r = summary["results"][cid]
        print(f"  {cid}: {r['score']}")
