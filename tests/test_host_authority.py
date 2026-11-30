import itertools
import unittest

from capri_runtime.tools import (
    ExecutionContext,
    HostAuthorityError,
    HostAuthorityResolver,
    InMemoryAuditSink,
    PermissionDeniedError,
    ToolExecutor,
    ToolRegistry,
    ToolSpec,
)

from capri_runtime.testing import make_establisher
from capri_runtime.trust_boundary import TrustLevel

_ESTABLISHER = make_establisher()



SCHEMA = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}


class HostAuthorityResolverTests(unittest.TestCase):
    def test_permissions_come_from_authenticated_principal_not_request_fields(self):
        registry = ToolRegistry()
        calls = []
        registry.register(ToolSpec("read_private", "private:read", SCHEMA), lambda args: calls.append(True) or {"ok": True})
        executor = ToolExecutor(registry, InMemoryAuditSink(), provenance_establisher=_ESTABLISHER)
        seen_principals = []

        def authenticate(credential):
            return {"valid-session-token": "alice", "bob-session-token": "bob"}.get(credential)

        def permissions_for(principal_id):
            seen_principals.append(principal_id)
            return {"alice": ("private:read",), "bob": ()}[principal_id]

        resolver = HostAuthorityResolver(authenticate, permissions_for, provenance_establisher=_ESTABLISHER)
        alice = resolver.resolve("valid-session-token")
        self.assertEqual(alice, ExecutionContext("alice", frozenset({"private:read"}), provenance_seal=_ESTABLISHER.establish(TrustLevel.USER)))
        self.assertEqual(executor.execute("read_private", {}, alice), {"ok": True})

        bob = resolver.resolve("bob-session-token")
        with self.assertRaises(PermissionDeniedError):
            executor.execute("read_private", {}, bob)
        self.assertEqual(calls, [True])
        self.assertEqual(seen_principals, ["alice", "bob"])

    def test_authentication_and_policy_failures_fail_closed_without_leaking_details(self):
        resolver = HostAuthorityResolver(
            lambda credential: (_ for _ in ()).throw(RuntimeError("credential secret")),
            lambda principal: ("admin:*",),provenance_establisher=_ESTABLISHER
        )
        with self.assertRaises(HostAuthorityError) as raised:
            resolver.resolve("credential secret")
        self.assertNotIn("credential secret", str(raised.exception))

        resolver = HostAuthorityResolver(lambda credential: "alice", lambda principal: "admin:all", provenance_establisher=_ESTABLISHER)
        with self.assertRaises(HostAuthorityError):
            resolver.resolve("opaque")

        resolver = HostAuthorityResolver(lambda credential: None, lambda principal: ("admin:all",), provenance_establisher=_ESTABLISHER)
        with self.assertRaises(HostAuthorityError):
            resolver.resolve("invalid")

    def test_operation_binding_is_host_scoped(self):
        resolver = HostAuthorityResolver(
            lambda credential: "alice",
            lambda principal: ("records:delete",),provenance_establisher=_ESTABLISHER
        )
        context = resolver.resolve("opaque-host-credential", operation_id="op-1")
        self.assertEqual(context.operation_id, "op-1")
        self.assertEqual(context.principal_id, "alice")

        with self.assertRaises(HostAuthorityError):
            resolver.for_operation(
                ExecutionContext("alice", frozenset({"records:delete"}), operation_id="op-2", provenance_seal=_ESTABLISHER.establish(TrustLevel.USER)),
                "op-1",
            )

    def test_unbounded_permission_iterables_are_consumed_only_to_limit(self):
        resolver = HostAuthorityResolver(
            lambda credential: "alice",
            lambda principal: itertools.repeat("records:read"),provenance_establisher=_ESTABLISHER
        )
        with self.assertRaises(HostAuthorityError):
            resolver.resolve("opaque")

    def test_callback_construction_is_trusted_host_configuration(self):
        with self.assertRaises(HostAuthorityError):
            HostAuthorityResolver("authenticate", lambda principal: (), provenance_establisher=_ESTABLISHER)
        with self.assertRaises(HostAuthorityError):
            HostAuthorityResolver(lambda credential: "alice", "permissions", provenance_establisher=_ESTABLISHER)


if __name__ == "__main__":
    unittest.main()
