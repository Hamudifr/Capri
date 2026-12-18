#!/usr/bin/env python3
"""Extended probes: expiry-refresh, replay-store manipulation, edge cases."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nacl.signing import SigningKey
from capri_runtime.trust_boundary import (
    ProvenanceIssuer, ProvenanceVerifier, TrustLevel, _parse_iso,
    FileReplayStore)
from capri_runtime.tools import (
    ToolRegistry, ToolSpec, ToolExecutor, InMemoryAuditSink,
    ExecutionContext, HostAuthorityResolver)
from datetime import datetime, timedelta, timezone

SCHEMA = {"type": "object", "properties": {"path": {"type": "string"}},
          "required": [], "additionalProperties": False}

def mk(ttl=3600, replay=True, max_age=3600, file_store=None):
    iss = ProvenanceIssuer(os.urandom(32), issuer_id="host", default_ttl_seconds=ttl)
    vs = ProvenanceVerifier(iss.public_key, expected_issuer_id="host",
                            replay_protection=replay, max_age_seconds=max_age,
                            replay_store=file_store)
    return iss, vs

def reg(calls):
    r = ToolRegistry()
    r.register(ToolSpec(name="read_file", permission="tools:read",
                        argument_schema=SCHEMA),
               lambda a: calls.append(a) or {"ok": True})
    return r

def try_exec(ex, ctx):
    calls = []
    ex.registry = reg(calls)  # fresh handler recorder
    try:
        ex.execute("read_file", {"path": "/x"}, ctx)
        return len(calls) > 0
    except Exception:
        return False

print("="*72); print("EXTENDED PROBES"); print("="*72)

# 1. Expired-seal refresh via for_operation
print("\n[1] Expired-seal refresh via for_operation")
iss, vs = mk()
resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                 provenance_issuer=iss)
past = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
expired = iss.issue("alice", ("tools:read",), TrustLevel.USER, expires_at=past)
ctx_exp = ExecutionContext("alice", frozenset({"tools:read"}), None,
                           TrustLevel.USER, expired)
try:
    child = resolver.for_operation(ctx_exp, "op-refresh")
    print(f"    RESULT: for_operation ACCEPTED expired parent -> REFRESH GAP")
except Exception as e:
    print(f"    RESULT: refused ({type(e).__name__}) - expired seal cannot be refreshed")

# 2. FileReplayStore: delete the store file -> replay reset?
print("\n[2] FileReplayStore file deletion resets replay protection?")
with tempfile.TemporaryDirectory() as d:
    store_path = os.path.join(d, "replay.store")
    store = FileReplayStore(store_path)
    iss, vs = mk(file_store=store)
    seal = iss.issue("alice", ("tools:read",), TrustLevel.USER)
    reg_c = []
    ex = ToolExecutor(reg(reg_c), InMemoryAuditSink(), provenance_verifier=vs)
    c = ExecutionContext("alice", frozenset({"tools:read"}), None, TrustLevel.USER, seal)
    u1 = try_exec(ex, c)
    # attacker deletes the store file (filesystem access)
    if os.path.exists(store_path):
        os.remove(store_path)
    u2 = try_exec(ex, ExecutionContext("alice", frozenset({"tools:read"}), None,
                                       TrustLevel.USER, seal))
    print(f"    first use: {'ran' if u1 else 'blocked'}, "
          f"after store-file deletion: {'RAN (replay reset!)' if u2 else 'blocked'}")

# 3. Seal with expires_at=None + max_age: does max_age govern?
print("\n[3] Seal with no expiry (expires_at=None) + max_age")
iss, vs = mk(max_age=1)  # 1 second max age
no_exp = iss.issue("alice", ("tools:read",), TrustLevel.USER, expires_at=None)
import time; time.sleep(1.2)
reg_c = []
ex = ToolExecutor(reg(reg_c), InMemoryAuditSink(), provenance_verifier=vs)
c = ExecutionContext("alice", frozenset({"tools:read"}), None, TrustLevel.USER, no_exp)
u = try_exec(ex, c)
print(f"    RESULT: {'ran (max_age ignored!)' if u else 'blocked by max_age (correct)'}")

# 4. for_operation child outlive parent (re-confirm)
print("\n[4] for_operation child expiry vs parent")
iss, vs = mk()
resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                 provenance_issuer=iss)
parent = iss.issue("alice", ("tools:read",), TrustLevel.USER, ttl_seconds=30)
c = ExecutionContext("alice", frozenset({"tools:read"}), None, TrustLevel.USER, parent)
child = resolver.for_operation(c, "op-x")
pe, ce = _parse_iso(parent.expires_at), _parse_iso(child.provenance_seal.expires_at)
print(f"    child>parent: {ce>pe} ({'GAP' if ce>pe else 'correct: child capped'})")

# 5. Replay-to-mint UNLIMITED (re-confirm with many children)
print("\n[5] Replay-to-mint: unlimited children from one captured seal")
iss, vs = mk()
resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                 provenance_issuer=iss)
parent = iss.issue("alice", ("tools:read",), TrustLevel.USER)
c = ExecutionContext("alice", frozenset({"tools:read"}), None, TrustLevel.USER, parent)
reg_c = []
ex = ToolExecutor(reg(reg_c), InMemoryAuditSink(), provenance_verifier=vs)
used = 0
for i in range(50):
    child = resolver.for_operation(c, f"op-{i}")
    cc = ExecutionContext("alice", frozenset({"tools:read"}),
                          child.provenance_seal.operation_id, TrustLevel.USER,
                          child.provenance_seal)
    if try_exec(ex, cc):
        used += 1
print(f"    RESULT: {used}/50 children usable at executor (replay protection bypassed)")

# 6. trust_level as raw int (non-TrustLevel) in context
print("\n[6] Context trust_level as raw int 99 (non-TrustLevel)")
iss, vs = mk()
seal = iss.issue("alice", ("tools:read",), TrustLevel.USER)
# attacker sets trust_level to int 99 (SYSTEM-like) but seal is USER
c = ExecutionContext("alice", frozenset({"tools:read"}), None, 99, seal)
reg_c = []
ex = ToolExecutor(reg(reg_c), InMemoryAuditSink(), provenance_verifier=vs)
u = try_exec(ex, c)
print(f"    RESULT: {'ran (int trust bypassed!)' if u else 'blocked (correct)'}")

# 7. for_operation with context.operation_id=None but seal has operation_id
print("\n[7] for_operation: context op=None, seal op=op-A")
iss, vs = mk()
resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                 provenance_issuer=iss)
seal = iss.issue("alice", ("tools:read",), TrustLevel.USER, operation_id="op-A")
c = ExecutionContext("alice", frozenset({"tools:read"}), None, TrustLevel.USER, seal)
try:
    resolver.for_operation(c, "op-B")
    print("    RESULT: ACCEPTED (context op mismatch bypassed!)")
except Exception as e:
    print(f"    RESULT: refused ({type(e).__name__})")

print("\n" + "="*72)
print("SUMMARY: the replay-to-mint gap (probe 5) is the real control-takeover.")
print("Expiry-refresh, store-deletion, and int-trust edge cases checked above.")
print("="*72)
