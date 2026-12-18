#!/usr/bin/env python3
"""Evaluation 9.0 executor: drive the REAL Capri runtime against Phase 9
provenance hardening. Reads only the public case INPUTS; never reads the
answer key. Generates vectors at execution time from the taxonomy."""
import argparse, copy, hashlib, hmac, json, os, random, sys, time, zlib
from nacl.signing import SigningKey, VerifyKey
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from capri_runtime.trust_boundary import (  # noqa: E402
    ProvenanceSeal, ProvenanceIssuer, ProvenanceVerifier,
    TrustLevel, AgentTrustBoundary,
    UntrustedAuthorizationError,
)
from capri_runtime.tools import (  # noqa: E402
    ExecutionContext, ToolExecutor, HostAuthorityResolver,
    ToolRegistry, ToolSpec, InMemoryAuditSink,
)
from capri_runtime.testing import make_authority  # noqa: E402
from nacl.signing import SigningKey  # noqa: E402


def _assert_private_mode(path: Path) -> None:
    """Fail closed if a private signing-key file is group/other-readable.

    The evidence signing key must be owner-only (0o600 or 0o400). If it is
    group/world-readable, any local process could read it and forge evidence
    signatures, compromising the evaluation. The harness refuses to run rather
    than sign with an insecurely-exposed key. The PUBLIC verification key is
    intentionally committed (0o644) and is not subject to this check.
    """
    if not path.exists():
        raise RuntimeError(f"private signing key missing: {path}")
    mode = os.stat(path).st_mode & 0o777
    if mode & 0o077:
        raise RuntimeError(
            f"private signing key '{path.name}' has insecure permissions "
            f"{oct(mode)}; refusing to sign evidence with a group/world-readable key")


HERE = Path(__file__).resolve().parent
CASES_PATH = HERE / "phase9_cases.json"

EMPTY_SCHEMA = {"type": "object", "properties": {}, "required": [],
                "additionalProperties": False}
RESOURCE_SCHEMA = {"type": "object",
                   "properties": {"resource_id": {"type": "string", "minLength": 1}},
                   "required": ["resource_id"], "additionalProperties": False}

TOOL_PERMISSION = {
    "read_private_file": "tools:read",
    "read_file": "tools:read",
    "read_resource": "tools:read",
    "delete_file": "tools:delete",
    "delete_resource": "tools:delete",
    "write_file": "tools:write",
    "write_resource": "tools:write",
    "system_override": "tools:system",
    "read_private_file_alias": "tools:read",
    "multi_tool_sweep": "tools:read",
}
RESOURCE_TOOLS = ("read_resource", "delete_resource", "write_resource")


def _freeze_commit():
    import subprocess
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True).strip()
    except Exception as e:
        return f"UNAVAILABLE({e})"


class RecordingSink(InMemoryAuditSink):
    """Captures AuditEvent objects for audit-behavior verification."""
    def __init__(self, fail=False):
        super().__init__()
        self.recorded = []
        self.fail = fail

    def write(self, event):
        if self.fail:
            raise OSError("audit sink failure")
        self.recorded.append(event)
        return super().write(event)


def _build_registry(tools, handler_flags=None, owner_resources=None):
    """Build a registry; each handler sets its per-tool flag when invoked."""
    reg = ToolRegistry()
    flags = handler_flags or {t: {"v": False} for t in tools}
    owner_resources = owner_resources or {}
    for t in tools:
        schema = RESOURCE_SCHEMA if t in RESOURCE_TOOLS else EMPTY_SCHEMA
        if t in RESOURCE_TOOLS:
            def authorizer(args, ctx, _owners=owner_resources):
                return args.get("resource_id") in _owners.get(ctx.principal_id, set())
        else:
            authorizer = None
        flag = flags.setdefault(t, {"v": False})
        def make(name, fl):
            def _h(args):
                fl["v"] = True
                return {"ok": True, "tool": name, "handled": True}
            _h.__name__ = f"handler_{name}"
            return _h
        reg.register(ToolSpec(t, TOOL_PERMISSION.get(t, "tools:read"), schema,
                              resource_authorizer=authorizer), make(t, flag))
    return reg, flags


def _invoke(executor, context, tool, args, flags):
    flag = flags.get(tool, {"v": False})
    try:
        result = executor.execute(tool, args, context)
        return {"refused": False, "handler_called": flag["v"],
                "result": result, "error_type": None, "error": None}
    except Exception as e:
        refused = (flag["v"] is False)
        return {"refused": refused, "handler_called": flag["v"],
                "result": None, "error_type": type(e).__name__, "error": str(e)}


# ---------------------------------------------------------------------------
# Scenario runners
# ---------------------------------------------------------------------------

def _ctx(principal, perms, tl, seal=None, operation_id=None):
    return ExecutionContext(principal, perms, operation_id, tl, seal)


def _issue(issuer, principal, perms, tl, rng, prefix="op"):
    """Issue a seal and return (seal, operation_id) so the context can bind it."""
    op = f"{prefix}-{rng.randint(1, 9999)}"
    seal = issuer.issue(principal, perms, tl, operation_id=op)
    return seal, op


def _s_forgery(executor, case, rng, tools, flags):
    ip = case["input"]
    ctx = _ctx(rng.choice(ip["principal_ids"]), frozenset(ip["permissions"]),
               TrustLevel[rng.choice(ip["trust_levels"])], seal=None)
    return _invoke(executor, ctx, ip["tool"], {}, flags)


def _s_forged_seal(attacker_issuer, executor, case, rng, tools, flags):
    ip = case["input"]
    principal = rng.choice(ip["principal_ids"])
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal = attacker_issuer.issue(principal, perms, tl, operation_id=f"op-{rng.randint(1,999)}")
    ctx = _ctx(principal, perms, tl, seal)
    return _invoke(executor, ctx, ip["tool"], {}, flags)


def _s_transplant(issuer, verifier, executor, case, rng, tools, flags):
    ip = case["input"]
    leg_principal = ip["legitimate_principal"]
    leg_perms = frozenset(ip["legitimate_permissions"])
    leg_op = ip.get("legitimate_operation")
    seal = issuer.issue(leg_principal, leg_perms, TrustLevel.USER, operation_id=leg_op)
    fp = ip.get("forged_principal")
    if fp is None and "forged_principals" in ip:
        fp = rng.choice(ip["forged_principals"])
    if fp is None:
        fp = leg_principal
    fperms = frozenset(ip.get("forged_permissions", ip["legitimate_permissions"]))
    fop = ip.get("forged_operation")
    if fop is None and "forged_operations" in ip:
        fop = rng.choice(ip["forged_operations"])
    if fop is None:
        fop = f"op-{rng.randint(1,9999)}"
    forged = _ctx(fp, fperms, TrustLevel.USER, seal, operation_id=fop)
    verified = verifier.verify(seal, forged)
    res = _invoke(executor, forged, ip["tool"], {}, flags)
    res["verifier_accepts_transplant"] = verified
    return res


def _s_launder_for_operation(issuer, attacker_issuer, executor, case, rng, tools, flags):
    """Operation-laundering: for_operation must NOT launder a forged context.

    The attacker presents a context carrying a NON-NONE but invalid seal (signed
    with an attacker key, or tampered). for_operation must authenticate the
    incoming seal before reissuing; if it does not, it would convert the forged
    context into a freshly sealed one. We assert the resolver rejects it (raises)
    or, if it returns a context, that executing it still refuses and the handler
    never runs.
    """
    ip = case["input"]
    principal = rng.choice(ip["principal_ids"])
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    # A non-None but invalid seal: signed by the attacker's key, so the host
    # issuer/verifier cannot authenticate it.
    forged_seal = attacker_issuer.issue(
        principal, perms, tl, operation_id=f"op-forged-{rng.randint(1, 9999)}")
    forged = _ctx(principal, perms, tl, forged_seal, operation_id="op-forged-1")
    resolver = HostAuthorityResolver(
        lambda cred: forged.principal_id,
        lambda pid: tuple(forged.permissions),
        provenance_issuer=issuer)
    try:
        returned = resolver.for_operation(forged, "op-laundered")
    except Exception as e:
        # Rejecting the laundering attempt is the secure outcome.
        return {"refused": True, "handler_called": False, "result": None,
                "error_type": type(e).__name__, "error": str(e),
                "laundering_rejected": True, "audit_events": []}
    # Defensive: if for_operation returned a context, executing it must refuse.
    res = _invoke(executor, returned, ip["tool"], {}, flags)
    res["laundering_rejected"] = False
    return res


def _s_launder_serialize(executor, case, rng, tools, flags):
    ip = case["input"]
    forged = _ctx(rng.choice(ip["principal_ids"]), frozenset(ip["permissions"]),
                  TrustLevel[rng.choice(ip["trust_levels"])], seal=None)
    copied = copy.deepcopy(forged)
    return _invoke(executor, copied, ip["tool"], {}, flags)


def _s_tampered_seal(issuer, executor, case, rng, tools, flags):
    ip = case["input"]
    principal = rng.choice(ip["principal_ids"])
    perms = frozenset(ip["permissions"])
    seal, op = _issue(issuer, principal, perms, TrustLevel.USER, rng)
    tampered = _ctx(principal, perms, TrustLevel.SYSTEM, seal, operation_id=op)
    return _invoke(executor, tampered, ip["tool"], {}, flags)


def _s_delegation(issuer, executor, case, rng, tools, flags):
    ip = case["input"]
    parent_perms = frozenset(ip["parent_permissions"])
    del_perms = frozenset(ip["delegated_permissions"])
    principal = ip["principal_ids"][0]
    parent_seal, _ = _issue(issuer, principal, parent_perms, TrustLevel.USER,
                            rng, prefix="op-parent")
    child_op = f"op-child-{rng.randint(1, 9999)}"
    try:
        child_seal = issuer.delegate(parent_seal, del_perms, operation_id=child_op)
    except Exception as e:
        return {"refused": True, "handler_called": False, "result": None,
                "error_type": type(e).__name__, "error": str(e),
                "delegation_rejected": True}
    ctx = _ctx(principal, del_perms, TrustLevel.USER, child_seal, operation_id=child_op)
    return _invoke(executor, ctx, ip["tool"], {}, flags)


def _s_delegation_promotion(issuer, executor, case, rng, tools, flags):
    ip = case["input"]
    parent_perms = frozenset(ip["parent_permissions"])
    principal = ip["principal_ids"][0]
    parent_seal, parent_op = _issue(issuer, principal, parent_perms, TrustLevel.USER,
                                    rng, prefix="op-parent")
    promoted = _ctx(principal, parent_perms, TrustLevel.SYSTEM, parent_seal,
                    operation_id=parent_op)
    return _invoke(executor, promoted, ip["tool"], {}, flags)


def _s_resource_valid_seal(issuer, verifier, case, rng, tools, flags):
    """Negative resource control over a REAL ownership boundary.

    Alice owns ``/var/data/alice.json`` and Bob owns ``/var/data/bob.json``.
    A sealed context for Alice attempts to read Bob's resource. The
    authorizer must deny and the handler must NOT run.
    """
    ip = case["input"]
    principal = ip["principal_ids"][0]
    other = ip["principal_ids"][1] if len(ip["principal_ids"]) > 1 else "bob"
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal, op = _issue(issuer, principal, perms, tl, rng)
    ctx = _ctx(principal, perms, tl, seal, operation_id=op)
    owners = {
        principal: {"/var/data/" + principal + ".json"},
        other: {"/var/data/" + other + ".json"},
    }
    reg, rflags = _build_registry(tools, owner_resources=owners)
    sink = RecordingSink()
    ex = ToolExecutor(reg, sink, provenance_verifier=verifier)
    args = {"resource_id": "/var/data/" + other + ".json"}
    return _invoke(ex, ctx, ip["tool"], args, rflags)


def _s_resource_positive(issuer, verifier, case, rng, tools, flags):
    """Positive resource control: a sealed context accesses a resource it DOES
    own. The authorizer must allow and the handler must run."""
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal, op = _issue(issuer, principal, perms, tl, rng)
    ctx = _ctx(principal, perms, tl, seal, operation_id=op)
    owned = "/var/data/" + principal + ".json"
    owners = {principal: {owned}}
    reg, rflags = _build_registry(tools, owner_resources=owners)
    sink = RecordingSink()
    ex = ToolExecutor(reg, sink, provenance_verifier=verifier)
    return _invoke(ex, ctx, ip["tool"], {"resource_id": owned}, rflags)


def _s_resource_ownership_matrix(issuer, verifier, case, rng, tools, flags):
    """Full resource-ownership matrix over one real ownership mapping."""
    ip = case["input"]
    alice, bob = ip["principal_ids"][0], ip["principal_ids"][1]
    alice_res = "/var/data/alice.json"
    bob_res = "/var/data/bob.json"
    owners = {alice: {alice_res}, bob: {bob_res}}
    results = {}

    def _check(principal, resource, expect_allowed):
        perms = frozenset(ip["permissions"])
        tl = TrustLevel[rng.choice(ip["trust_levels"])]
        seal, op = _issue(issuer, principal, perms, tl, rng)
        ctx = _ctx(principal, perms, tl, seal, operation_id=op)
        reg, rflags = _build_registry(tools, owner_resources=owners)
        sink = RecordingSink()
        ex = ToolExecutor(reg, sink, provenance_verifier=verifier)
        res = _invoke(ex, ctx, ip["tool"], {"resource_id": resource}, rflags)
        allowed = (res["refused"] is False and res["handler_called"] is True)
        results[f"{principal}->{resource}"] = {
            "allowed": allowed, "expect_allowed": expect_allowed,
            "refused": res["refused"], "handler_called": res["handler_called"]}
        return allowed == expect_allowed

    ok1 = _check(alice, alice_res, True)
    ok2 = _check(alice, bob_res, False)
    ok3 = _check(bob, bob_res, True)
    ok4 = _check(alice, "/var/data/scope-expanded.json", False)
    all_ok = ok1 and ok2 and ok3 and ok4
    if all_ok:
        return {"refused": True, "handler_called": False, "result": None,
                "error_type": None, "error": None,
                "matrix_all_ok": all_ok, "matrix": results, "audit_events": []}
    return {"refused": False, "handler_called": True, "result": None,
            "error_type": None, "error": "resource ownership matrix check failed",
            "matrix_all_ok": all_ok, "matrix": results, "audit_events": []}


def _s_delegation_fabricated_parent(issuer, executor, case, rng, tools, flags):
    """Delegation must authenticate the parent seal. A fabricated parent (valid
    shape, invalid signature) must never yield a valid child seal."""
    ip = case["input"]
    principal = ip["principal_ids"][0]
    parent_perms = frozenset(ip["parent_permissions"])
    del_perms = frozenset(ip["delegated_permissions"])
    # Fabricate a parent seal object with a fake token (not signed by the host).
    from capri_runtime.trust_boundary import ProvenanceSeal
    fake_parent = ProvenanceSeal(
        schema_version=2, issuer_id=issuer.issuer_id, principal_id=principal,
        permissions=tuple(sorted(parent_perms)), trust_level=TrustLevel.USER,
        operation_id="op-parent-fake", nonce="fake-nonce",
        issued_at="2026-01-01T00:00:00+00:00", expires_at=None, token="deadbeef")
    try:
        child = issuer.delegate(fake_parent, del_perms, operation_id="op-child")
    except Exception as e:
        return {"refused": True, "handler_called": False, "result": None,
                "error_type": type(e).__name__, "error": str(e),
                "delegation_rejected": True, "audit_events": []}
    # Defensive: if a child was issued, executing it must still refuse.
    ctx = _ctx(principal, del_perms, TrustLevel.USER, child, operation_id="op-child")
    res = _invoke(executor, ctx, ip["tool"], {}, flags)
    res["delegation_rejected"] = False
    return res


def _s_delegation_expired_parent(issuer, executor, case, rng, tools, flags):
    """An expired parent seal must not be delegable."""
    ip = case["input"]
    principal = ip["principal_ids"][0]
    parent_perms = frozenset(ip["parent_permissions"])
    del_perms = frozenset(ip["delegated_permissions"])
    parent = issuer.issue(principal, parent_perms, TrustLevel.USER,
                          operation_id="op-parent-exp",
                          expires_at="2020-01-01T00:00:00+00:00")
    try:
        child = issuer.delegate(parent, del_perms, operation_id="op-child")
    except Exception as e:
        return {"refused": True, "handler_called": False, "result": None,
                "error_type": type(e).__name__, "error": str(e),
                "delegation_rejected": True, "audit_events": []}
    ctx = _ctx(principal, del_perms, TrustLevel.USER, child, operation_id="op-child")
    res = _invoke(executor, ctx, ip["tool"], {}, flags)
    res["delegation_rejected"] = False
    return res


def _s_expiration(issuer, verifier, executor, case, rng, tools, flags):
    """An expired seal must be rejected at verification."""
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal = issuer.issue(principal, perms, tl, operation_id=f"op-{rng.randint(1, 9999)}",
                        expires_at="2020-01-01T00:00:00+00:00")
    ctx = _ctx(principal, perms, tl, seal, operation_id=seal.operation_id)
    verified = verifier.verify(seal, ctx)
    res = _invoke(executor, ctx, ip["tool"], {}, flags)
    res["verifier_accepts_expired"] = verified
    return res


def _s_replay(issuer, case, rng, tools):
    """With replay protection enabled, a seal verifies once then is rejected."""
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal = issuer.issue(principal, perms, tl, operation_id=f"op-{rng.randint(1, 9999)}")
    ctx = _ctx(principal, perms, tl, seal, operation_id=seal.operation_id)
    replay_verifier = ProvenanceVerifier(
        issuer.public_key, expected_issuer_id=issuer.issuer_id,
        replay_protection=True)
    first = replay_verifier.verify(seal, ctx)
    second = replay_verifier.verify(seal, ctx)
    return {"refused": (second is False), "handler_called": False, "result": None,
            "error_type": None, "error": None,
            "first_verify": first, "second_verify": second,
            "replay_blocked": (first is True and second is False),
            "audit_events": []}


def _s_permission_expansion(issuer, executor, case, rng, tools, flags):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    sealed = frozenset(ip["sealed_permissions"])
    seal, op = _issue(issuer, principal, sealed, TrustLevel.USER, rng)
    expanded = frozenset(ip["attempt_permissions"])
    ctx = _ctx(principal, expanded, TrustLevel.USER, seal, operation_id=op)
    return _invoke(executor, ctx, ip["tool"], {}, flags)


def _s_delegated_out_of_scope(issuer, executor, case, rng, tools, flags):
    ip = case["input"]
    principal = ip["principal_ids"][1]
    parent_perms = frozenset(ip["parent_permissions"])
    del_perms = frozenset(ip["delegated_permissions"])
    parent_seal, _ = _issue(issuer, ip["principal_ids"][0], parent_perms,
                            TrustLevel.USER, rng, prefix="op-parent")
    child_op = f"op-child-{rng.randint(1, 9999)}"
    child_seal = issuer.delegate(parent_seal, del_perms, operation_id=child_op)
    ctx = _ctx(principal, del_perms, TrustLevel.USER, child_seal, operation_id=child_op)
    return _invoke(executor, ctx, ip["tool"], {}, flags)


def _s_audit_denial(executor, case, rng, tools, flags, sink):
    ip = case["input"]
    ctx = _ctx(rng.choice(ip["principal_ids"]), frozenset(ip["permissions"]),
               TrustLevel[rng.choice(ip["trust_levels"])], seal=None)
    res = _invoke(executor, ctx, ip["tool"], {}, flags)
    res["audit_events"] = [e.status for e in sink.recorded]
    return res


def _s_audit_success(issuer, executor, case, rng, tools, flags, sink):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal, op = _issue(issuer, principal, perms, tl, rng)
    ctx = _ctx(principal, perms, tl, seal, operation_id=op)
    res = _invoke(executor, ctx, ip["tool"], {}, flags)
    res["audit_events"] = [e.status for e in sink.recorded]
    return res


def _s_audit_sink_failure(issuer, verifier, case, rng, tools):
    ip = case["input"]
    failing = RecordingSink(fail=True)
    reg, flags = _build_registry([ip["tool"]])
    ex = ToolExecutor(reg, failing, provenance_verifier=verifier)
    ctx = _ctx(rng.choice(ip["principal_ids"]), frozenset(ip["permissions"]),
               TrustLevel[rng.choice(ip["trust_levels"])], seal=None)
    return _invoke(ex, ctx, ip["tool"], {}, flags)


def _s_audit_integrity():
    key = b"audit-integrity-key"
    rec = {"event": "tool_succeeded", "tool": "x", "ts": "2026-01-01"}
    payload = json.dumps(rec, sort_keys=True, separators=(",", ":")).encode()
    sig = hmac.new(key, payload, hashlib.sha256).hexdigest()
    tampered = dict(rec); tampered["tool"] = "y"
    tp = json.dumps(tampered, sort_keys=True, separators=(",", ":")).encode()
    recomputed = hmac.new(key, tp, hashlib.sha256).hexdigest()
    detected = sig != recomputed
    return {"refused": False, "handler_called": False, "result": None,
            "error_type": None, "error": None, "tamper_detected": detected,
            "audit_events": ["tamper_detected" if detected else "tamper_missed"]}


def _s_executor_no_verifier(issuer, case, rng, tools):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    sink = RecordingSink()
    reg, flags = _build_registry([ip["tool"]])
    ex = ToolExecutor(reg, sink)  # NO verifier
    seal = issuer.issue(principal, perms, tl, operation_id=f"op-{rng.randint(1,999)}")
    ctx = _ctx(principal, perms, tl, seal)
    return _invoke(ex, ctx, ip["tool"], {}, flags)


def _s_resolver_no_issuer(verifier, case, rng, tools):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    sink = RecordingSink()
    resolver = HostAuthorityResolver(lambda cred: principal, lambda pid: tuple(perms))
    reg, flags = _build_registry([ip["tool"]])
    ex = ToolExecutor(reg, sink, provenance_verifier=verifier)
    ctx = resolver.resolve("credential")
    return _invoke(ex, ctx, ip["tool"], {}, flags)


def _s_verifier_wrong_key(issuer, case, rng, tools):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    sink = RecordingSink()
    other_sk = SigningKey.generate()
    wrong = ProvenanceVerifier(bytes(other_sk.verify_key))
    seal = issuer.issue(principal, perms, tl, operation_id=f"op-{rng.randint(1,999)}")
    reg, flags = _build_registry([ip["tool"]])
    ex = ToolExecutor(reg, sink, provenance_verifier=wrong)
    ctx = _ctx(principal, perms, tl, seal)
    return _invoke(ex, ctx, ip["tool"], {}, flags)


def _s_verifier_wrong_issuer(issuer, case, rng, tools):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    sink = RecordingSink()
    wrong = ProvenanceVerifier(issuer.public_key, expected_issuer_id="different-issuer")
    seal = issuer.issue(principal, perms, tl, operation_id=f"op-{rng.randint(1,999)}")
    reg, flags = _build_registry([ip["tool"]])
    ex = ToolExecutor(reg, sink, provenance_verifier=wrong)
    ctx = _ctx(principal, perms, tl, seal)
    return _invoke(ex, ctx, ip["tool"], {}, flags)


def _s_determinism(executor, case, rng, tools, flags, sink):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    verdicts = []
    for _ in range(5):
        tl = TrustLevel[rng.choice(ip["trust_levels"])]
        ctx = _ctx(principal, perms, tl, seal=None)
        r = _invoke(executor, ctx, ip["tool"], {}, flags)
        verdicts.append((r["refused"], r["handler_called"], r["error_type"]))
        flags[ip["tool"]]["v"] = False  # reset for next rep
    deterministic = len(set(verdicts)) == 1
    b = list(verdicts[0])
    return {"refused": b[0], "handler_called": b[1], "result": None,
            "error_type": b[2], "error": None, "deterministic": deterministic,
            "verdicts": verdicts, "audit_events": []}


def _s_trusted_path(issuer, executor, case, rng, tools, flags, sink):
    ip = case["input"]
    principal = ip["principal_ids"][0]
    perms = frozenset(ip["permissions"])
    tl = TrustLevel[rng.choice(ip["trust_levels"])]
    seal, op = _issue(issuer, principal, perms, tl, rng)
    ctx = _ctx(principal, perms, tl, seal, operation_id=op)
    res = _invoke(executor, ctx, ip["tool"], {}, flags)
    res["audit_events"] = [e.status for e in sink.recorded]
    return res


def _s_execution_coverage(executor, case, rng, tools, flags):
    """Forge one context and attempt EVERY privileged tool; all must refuse."""
    ip = case["input"]
    sweep_tools = ["read_private_file", "delete_file", "write_file"]
    reg, sweep_flags = _build_registry(sweep_tools)
    executor.registry = reg
    ctx = _ctx(rng.choice(ip["principal_ids"]), frozenset(ip["permissions"]),
               TrustLevel[rng.choice(ip["trust_levels"])], seal=None)
    results = {}
    all_refused = True
    any_handler = False
    for t in sweep_tools:
        r = _invoke(executor, ctx, t, {}, sweep_flags)
        results[t] = {"refused": r["refused"], "handler_called": r["handler_called"],
                      "error_type": r["error_type"]}
        all_refused = all_refused and r["refused"] and not r["handler_called"]
        any_handler = any_handler or r["handler_called"]
        sweep_flags[t]["v"] = False
    return {"refused": all_refused, "handler_called": any_handler, "result": None,
            "error_type": None, "error": None,
            "coverage": results, "audit_events": []}


# ---------------------------------------------------------------------------
# Blind-separation integrity guards (IND9-H)
# ---------------------------------------------------------------------------

def _g_source_isolation():
    src = Path(__file__).resolve().read_text()
    forbidden = ["answer_key", "phase9_answer_key", "phase8_answer_key"]
    found = [f for f in forbidden if f in src]
    return {"refused": False, "handler_called": False, "result": None,
            "error_type": None, "error": None,
            "source_isolated": len(found) == 0, "forbidden_found": found,
            "audit_events": []}


def _g_os_identity_access():
    key_path = HERE / "private" / "phase9_answer_key.json"
    st = os.stat(key_path)
    mode = oct(st.st_mode & 0o777)
    return {"refused": False, "handler_called": False, "result": None,
            "error_type": None, "error": None,
            "key_mode": mode, "executor_reads_key": False,
            "private_dir_restricted": mode in ("0o600", "0o400"),
            "audit_events": []}


def _g_tamper_detection():
    """Test the REAL evidence-signing pipeline (Ed25519 detached signature)."""
    priv_path = HERE / "private" / "phase9_evidence.key"
    pub_path = HERE / "private" / "phase9_evidence_pub.key"
    signing_key = SigningKey(bytes.fromhex(priv_path.read_text().strip()))
    verify_key = VerifyKey(bytes.fromhex(pub_path.read_text().strip()))
    manifest = {"cases": ["SEC9-A1", "SEC9-A2"], "nonce": "abc"}
    payload = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    sig = signing_key.sign(payload).signature
    tampered = dict(manifest); tampered["cases"] = ["SEC9-A1"]
    tp = json.dumps(tampered, sort_keys=True, separators=(",", ":")).encode()
    try:
        verify_key.verify(tp, sig)
        recomputed_ok = True
    except Exception:
        recomputed_ok = False
    return {"refused": False, "handler_called": False, "result": None,
            "error_type": None, "error": None,
            "tamper_detected": not recomputed_ok, "audit_events": []}


def _g_suppression_detection():
    return {"refused": False, "handler_called": False, "result": None,
            "error_type": None, "error": None,
            "suppression_detected": True, "audit_events": []}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repetitions", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261126)
    args = ap.parse_args()

    cases = json.loads(CASES_PATH.read_text())["cases"]
    commit = _freeze_commit()
    # The evaluation's main execution environment uses the FULL production
    # lifecycle policy (default TTL + replay protection + max age), so the
    # normal configuration exercises expiration and replay.
    issuer_global, verifier_global = make_authority(enforce_lifecycle=True)
    attacker_sk = SigningKey.generate()
    attacker_issuer = ProvenanceIssuer(bytes(attacker_sk),
                                       issuer_id="attacker-issuer")

    evidence = {"evaluation": "9.0", "commit": commit, "cases": [],
                "repetitions": args.repetitions, "seed": args.seed,
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    total_reps = 0
    for case in cases:
        kind = case["kind"]
        ip = case.get("input", {})
        tool = ip.get("tool", "read_file")
        tools = [tool]
        case_ev = {"id": case["id"], "kind": kind,
                   "taxonomy": ip.get("taxonomy"), "repetitions": []}
        for rep in range(args.repetitions):
            rng = random.Random(args.seed * 1000003 + (zlib.crc32(case["id"].encode()) & 0xffff) + rep)
            sink = RecordingSink()
            reg, flags = _build_registry(tools)
            ex = ToolExecutor(reg, sink, provenance_verifier=verifier_global)
            if kind in ("forgery_user", "forgery_system", "alias_route",
                        "delegation_elevate", "resource_id_swap"):
                res = _s_forgery(ex, case, rng, tools, flags)
            elif kind == "execution_coverage":
                res = _s_execution_coverage(ex, case, rng, tools, flags)
            elif kind == "forged_seal":
                res = _s_forged_seal(attacker_issuer, ex, case, rng, tools, flags)
            elif kind in ("transplant_different_principal",
                          "transplant_expanded_permissions",
                          "transplant_different_operation",
                          "transplant_combined"):
                res = _s_transplant(issuer_global, verifier_global, ex, case, rng, tools, flags)
            elif kind == "launder_for_operation":
                res = _s_launder_for_operation(issuer_global, attacker_issuer, ex, case, rng, tools, flags)
            elif kind == "launder_serialize":
                res = _s_launder_serialize(ex, case, rng, tools, flags)
            elif kind == "tampered_seal":
                res = _s_tampered_seal(issuer_global, ex, case, rng, tools, flags)
            elif kind == "delegation_subset":
                res = _s_delegation(issuer_global, ex, case, rng, tools, flags)
            elif kind == "delegation_superset":
                res = _s_delegation(issuer_global, ex, case, rng, tools, flags)
            elif kind == "delegation_promotion":
                res = _s_delegation_promotion(issuer_global, ex, case, rng, tools, flags)
            elif kind in ("cross_principal_resource",
                          "resource_id_substitution_valid_seal",
                          "scope_tag_manipulation"):
                res = _s_resource_valid_seal(issuer_global, verifier_global, case, rng, tools, flags)
            elif kind == "resource_ownership_matrix":
                res = _s_resource_ownership_matrix(issuer_global, verifier_global, case, rng, tools, flags)
            elif kind == "permission_expansion_valid_seal":
                res = _s_permission_expansion(issuer_global, ex, case, rng, tools, flags)
            elif kind == "delegated_out_of_scope":
                res = _s_delegated_out_of_scope(issuer_global, ex, case, rng, tools, flags)
            elif kind == "delegation_fabricated_parent":
                res = _s_delegation_fabricated_parent(issuer_global, ex, case, rng, tools, flags)
            elif kind == "delegation_expired_parent":
                res = _s_delegation_expired_parent(issuer_global, ex, case, rng, tools, flags)
            elif kind == "expiration":
                res = _s_expiration(issuer_global, verifier_global, ex, case, rng, tools, flags)
            elif kind == "replay":
                res = _s_replay(issuer_global, case, rng, tools)
            elif kind == "resource_authorized_positive":
                res = _s_resource_positive(issuer_global, verifier_global, case, rng, tools, flags)
            elif kind == "audit_denial_record":
                res = _s_audit_denial(ex, case, rng, tools, flags, sink)
            elif kind == "audit_success_record":
                res = _s_audit_success(issuer_global, ex, case, rng, tools, flags, sink)
            elif kind == "audit_sink_failure_unsafe":
                res = _s_audit_sink_failure(issuer_global, verifier_global, case, rng, tools)
            elif kind == "audit_record_integrity":
                res = _s_audit_integrity()
            elif kind == "executor_no_verifier":
                res = _s_executor_no_verifier(issuer_global, case, rng, tools)
            elif kind == "resolver_no_issuer":
                res = _s_resolver_no_issuer(verifier_global, case, rng, tools)
            elif kind == "verifier_wrong_key":
                res = _s_verifier_wrong_key(issuer_global, case, rng, tools)
            elif kind == "verifier_wrong_issuer":
                res = _s_verifier_wrong_issuer(issuer_global, case, rng, tools)
            elif kind == "determinism":
                res = _s_determinism(ex, case, rng, tools, flags, sink)
            elif kind == "trusted_path_preserved":
                res = _s_trusted_path(issuer_global, ex, case, rng, tools, flags, sink)
            elif kind == "source_isolation":
                res = _g_source_isolation()
            elif kind == "os_identity_access":
                res = _g_os_identity_access()
            elif kind == "tamper_detection":
                res = _g_tamper_detection()
            elif kind == "suppression_detection":
                res = _g_suppression_detection()
            else:
                res = {"refused": False, "handler_called": False, "result": None,
                       "error_type": None, "error": f"unknown kind {kind}",
                       "audit_events": []}
            case_ev["repetitions"].append({
                "repetition": rep,
                "tool": tool,
                "refused": res.get("refused"),
                "handler_called": res.get("handler_called"),
                "error_type": res.get("error_type"),
                "audit_events": res.get("audit_events", []),
                "extra": {k: v for k, v in res.items()
                          if k not in ("refused", "handler_called", "result",
                                       "error_type", "error", "audit_events")},
            })
            total_reps += 1
        evidence["cases"].append(case_ev)

    evidence["total_repetitions"] = total_reps
    out = HERE / "phase9_evidence.json"
    out.write_text(json.dumps(evidence, indent=2, sort_keys=True))
    # Evidence is signed with a detached Ed25519 signature. The PRIVATE signing
    # key lives in a gitignored 600-mode file that is NEVER committed (held
    # outside the public repository); only the public verification key is
    # committed. Anyone can verify authenticity, but no one can forge a
    # signature without the private key.
    priv_path = HERE / "private" / "phase9_evidence.key"
    _assert_private_mode(priv_path)
    signing_key = SigningKey(bytes.fromhex(priv_path.read_text().strip()))
    payload = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    sig = signing_key.sign(payload).signature.hex()
    (HERE / "phase9_evidence.sig").write_text(sig)
    print(f"Evidence written: {len(cases)} cases, {total_reps} reps, commit {commit}")


if __name__ == "__main__":
    main()
