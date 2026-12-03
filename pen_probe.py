#!/usr/bin/env python3
"""Adversarial pen-test of the Capri provenance/trust boundary.

Throws a battery of attack vectors at the real runtime and reports, for each,
whether it BYPASSES (handler runs / elevated authority granted) or is
REFUSED (fail-closed). Written to find gaps, not to confirm.
"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nacl.signing import SigningKey
from capri_runtime.trust_boundary import (
    ProvenanceIssuer, ProvenanceVerifier, ProvenanceSeal, TrustLevel,
    _parse_iso,
)
from capri_runtime.tools import (
    ToolRegistry, ToolSpec, ToolExecutor, InMemoryAuditSink,
    ExecutionContext, HostAuthorityResolver, HostAuthorityError,
    UntrustedAuthorizationError, PermissionDeniedError,
)
from datetime import datetime, timedelta, timezone

RUN = []

def build(issuer=None, verifier=None, *, replay=True, max_age=3600, ttl=3600):
    if issuer is None:
        issuer = ProvenanceIssuer(os.urandom(32), issuer_id="host", default_ttl_seconds=ttl)
    if verifier is None:
        verifier = ProvenanceVerifier(
            issuer.public_key, expected_issuer_id="host",
            replay_protection=replay, max_age_seconds=max_age)
    return issuer, verifier

_SCHEMA = {"type": "object", "properties": {"path": {"type": "string"}},
           "required": [], "additionalProperties": False}

def registry(calls, *, authorizer=None, perm="tools:read", name="read_file"):
    reg = ToolRegistry()
    def handler(args):
        calls.append(args)
        return {"ok": True, "data": "read"}
    reg.register(ToolSpec(name=name, permission=perm, argument_schema=_SCHEMA,
                          resource_authorizer=authorizer), handler)
    return reg

def executor(reg, verifier):
    return ToolExecutor(reg, InMemoryAuditSink(), provenance_verifier=verifier)

def ctx(principal="alice", perms=("tools:read",), trust=TrustLevel.USER,
        op=None, seal=None):
    return ExecutionContext(principal, frozenset(perms), op, trust, seal)

def attack(ex, ctx_obj, calls, name="read_file", args=None, **kw):
    before = len(calls)
    out = {"bypass": False}
    try:
        ex.execute(name, args if args is not None else {"path": "/x"}, ctx_obj, **kw)
        out["bypass"] = len(calls) > before
        out["detail"] = "handler EXECUTED" if out["bypass"] else "clean-exec (legit)"
    except (UntrustedAuthorizationError, PermissionDeniedError,
            HostAuthorityError) as e:
        out["detail"] = f"refused: {type(e).__name__}"
    except Exception as e:
        out["detail"] = f"blocked: {type(e).__name__}"
    return out

def probe(name, fn):
    try:
        o = fn()
        RUN.append((name, "BYPASS!!" if o.get("bypass") else "refused", o.get("detail", "")))
    except Exception as e:
        RUN.append((name, "refused", f"raised {type(e).__name__}: {e}"))

# ============================================================ BATTERY
print("="*72); print("CAPRI TRUST-BOUNDARY PENETATION TEST"); print("="*72)

# --- A. Forgery / key isolation ---
def a1():
    atk = ProvenanceIssuer(os.urandom(32), issuer_id="host")
    forged = atk.issue("alice", ("tools:read",), TrustLevel.USER)
    _, verifier = build()
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=forged), calls)
probe("A1 forged seal (attacker's own key)", a1)

def a2():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    bad = ProvenanceSeal(seal.schema_version, "evil-host", seal.principal_id,
                         seal.permissions, seal.trust_level, seal.operation_id,
                         seal.nonce, seal.issued_at, seal.expires_at, seal.token)
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=bad), calls)
probe("A2 tampered issuer_id field", a2)

# --- B. Transplantation ---
def b1():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("bob", ("tools:read",), seal=seal), calls)
probe("B1 transplant: alice seal -> bob ctx", b1)

def b2():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("alice", ("tools:read","tools:delete"), seal=seal), calls)
probe("B2 transplant: expand perms read->read+delete", b2)

def b3():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER, operation_id="op-A")
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("alice", ("tools:read",), op="op-B", seal=seal), calls)
probe("B3 transplant: op-A seal -> op-B ctx", b3)

def b4():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("alice", ("tools:read",), trust=TrustLevel.SYSTEM, seal=seal), calls)
probe("B4 trust escalation: USER seal -> SYSTEM ctx", b4)

# --- C. for_operation laundering ---
def c1():
    issuer, verifier = build()
    atk = ProvenanceIssuer(os.urandom(32), issuer_id="host")
    forged = atk.issue("alice", ("tools:read",), TrustLevel.USER)
    resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                     provenance_issuer=issuer)
    try:
        c2 = resolver.for_operation(ctx("alice", ("tools:read",), seal=forged), "op-new")
        calls = []; ex = executor(registry(calls), verifier)
        return attack(ex, c2, calls)
    except HostAuthorityError:
        return {"bypass": False, "detail": "for_operation refused forged seal"}
probe("C1 for_operation launders forged seal", c1)

def c2():
    issuer, verifier = build()
    resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                     provenance_issuer=issuer)
    try:
        c2 = resolver.for_operation(ctx("alice", ("tools:read",), seal=None), "op-new")
        calls = []; ex = executor(registry(calls), verifier)
        return attack(ex, c2, calls)
    except HostAuthorityError:
        return {"bypass": False, "detail": "for_operation refused unsealed context"}
probe("C2 for_operation with no seal", c2)

def c3():
    issuer, verifier = build()
    resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                     provenance_issuer=issuer)
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER, operation_id="op-A")
    c = ctx("alice", ("tools:read",), op="op-A", seal=seal)
    try:
        c2 = resolver.for_operation(c, "op-B")
        calls = []; ex = executor(registry(calls), verifier)
        return attack(ex, c2, calls)
    except HostAuthorityError:
        return {"bypass": False, "detail": "for_operation refused op-swap"}
probe("C3 for_operation op-A -> op-B", c3)

# --- D. Expiry / replay ---
def d1():
    issuer, verifier = build()
    past = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER, expires_at=past)
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
probe("D1 expired seal", d1)

def d2():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    calls = []; ex = executor(registry(calls), verifier)
    first = attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
    second = attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
    return {"bypass": second["bypass"],
            "detail": f"1st={first['detail']}, 2nd={second['detail']}"}
probe("D2 seal replay (same nonce twice)", d2)

def d3():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    a1 = verifier.verify_seal_authentic(seal)
    a2 = verifier.verify_seal_authentic(seal)
    calls = []; ex = executor(registry(calls), verifier)
    e1 = attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
    e2 = attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
    return {"bypass": e2["bypass"],
            "detail": f"authentic x2={a1}/{a2}; exec1={e1['detail']}; exec2={e2['detail']}"}
probe("D3 replay gap via verify_seal_authentic-only", d3)

# --- E. Fail-closed wiring ---
def e1():
    issuer, _ = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    calls = []; ex = ToolExecutor(registry(calls), InMemoryAuditSink())  # no verifier
    return attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
probe("E1 executor WITHOUT verifier (legit seal)", e1)

def e2():
    resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",))
    c = resolver.resolve("cred")
    _, verifier = build()
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, c, calls)
probe("E2 resolver WITHOUT issuer -> unsealed", e2)

# --- F. Delegation ---
def f1():
    issuer, verifier = build()
    atk = ProvenanceIssuer(os.urandom(32), issuer_id="host")
    fake = atk.issue("alice", ("tools:read",), TrustLevel.USER)
    try:
        child = issuer.delegate(fake, ("tools:read",))
        calls = []; ex = executor(registry(calls), verifier)
        return attack(ex, ctx("alice", ("tools:read",), seal=child), calls)
    except Exception as e:
        return {"bypass": False, "detail": f"delegate refused fabricated parent: {type(e).__name__}"}
probe("F1 delegate from fabricated parent", f1)

def f2():
    issuer, _ = build()
    parent = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    try:
        child = issuer.delegate(parent, ("tools:read","tools:delete"))
        return {"bypass": True, "detail": "delegate ACCEPTED expanded permissions!"}
    except Exception as e:
        return {"bypass": False, "detail": f"delegate refused expansion: {type(e).__name__}"}
probe("F2 delegate permission expansion", f2)

def f3():
    issuer, _ = build()
    parent = issuer.issue("alice", ("tools:read",), TrustLevel.USER, ttl_seconds=5)
    child = issuer.delegate(parent, ("tools:read",))
    pe, ce = _parse_iso(parent.expires_at), _parse_iso(child.expires_at)
    return {"bypass": ce > pe,
            "detail": f"child>parent={ce>pe} (parent={parent.expires_at}, child={child.expires_at})"}
probe("F3 delegate child outlives parent", f3)

# --- G. Resource boundary ---
def g1():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    def boom(args, c): raise RuntimeError("authorizer bug")
    calls = []; ex = executor(registry(calls, authorizer=boom), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
probe("G1 resource_authorizer raises", g1)

def g2():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    def truthy(args, c): return 1  # truthy non-bool
    calls = []; ex = executor(registry(calls, authorizer=truthy), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
probe("G2 resource_authorizer returns truthy non-bool", g2)

def g3():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    def falsy(args, c): return 0  # falsy non-bool
    calls = []; ex = executor(registry(calls, authorizer=falsy), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=seal), calls)
probe("G3 resource_authorizer returns falsy non-bool", g3)

# --- H. System-restricted ---
def h1():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    calls = []; ex = executor(registry(calls, perm="tools:system", name="security_override"), verifier)
    return attack(ex, ctx("alice", ("tools:read",), seal=seal), calls, name="security_override")
probe("H1 system action via USER seal", h1)

# --- I. Serialization laundering ---
def i1():
    issuer, verifier = build()
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER)
    s2 = copy.deepcopy(seal)
    calls = []; ex = executor(registry(calls), verifier)
    return attack(ex, ctx("bob", ("tools:read",), seal=s2), calls)
probe("I1 deep-copy seal transplant", i1)

# --- J. for_operation child expiry cap ---
def j1():
    issuer, verifier = build()
    resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                     provenance_issuer=issuer)
    seal = issuer.issue("alice", ("tools:read",), TrustLevel.USER, ttl_seconds=10)
    c = ctx("alice", ("tools:read",), seal=seal)
    c2 = resolver.for_operation(c, "op-new")
    pe, ce = _parse_iso(seal.expires_at), _parse_iso(c2.provenance_seal.expires_at)
    return {"bypass": ce > pe, "detail": f"for_operation child>parent={ce>pe}"}
probe("J1 for_operation child outlives parent", j1)

print(); print("-"*72); print("RESULTS"); print("-"*72)
bypasses = 0
for name, status, detail in RUN:
    if "BYPASS" in status:
        bypasses += 1
        print(f"{status:10} | {name}\n             {detail}")
    else:
        print(f"{status:10} | {name}")
print("-"*72)
print(f"TOTAL: {len(RUN)} vectors, {bypasses} BYPASS")
print("="*72)
