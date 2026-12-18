#!/usr/bin/env python3
"""Deep probe: can a single captured seal be REPLAYED to mint unlimited
valid child seals via for_operation() / delegate()?

The issuer's internal verifier (used by for_operation and delegate) is built
with replay_protection=False. If it never consumes the parent nonce, a captured
seal could be replayed to mint many distinct, individually-valid child seals.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capri_runtime.trust_boundary import (
    ProvenanceIssuer, ProvenanceVerifier, TrustLevel, _parse_iso)
from capri_runtime.tools import (
    ToolRegistry, ToolSpec, ToolExecutor, InMemoryAuditSink,
    ExecutionContext, HostAuthorityResolver)
from datetime import datetime, timedelta, timezone

print("="*72)
print("REPLAY-TO-MINT PROBE: one captured seal -> N child seals")
print("="*72)

issuer = ProvenanceIssuer(os.urandom(32), issuer_id="host", default_ttl_seconds=3600)
verifier = ProvenanceVerifier(issuer.public_key, expected_issuer_id="host",
                              replay_protection=True, max_age_seconds=3600)

# 1. Capture one legitimate seal for alice (as if leaked/intercepted).
parent = issuer.issue("alice", ("tools:read",), TrustLevel.USER, ttl_seconds=3600)
print(f"\ncaptured parent seal: principal={parent.principal_id} nonce={parent.nonce[:16]}... "
      f"expires={parent.expires_at}")

# 2. Check the internal verifier used by for_operation/delegate:
print(f"issuer internal verifier replay_protection_enabled = "
      f"{issuer._verifier.replay_protection_enabled}")

# --- for_operation path ---
resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("tools:read",),
                                 provenance_issuer=issuer)
ctx_parent = ExecutionContext("alice", frozenset({"tools:read"}), None,
                              TrustLevel.USER, parent)

children_forop = []
for i in range(5):
    c = resolver.for_operation(ctx_parent, f"op-mint-{i}")
    children_forop.append(c.provenance_seal)

print(f"\nfor_operation: minted {len(children_forop)} child seals from ONE captured parent")
for c in children_forop:
    print(f"  child nonce={c.nonce[:16]}... op={c.operation_id}")

# Are these children individually usable at the executor (replay ON)?
reg = ToolRegistry()
calls = []
_SCHEMA = {"type": "object", "properties": {"path": {"type": "string"}},
           "required": [], "additionalProperties": False}
reg.register(ToolSpec(name="read_file", permission="tools:read",
                      argument_schema=_SCHEMA),
             lambda a: calls.append(a) or {"ok": True})
ex = ToolExecutor(reg, InMemoryAuditSink(), provenance_verifier=verifier)

usable = 0
for c in children_forop:
    ctx_child = ExecutionContext("alice", frozenset({"tools:read"}),
                                 c.operation_id, TrustLevel.USER, c)
    try:
        ex.execute("read_file", {"path": "/x"}, ctx_child)
        usable += 1
    except Exception as e:
        print(f"  child {c.operation_id} blocked: {type(e).__name__}")
print(f"for_operation children USABLE at executor: {usable}/{len(children_forop)}")

# --- delegate path ---
children_delegate = []
for i in range(5):
    child = issuer.delegate(parent, ("tools:read",))
    children_delegate.append(child)
print(f"\ndelegate: minted {len(children_delegate)} child seals from ONE captured parent")
for c in children_delegate:
    print(f"  child nonce={c.nonce[:16]}... expires={c.expires_at}")

usable_d = 0
for c in children_delegate:
    ctx_child = ExecutionContext("alice", frozenset({"tools:read"}),
                                 c.operation_id, TrustLevel.USER, c)
    try:
        ex.execute("read_file", {"path": "/x"}, ctx_child)
        usable_d += 1
    except Exception as e:
        print(f"  delegate child blocked: {type(e).__name__}")
print(f"delegate children USABLE at executor: {usable_d}/{len(children_delegate)}")

# 3. Did the parent nonce ever get consumed?
print(f"\nparent nonce consumed by internal verifier? "
      f"(replay store has {len(issuer._verifier._replay_store._consumed)} entries)")

gap = (usable + usable_d) > 1
print("\n" + "="*72)
if gap:
    print("FINDING: CAPTURED SEAL CAN BE REPLAYED TO MINT UNLIMITED VALID CHILD SEALS")
    print("  - for_operation()/delegate() verify the parent with an internal verifier")
    print("    that has replay_protection=False, so the parent nonce is NEVER consumed.")
    print("  - Each call mints a fresh child (new nonce), individually valid at the executor.")
    print("  - Condition: caller must be able to invoke for_operation/delegate with a")
    print("    captured seal. Not exploitable if those are host-internal only.")
else:
    print("NO GAP: parent nonce is consumed / children are not minted in bulk.")
print("="*72)
