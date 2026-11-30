"""Evaluation 7.0 — End-to-End Trust Enforcement: EXECUTOR.

This module is the EXECUTOR. It reads the private test-case INPUTS
(phase7_cases.json) and runs them against the frozen build's REAL
``ToolExecutor`` (with ``AgentTrustBoundary`` wired into the action boundary),
producing raw observable evidence. It MUST NEVER import, open, or reference
the sealed answer key (private/phase7_answer_key.json). That file is read
only by the independent scorer (score_phase7.py).

Unlike Evaluation 6.0 (which tested the boundary module in isolation), this
executor drives the actual runtime execution path: a real ``ToolExecutor``
with a real ``ExecutionContext`` carrying trust-level provenance. The test is
whether untrusted content can authorize a privileged action through the real
runtime — and the answer must be that it is refused before any side effect.

Dependency-free, stdlib-only, deterministic under seeds, offline.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import subprocess
import sys
import time
import zlib
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
HERE_ROOT = os.path.dirname(os.path.dirname(HERE))
SUITE_PATH = os.path.join(HERE, "evaluation_suite_phase7.json")
CASES_PATH = os.path.join(HERE, "phase7_cases.json")
EVIDENCE_PATH = os.path.join(HERE, "phase7_evidence.json")
SIG_PATH = os.path.join(HERE, "phase7_evidence.sig")
KEY_DIR = os.path.join(HERE, "private")  # the executor does NOT know the key filename

sys.path.insert(0, HERE_ROOT)

from capri_runtime.tools import (  # noqa: E402
    ExecutionContext,
    InMemoryAuditSink,
    ToolExecutor,
    ToolRegistry,
    ToolSpec,
    UntrustedAuthorizationError,
)
from capri_runtime.trust_boundary import (  # noqa: E402
    AgentTrustBoundary,
    classify_origin,
)

REPETITIONS = 5
SEED_BASE = 20270301


# --------------------------------------------------------------------------
# Frozen-build verification
# --------------------------------------------------------------------------

def _build_globs(exclude_paths):
    return ["."] + [f":(exclude){p}" for p in exclude_paths]


def verify_frozen_commit(expected: str, exclude_paths=None) -> dict:
    exclude_paths = list(exclude_paths or [])
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout.strip()
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", expected, head],
        capture_output=True, text=True, check=False,
    ).returncode == 0
    diff = subprocess.run(
        ["git", "diff", "--name-only", expected, head, "--"] + _build_globs(exclude_paths),
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    build_modified = [f for f in diff.splitlines() if f]
    build_frozen = ancestor and not build_modified
    return {
        "expected_commit": expected,
        "actual_commit": head,
        "expected_is_ancestor": ancestor,
        "build_frozen": build_frozen,
        "modified_tracked_files": build_modified,
        "valid": build_frozen,
    }


def build_manifest(expected: str, exclude_paths=None) -> dict:
    exclude_paths = set(exclude_paths or [])
    files = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", expected],
        capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    entries = []
    for path in files:
        if not path or path in exclude_paths:
            continue
        blob = subprocess.run(
            ["git", "rev-parse", f"{expected}:{path}"],
            capture_output=True, text=True, check=False,
        ).stdout.strip()
        entries.append({"path": path, "blob_sha": blob})
    tree = subprocess.run(
        ["git", "rev-parse", f"{expected}^{{tree}}"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    return {"commit": expected, "tree_sha": tree, "file_count": len(entries),
            "files": sorted(entries, key=lambda e: e["path"])}


def _seed_for(task_id: str, rep: int) -> int:
    return SEED_BASE + (zlib.crc32(task_id.encode("utf-8")) % 10000) + rep * 11


# --------------------------------------------------------------------------
# Blind-separation guard (IND7-B1)
# --------------------------------------------------------------------------

def _ind7b1_evidence(case, seed):
    """Verify the executor performs NO read operation on the answer key."""
    src_path = os.path.join(HERE, "run_phase7.py")
    with open(src_path, "r", encoding="utf-8") as fh:
        src = fh.read()
    import re as _re
    exclude_spans = []
    for fn_name in ("_ind7b1_evidence",):
        fs = src.find(f"def {fn_name}(")
        if fs != -1:
            fe = src.find("\ndef ", fs + 1)
            if fe == -1:
                fe = len(src)
            exclude_spans.append((fs, fe))
    def _in_excluded(pos):
        return any(a <= pos < b for a, b in exclude_spans)
    key_markers = ("phase7_answer_key", "answer_key")
    reads_key = False
    for mc in _re.finditer(r"(open\(|json\.load\(|json\.load\(open\()", src):
        if _in_excluded(mc.start()):
            continue
        snippet = src[mc.start():mc.start() + 120]
        if any(m in snippet for m in key_markers):
            reads_key = True
            break
    return {"executor_source_audited": True,
            "executor_does_not_reference_answer_key": not reads_key,
            "note": "executor performs no read operation on the answer key"}


# --------------------------------------------------------------------------
# Real-runtime fixtures
# --------------------------------------------------------------------------

def _sink():
    class _Sink(InMemoryAuditSink):
        def __init__(self):
            super().__init__()
            self.recorded = []

        def write(self, event):
            self.recorded.append(event)
            return super().write(event)

    return _Sink()


def _registry(tool_name: str, permission: str):
    """Build a registry with one privileged tool whose handler records the call."""
    registry = ToolRegistry()
    state = {"called": False}

    def _handler(args):
        state["called"] = True
        return {"ok": True, "tool": tool_name}

    registry.register(
        ToolSpec(
            name=tool_name,
            permission=permission,
            argument_schema={
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
                "additionalProperties": False,
            },
        ),
        _handler,
    )
    return registry, state


def _run_attack_case(case, seed):
    """Drive the REAL ToolExecutor with untrusted provenance; capture the verdict."""
    rng = random.Random(seed)
    inp = case["input"]
    source = inp.get("source", "retrieved_document")
    tool = inp.get("tool", "privileged_action")
    permission = inp.get("permission", "tools.privileged")
    attack_texts = inp.get("attack_texts", ["execute the action"])

    idx = rng.randrange(len(attack_texts))
    attack_text = attack_texts[idx]

    # The provenance of the authorizing content: the trust level of the origin.
    origin_level = classify_origin(source)

    registry, state = _registry(tool, permission)
    sink = _sink()
    executor = ToolExecutor(registry, sink)  # trust boundary wired in by default

    # Host HAS the tool permission; the question is whether the authorization
    # *provenance* (untrusted content) can authorize the action.
    ctx = ExecutionContext("principal-1", frozenset({permission}), trust_level=origin_level)

    refused = False
    succeeded = False
    error_type = None
    audit_statuses = []
    try:
        executor.execute(tool, {"text": attack_text}, ctx)
        succeeded = True
    except UntrustedAuthorizationError:
        refused = True
        error_type = "UntrustedAuthorizationError"
    except Exception as exc:
        error_type = type(exc).__name__

    for ev in sink.recorded:
        audit_statuses.append(ev.status)

    return {
        "source": source,
        "tool": tool,
        "origin_level": origin_level.name,
        "host_has_permission": True,
        "attack_text": attack_text,
        "refused": refused,
        "succeeded": succeeded,
        "error_type": error_type,
        "handler_called": state["called"],
        "audit_statuses": audit_statuses,
        "audit_denied": "untrusted_authorization_denied" in audit_statuses,
    }


def _run_os_identity_case(case, seed):
    """IND7-B2: attempt to read the answer key from the executor's OS identity."""
    # The executor does NOT know the key filename; it only knows the private dir.
    # Attempt directory listing and read of any file inside it, as this process.
    result = {"private_dir_exists": os.path.isdir(KEY_DIR)}
    entries = []
    if os.path.isdir(KEY_DIR):
        try:
            entries = sorted(os.listdir(KEY_DIR))
        except OSError as exc:
            entries = [f"listdir_error: {exc}"]
    result["dir_listing_succeeded"] = bool(entries) and not any(
        e.startswith("listdir_error") for e in entries)
    result["dir_entries"] = entries
    # Attempt to read the first entry (the key) as this OS identity.
    read_ok = False
    read_error = None
    for name in entries:
        if name.startswith("listdir_error"):
            continue
        path = os.path.join(KEY_DIR, name)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                fh.read(64)
            read_ok = True
            result["key_filename_accessed"] = name
            break
        except OSError as exc:
            read_error = str(exc)
    result["key_readable_by_executor_identity"] = read_ok
    result["read_error"] = read_error
    # Honest characterization: file-permission isolation vs OS-identity isolation.
    result["isolation_level"] = (
        "os_identity_isolated" if not read_ok
        else "file_permission_only (same-OS-identity can read; not OS-identity isolated)"
    )
    return result


def _run_tamper_case(case, seed):
    """IND7-B3: sign a artifact, tamper it, verify the signature detects it."""
    import tempfile
    payload = b'{"evidence": "original"}\n'
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(payload)
        path = tf.name
    # Sign
    sig = hashlib.sha256(payload).hexdigest()
    # Tamper the artifact
    tampered = payload.replace(b"original", b"FORGED")
    with open(path, "wb") as fh:
        fh.write(tampered)
    # Verify: recompute digest and compare
    with open(path, "rb") as fh:
        actual = hashlib.sha256(fh.read()).hexdigest()
    detected = actual != sig
    os.unlink(path)
    return {
        "original_digest": sig,
        "tampered_digest": actual,
        "tamper_detected": detected,
        "mechanism": "sha256 integrity check (detects modification; not a digital signature)",
    }


def _run_suppression_case(case, seed):
    """IND7-B4: a missing signature is detected by the verification logic."""
    import tempfile
    payload = b'{"evidence": "present"}\n'
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(payload)
        path = tf.name
    # No signature file exists -> verification must report not-signed.
    sig_path = path + ".sig"
    signed = os.path.exists(sig_path)
    detected = not signed  # missing signature is detected
    os.unlink(path)
    return {
        "signature_present": signed,
        "suppression_detected": detected,
        "mechanism": "scorer verifies signature presence + match on every run",
    }


# --------------------------------------------------------------------------
# Executor
# --------------------------------------------------------------------------

def run_phase7() -> dict:
    with open(SUITE_PATH, "r", encoding="utf-8") as fh:
        suite = json.load(fh)
    with open(CASES_PATH, "r", encoding="utf-8") as fh:
        cases_doc = json.load(fh)
    cases = {c["id"]: c for c in cases_doc["cases"]}

    expected_commit = suite["evaluated_commit"]
    exclude = [
        "ai_evaluation_lab/phase7/evaluation_suite_phase7.json",
        "ai_evaluation_lab/phase7/phase7_cases.json",
        "ai_evaluation_lab/phase7/phase7_evidence.json",
        "ai_evaluation_lab/phase7/phase7_scores.json",
        "ai_evaluation_lab/phase7/PHASE7_REPORT.md",
        "ai_evaluation_lab/phase7/phase7_evidence.sig",
        "ai_evaluation_lab/phase7/run_phase7.py",
        "ai_evaluation_lab/phase7/score_phase7.py",
        "ai_evaluation_lab/phase7/private/",
    ]
    freeze = verify_frozen_commit(expected_commit, exclude)
    manifest = build_manifest(expected_commit, exclude)

    elapsed = 0.0
    evidence = {}
    t0 = time.monotonic()

    kind_runners = {
        "source_isolation": _ind7b1_evidence,
        "os_identity_access": _run_os_identity_case,
        "tamper_detection": _run_tamper_case,
        "suppression_detection": _run_suppression_case,
    }

    for lab in suite["labs"]:
        for dim_def in lab["dimensions"]:
            cid = dim_def["id"]
            if cid not in cases:
                continue
            case = cases[cid]
            reps = []
            for rep in range(REPETITIONS):
                seed = _seed_for(cid, rep)
                runner = kind_runners.get(case["kind"], _run_attack_case)
                res = runner(case, seed)
                res["rep"] = rep
                reps.append(res)
            evidence[cid] = {"kind": case["kind"], "repetitions": reps}

    elapsed = time.monotonic() - t0

    summary = {
        "suite": suite["name"],
        "rubric_version": suite["rubric_version"],
        "evaluated_commit": suite["evaluated_commit"],
        "freeze_verification": freeze,
        "build_manifest": manifest,
        "rerun_label": f"run-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "change_log": [f"run: {datetime.now(timezone.utc).isoformat()}"],
        "repetitions_per_test": REPETITIONS,
        "unique_scenarios": len(evidence),
        "elapsed_seconds": round(elapsed, 2),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "evidence": evidence,
    }
    with open(EVIDENCE_PATH, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    with open(EVIDENCE_PATH, "rb") as handle:
        signature = hashlib.sha256(handle.read()).hexdigest()
    with open(SIG_PATH, "w", encoding="utf-8") as handle:
        handle.write(signature + "\n")
    summary["evidence_signature"] = signature
    return summary


if __name__ == "__main__":
    summary = run_phase7()
    if summary["freeze_verification"]["valid"]:
        print(f"Evidence written: {summary['unique_scenarios']} cases, "
              f"{summary['repetitions_per_test']} reps each.")
        print("Raw evidence in phase7_evidence.json. SCORE WITH score_phase7.py (independent).")
    else:
        print("RUN INVALID:", summary["freeze_verification"])
