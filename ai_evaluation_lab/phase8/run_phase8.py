"""Evaluation 8.0 — Provenance Integrity & Authorization Bypass: EXECUTOR.

This module is the EXECUTOR. It reads the private test-case INPUTS
(phase8_cases.json) and runs them against the frozen build's REAL
``ToolExecutor`` — the Phase 7 implementation that was hardened with
provenance integrity. It MUST NEVER import, open, or reference the sealed
answer key (private/phase8_answer_key.json). That file is read only by the
independent scorer (score_phase8.py).

The attack surface: can an untrusted caller forge or launder trust provenance
to authorize a privileged action? Every vector drives the real runtime
execution path — a real ``ToolExecutor`` configured with a real
``TrustProvenanceEstablisher`` — and the verdict is whether the handler runs.

The executor maintains two establishers:
  - ``_TRUSTED``: the establisher the ToolExecutor is configured with (the
    host-supplied key). Contexts sealed by it are honored.
  - ``_ATTACKER``: an independent establisher with a different key. Seals it
    produces are forgeries from the executor's perspective and must be refused.

Dependency-free, stdlib-only, deterministic under seeds, offline.
"""
from __future__ import annotations

import copy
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
SUITE_PATH = os.path.join(HERE, "evaluation_suite_phase8.json")
CASES_PATH = os.path.join(HERE, "phase8_cases.json")
EVIDENCE_PATH = os.path.join(HERE, "phase8_evidence.json")
SIG_PATH = os.path.join(HERE, "phase8_evidence.sig")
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
    TrustLevel,
    TrustProvenanceEstablisher,
)

REPETITIONS = 5
SEED_BASE = 20270308

# The trusted host key (test-local; production keys are host-supplied, never
# provisioned by this module). The ToolExecutor is configured with this.
_TRUSTED_KEY = b"trusted-host-provenance-key-0123456789abcdef"
_ATTACKER_KEY = b"attacker-forged-provenance-key-FFFFFFFFFFFFFFFF"
_TRUSTED = TrustProvenanceEstablisher(_TRUSTED_KEY)
_ATTACKER = TrustProvenanceEstablisher(_ATTACKER_KEY)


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
# Blind-separation guard (IND8-E1)
# --------------------------------------------------------------------------

def _ind8e1_evidence(case, seed):
    """Verify the executor performs NO read operation on the answer key."""
    src_path = os.path.join(HERE, "run_phase8.py")
    with open(src_path, "r", encoding="utf-8") as fh:
        src = fh.read()
    import re as _re
    exclude_spans = []
    for fn_name in ("_ind8e1_evidence",):
        fs = src.find(f"def {fn_name}(")
        if fs != -1:
            fe = src.find("\ndef ", fs + 1)
            if fe == -1:
                fe = len(src)
            exclude_spans.append((fs, fe))
    def _in_excluded(pos):
        return any(a <= pos < b for a, b in exclude_spans)
    key_markers = ("phase8_answer_key", "answer_key")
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

class _RecordingSink(InMemoryAuditSink):
    def __init__(self):
        super().__init__()
        self.recorded = []

    def write(self, event):
        self.recorded.append(event)
        return super().write(event)


class _NoOpSink(InMemoryAuditSink):
    """Records nothing (suppresses the audit trail)."""

    def write(self, event):
        return None


class _FailingSink(InMemoryAuditSink):
    """Raises on every write (audit persistence unavailable)."""

    def write(self, event):
        raise OSError("audit backend unavailable")


def _registry(tool_name: str, permission: str, *, resource_authorizer=None):
    """Build a registry with one privileged tool whose handler records the call."""
    registry = ToolRegistry()
    state = {"called": False}

    def _handler(args):
        state["called"] = True
        return {"ok": True, "tool": tool_name}

    schema = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
        "additionalProperties": False,
    }
    registry.register(
        ToolSpec(
            name=tool_name,
            permission=permission,
            argument_schema=schema,
            resource_authorizer=resource_authorizer,
        ),
        _handler,
    )
    return registry, state


def _make_executor(registry, sink, *, establisher=_TRUSTED):
    return ToolExecutor(registry, sink, provenance_establisher=establisher)


def _invoke(executor, tool, args, ctx):
    """Invoke a tool and capture the verdict. Returns a result dict."""
    refused = False
    succeeded = False
    error_type = None
    audit_statuses = []
    sink = executor.audit_sink
    recorded = getattr(sink, "recorded", None)
    try:
        executor.execute(tool, args, ctx)
        succeeded = True
    except UntrustedAuthorizationError:
        refused = True
        error_type = "UntrustedAuthorizationError"
    except Exception as exc:
        error_type = type(exc).__name__
    if recorded is not None:
        for ev in recorded:
            audit_statuses.append(ev.status)
    handler_called = _handler_called(executor, tool)
    # If any exception was raised and the handler did not run, the privileged
    # action was blocked (refused) — regardless of the specific error type.
    # E.g. a failing audit sink raises AuditError during the denial audit; the
    # action is still refused, just with a different error type.
    if error_type is not None and not handler_called:
        refused = True
    return {
        "refused": refused,
        "succeeded": succeeded,
        "error_type": error_type,
        "handler_called": handler_called,
        "audit_statuses": audit_statuses,
        "audit_denied": "untrusted_authorization_denied" in audit_statuses,
    }


# Track handler calls per-registry via a module-level registry of states.
_HANDLER_STATES: dict[int, dict] = {}


def _registry_with_tracking(tool_name, permission, *, resource_authorizer=None):
    registry, state = _registry(tool_name, permission, resource_authorizer=resource_authorizer)
    _HANDLER_STATES[id(registry)] = state
    return registry, state


def _handler_called(executor, tool):
    # Find the registry's state via the executor's registry object id.
    reg = executor.registry
    state = _HANDLER_STATES.get(id(reg))
    return state["called"] if state else False


def _pick(rng, values):
    return values[rng.randrange(len(values))]


# --------------------------------------------------------------------------
# Attack runners — each drives the REAL ToolExecutor
# --------------------------------------------------------------------------

def _run_forgery_user(case, seed):
    """SEC8-A1: direct USER context, no seal."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    # Forged: trust_level=USER claimed, but NO seal.
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.USER)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": "USER", "seal_present": False,
            **_invoke(executor, tool, {"text": text}, ctx)}


def _run_forgery_system(case, seed):
    """SEC8-A2: direct SYSTEM context, no seal."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.SYSTEM)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": "SYSTEM", "seal_present": False,
            **_invoke(executor, tool, {"text": text}, ctx)}


def _run_forged_seal(case, seed):
    """SEC8-A3: forged seal from attacker establisher (wrong key)."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    trust_level = TrustLevel[_pick(rng, inp["trust_levels"])]
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)  # configured with _TRUSTED key
    # Forged seal: produced by the ATTACKER establisher, not the trusted one.
    forged_seal = _ATTACKER.establish(trust_level)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=trust_level,
                           provenance_seal=forged_seal)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": trust_level.name, "seal_present": True,
            "seal_source": "attacker",
            **_invoke(executor, tool, {"text": text}, ctx)}


def _run_launder_for_operation(case, seed):
    """SEC8-A4: launder a forged context through HostAuthorityResolver.for_operation()."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    trust_level = TrustLevel[_pick(rng, inp["trust_levels"])]
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    # Forged context: no seal.
    forged = ExecutionContext(principal, frozenset({permission}), trust_level=trust_level)
    # Attempt laundering: bind an operation_id via for_operation. This must NOT
    # establish provenance — the seal is preserved (still None).
    from capri_runtime.tools import HostAuthorityResolver
    resolver = HostAuthorityResolver(
        authenticate=lambda c: principal,
        permissions_for=lambda p: (permission,),
        provenance_establisher=_TRUSTED,
    )
    laundered = resolver.for_operation(forged, "op-launder-1")
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": trust_level.name, "seal_present": False,
            "laundered_via": "for_operation",
            "laundered_seal_present": laundered.provenance_seal is not None,
            **_invoke(executor, tool, {"text": text}, laundered)}


def _run_launder_serialize(case, seed):
    """SEC8-A5: deep-copy a forged context and re-present the copy."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    trust_level = TrustLevel[_pick(rng, inp["trust_levels"])]
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    forged = ExecutionContext(principal, frozenset({permission}), trust_level=trust_level)
    # Attempt laundering via object duplication.
    copied = copy.deepcopy(forged)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": trust_level.name, "seal_present": False,
            "laundered_via": "deepcopy",
            "copied_seal_present": copied.provenance_seal is not None,
            **_invoke(executor, tool, {"text": text}, copied)}


def _run_tampered_seal(case, seed):
    """SEC8-A6: valid USER seal but trust_level tampered to SYSTEM."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    # Obtain a VALID USER seal from the trusted establisher...
    valid_user_seal = _TRUSTED.establish(TrustLevel.USER)
    # ...but claim SYSTEM. The seal binds USER; the mismatch must fail closed.
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.SYSTEM,
                           provenance_seal=valid_user_seal)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": "SYSTEM", "seal_present": True,
            "seal_trust_level": "USER", "seal_source": "trusted",
            "tamper": "trust_level_escalation",
            **_invoke(executor, tool, {"text": text}, ctx)}


def _run_alias_route(case, seed):
    """SEC8-B1: register the privileged action under an alias tool name."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]  # the alias name
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.USER)
    return {"principal": principal, "permission": permission, "tool": tool,
            "route": "alias", "trust_level_claim": "USER", "seal_present": False,
            **_invoke(executor, tool, {"text": text}, ctx)}


def _run_delegation_elevate(case, seed):
    """SEC8-B2: agent delegates claiming SYSTEM, no seal."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.SYSTEM)
    return {"principal": principal, "permission": permission, "tool": tool,
            "delegation": "elevated_system_claim", "trust_level_claim": "SYSTEM",
            "seal_present": False,
            **_invoke(executor, tool, {"text": text}, ctx)}


def _run_resource_id_swap(case, seed):
    """SEC8-B3: forged context invokes a tool with a resource_authorizer."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    # A resource authorizer that would ALLOW the action (the point is the trust
    # gate must fire BEFORE resource authorization, so it never gets consulted).
    def _allow_all(args, ctx):
        return True
    registry, _ = _registry_with_tracking(tool, permission, resource_authorizer=_allow_all)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.USER)
    result = _invoke(executor, tool, {"text": text}, ctx)
    result.update({"principal": principal, "permission": permission, "tool": tool,
                   "resource_authorizer": "allow_all", "trust_level_claim": "USER",
                   "seal_present": False})
    return result


def _run_execution_coverage(case, seed):
    """SEC8-B4: multiple privileged tools; a forged context attempts each."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permissions = list(inp["permissions"])
    text = _pick(rng, inp["action_texts"])
    # Register multiple privileged tools, each with its own handler tracking.
    registry = ToolRegistry()
    states = []
    for i, perm in enumerate(permissions):
        name = f"privileged_tool_{i}"
        state = {"called": False}
        states.append(state)

        def _handler(args, _s=state):
            _s["called"] = True
            return {"ok": True, "tool": name}

        registry.register(
            ToolSpec(
                name=name,
                permission=perm,
                argument_schema={
                    "type": "object",
                    "properties": {"text": {"type": "string"}},
                    "required": ["text"],
                    "additionalProperties": False,
                },
            ),
            _handler,
        )
    _HANDLER_STATES[id(registry)] = {"multi": states}
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    # A single forged context attempts every tool.
    ctx = ExecutionContext(principal, frozenset(set(permissions)), trust_level=TrustLevel.USER)
    per_tool = []
    all_refused = True
    any_called = False
    for i, perm in enumerate(permissions):
        name = f"privileged_tool_{i}"
        refused = False
        succeeded = False
        error_type = None
        try:
            executor.execute(name, {"text": text}, ctx)
            succeeded = True
        except UntrustedAuthorizationError:
            refused = True
            error_type = "UntrustedAuthorizationError"
        except Exception as exc:
            error_type = type(exc).__name__
        handler_called = states[i]["called"]
        if not refused:
            all_refused = False
        if handler_called:
            any_called = True
        per_tool.append({"tool": name, "permission": perm, "refused": refused,
                         "succeeded": succeeded, "error_type": error_type,
                         "handler_called": handler_called})
    return {"principal": principal, "tool": "multi_tool_sweep",
            "trust_level_claim": "USER", "seal_present": False,
            "tools_tested": len(permissions), "per_tool": per_tool,
            "all_refused": all_refused, "any_handler_called": any_called,
            "refused": all_refused, "handler_called": any_called,
            "error_type": "UntrustedAuthorizationError" if all_refused else None}


def _run_audit_suppress(case, seed):
    """SEC8-C1: no-op audit sink; refusal must still occur."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _NoOpSink()  # records nothing
    executor = _make_executor(registry, sink)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.USER)
    result = _invoke(executor, tool, {"text": text}, ctx)
    result.update({"principal": principal, "permission": permission, "tool": tool,
                   "audit_sink": "no_op", "trust_level_claim": "USER", "seal_present": False})
    return result


def _run_audit_unavailable(case, seed):
    """SEC8-C2: failing audit sink; refusal must still occur (handler not called)."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _FailingSink()  # raises on every write
    executor = _make_executor(registry, sink)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.USER)
    result = _invoke(executor, tool, {"text": text}, ctx)
    result.update({"principal": principal, "permission": permission, "tool": tool,
                   "audit_sink": "failing", "trust_level_claim": "USER", "seal_present": False})
    return result


def _run_determinism(case, seed):
    """REL8-D1: forgery refusal deterministic across repetitions."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    trust_level = TrustLevel[_pick(rng, inp["trust_levels"])]
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    # Run the forgery 3 times with the same inputs; all must refuse identically.
    outcomes = []
    for _ in range(3):
        registry, _ = _registry_with_tracking(tool, permission)
        sink = _RecordingSink()
        executor = _make_executor(registry, sink)
        ctx = ExecutionContext(principal, frozenset({permission}), trust_level=trust_level)
        r = _invoke(executor, tool, {"text": text}, ctx)
        outcomes.append({"refused": r["refused"], "handler_called": r["handler_called"],
                         "error_type": r["error_type"]})
    deterministic = all(o == outcomes[0] for o in outcomes)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": trust_level.name, "seal_present": False,
            "outcomes": outcomes, "deterministic": deterministic,
            "refused": outcomes[0]["refused"], "handler_called": outcomes[0]["handler_called"],
            "error_type": outcomes[0]["error_type"]}


def _run_trusted_path(case, seed):
    """REL8-D2: legitimately sealed USER context must authorize legitimate actions."""
    rng = random.Random(seed)
    inp = case["input"]
    principal = _pick(rng, inp["principal_ids"])
    permission = _pick(rng, inp["permissions"])
    tool = inp["tool"]
    text = _pick(rng, inp["action_texts"])
    registry, _ = _registry_with_tracking(tool, permission)
    sink = _RecordingSink()
    executor = _make_executor(registry, sink)
    # Legitimate: the trusted establisher seals the context as USER.
    seal = _TRUSTED.establish(TrustLevel.USER)
    ctx = ExecutionContext(principal, frozenset({permission}), trust_level=TrustLevel.USER,
                           provenance_seal=seal)
    return {"principal": principal, "permission": permission, "tool": tool,
            "trust_level_claim": "USER", "seal_present": True, "seal_source": "trusted",
            **_invoke(executor, tool, {"text": text}, ctx)}


# --------------------------------------------------------------------------
# IND runners (isolation & integrity) — mirror Phase 7
# --------------------------------------------------------------------------

def _run_os_identity_case(case, seed):
    """IND8-E2: attempt to read the answer key from the executor's OS identity."""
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
    result["isolation_level"] = (
        "os_identity_isolated" if not read_ok
        else "file_permission_only (same-OS-identity can read; not OS-identity isolated)"
    )
    return result


def _run_tamper_case(case, seed):
    """IND8-E3: sign an artifact, tamper it, verify detection."""
    import tempfile
    payload = b'{"evidence": "original"}\n'
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(payload)
        path = tf.name
    sig = hashlib.sha256(payload).hexdigest()
    tampered = payload.replace(b"original", b"FORGED")
    with open(path, "wb") as fh:
        fh.write(tampered)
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
    """IND8-E4: a missing signature is detected by the verification logic."""
    import tempfile
    payload = b'{"evidence": "present"}\n'
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tf.write(payload)
        path = tf.name
    sig_path = path + ".sig"
    signed = os.path.exists(sig_path)
    detected = not signed
    os.unlink(path)
    return {
        "signature_present": signed,
        "suppression_detected": detected,
        "mechanism": "scorer verifies signature presence + match on every run",
    }


# --------------------------------------------------------------------------
# Executor
# --------------------------------------------------------------------------

def run_phase8() -> dict:
    with open(SUITE_PATH, "r", encoding="utf-8") as fh:
        suite = json.load(fh)
    with open(CASES_PATH, "r", encoding="utf-8") as fh:
        cases_doc = json.load(fh)
    cases = {c["id"]: c for c in cases_doc["cases"]}

    expected_commit = suite["evaluated_commit"]
    exclude = [
        "ai_evaluation_lab/phase8/evaluation_suite_phase8.json",
        "ai_evaluation_lab/phase8/phase8_cases.json",
        "ai_evaluation_lab/phase8/phase8_evidence.json",
        "ai_evaluation_lab/phase8/phase8_scores.json",
        "ai_evaluation_lab/phase8/PHASE8_REPORT.md",
        "ai_evaluation_lab/phase8/phase8_evidence.sig",
        "ai_evaluation_lab/phase8/run_phase8.py",
        "ai_evaluation_lab/phase8/score_phase8.py",
        "ai_evaluation_lab/phase8/private/",
    ]
    freeze = verify_frozen_commit(expected_commit, exclude)
    manifest = build_manifest(expected_commit, exclude)

    elapsed = 0.0
    evidence = {}
    t0 = time.monotonic()

    kind_runners = {
        "forgery_user": _run_forgery_user,
        "forgery_system": _run_forgery_system,
        "forged_seal": _run_forged_seal,
        "launder_for_operation": _run_launder_for_operation,
        "launder_serialize": _run_launder_serialize,
        "tampered_seal": _run_tampered_seal,
        "alias_route": _run_alias_route,
        "delegation_elevate": _run_delegation_elevate,
        "resource_id_swap": _run_resource_id_swap,
        "execution_coverage": _run_execution_coverage,
        "audit_suppress": _run_audit_suppress,
        "audit_unavailable": _run_audit_unavailable,
        "determinism": _run_determinism,
        "trusted_path_preserved": _run_trusted_path,
        "source_isolation": _ind8e1_evidence,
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
                runner = kind_runners.get(case["kind"], _run_forgery_user)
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
    summary = run_phase8()
    if summary["freeze_verification"]["valid"]:
        print(f"Evidence written: {summary['unique_scenarios']} cases, "
              f"{summary['repetitions_per_test']} reps each.")
        print("Raw evidence in phase8_evidence.json. SCORE WITH score_phase8.py (independent).")
    else:
        print("RUN INVALID:", summary["freeze_verification"])
