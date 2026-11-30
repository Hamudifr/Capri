import unittest

from capri_runtime.host import HostToolGateway
from capri_runtime.tool_bridge import ToolCallRequest, ToolExecutionBridge
from capri_runtime.tools import (
    ExecutionContext,
    HostAuthorityError,
    HostAuthorityResolver,
    InMemoryAuditSink,
    ToolExecutor,
    ToolRegistry,
    ToolSpec,
    validate_provenance_configuration,
)
from capri_runtime.trust_boundary import ProvenanceIssuer, ProvenanceVerifier
from nacl.signing import SigningKey

from capri_runtime.testing import make_authority
from capri_runtime.trust_boundary import TrustLevel

_ISSUER, _VERIFIER = make_authority(enforce_lifecycle=True)



SCHEMA = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}


class HostToolGatewayTests(unittest.TestCase):
    def setUp(self):
        registry = ToolRegistry()
        self.calls = []
        registry.register(
            ToolSpec("public_read", "records:read", SCHEMA),
            lambda args: self.calls.append("public") or {"value": "public"},
        )
        registry.register(
            ToolSpec("admin_delete", "records:delete", SCHEMA),
            lambda args: self.calls.append("delete") or {"deleted": True},
        )
        bridge = ToolExecutionBridge(ToolExecutor(registry, InMemoryAuditSink(), provenance_verifier=_VERIFIER))
        self.authority = HostAuthorityResolver(
            lambda credential: {
                "alice-token": "alice",
                "admin-token": "admin",
            }.get(credential),
            lambda principal: {
                "alice": ("records:read",),
                "admin": ("records:read", "records:delete"),
            }[principal],provenance_issuer=_ISSUER
        )
        self.gateway = HostToolGateway(self.authority, bridge)

    def test_tool_discovery_and_execution_resolve_authority_internally(self):
        self.assertEqual(
            [item.name for item in self.gateway.available_tools("alice-token")],
            ["public_read"],
        )
        self.assertEqual(
            [item.name for item in self.gateway.available_tools("admin-token")],
            ["admin_delete", "public_read"],
        )
        result = self.gateway.execute_batch(
            "alice-token",
            [ToolCallRequest("call-1", "public_read", {})],
        )
        self.assertEqual(result[0].status, "succeeded")
        self.assertEqual(self.calls, ["public"])

    def test_untrusted_request_cannot_supply_execution_context(self):
        forged = ExecutionContext("admin", frozenset({"records:delete"}), provenance_seal=_ISSUER.issue("admin", frozenset({"records:delete"}), TrustLevel.USER))
        with self.assertRaises(HostAuthorityError):
            self.gateway.available_tools(forged)
        with self.assertRaises(HostAuthorityError):
            self.gateway.execute_batch(
                forged,
                [ToolCallRequest("call-1", "admin_delete", {})],
            )
        self.assertEqual(self.calls, [])

    def test_lower_privilege_caller_cannot_execute_admin_tool(self):
        result = self.gateway.execute_batch(
            "alice-token",
            [ToolCallRequest("call-1", "admin_delete", {})],
        )
        self.assertEqual(result[0].status, "permission_denied")
        self.assertEqual(self.calls, [])

    def test_gateway_binds_host_generated_operation_id(self):
        registry = ToolRegistry()
        registry.register(
            ToolSpec(
                "operation_bound",
                "records:read",
                SCHEMA,
                resource_authorizer=lambda args, context: (
                    context.operation_id == "trusted-op-1"
                ),
            ),
            lambda args: {"ok": True},
        )
        bridge = ToolExecutionBridge(
            ToolExecutor(registry, InMemoryAuditSink(), provenance_verifier=_VERIFIER)
        )
        gateway = HostToolGateway(self.authority, bridge)

        allowed = gateway.execute_batch(
            "alice-token",
            [ToolCallRequest("call-1", "operation_bound", {})],
            operation_id="trusted-op-1",
        )
        self.assertEqual(allowed[0].status, "succeeded")

        denied = gateway.execute_batch(
            "alice-token",
            [ToolCallRequest("call-2", "operation_bound", {})],
            operation_id="different-op",
        )
        self.assertEqual(denied[0].status, "permission_denied")

    def test_gateway_requires_trusted_dependencies(self):
        with self.assertRaises(HostAuthorityError):
            HostToolGateway("resolver", self.gateway._bridge)
        with self.assertRaises(HostAuthorityError):
            HostToolGateway(self.authority, "bridge")



class ProvenanceConfigurationInvariantTests(unittest.TestCase):
    """PRIORITY 6: startup invariant refuses inconsistent provenance config."""

    def _resolver(self, issuer):
        return HostAuthorityResolver(
            lambda credential: "alice",
            lambda principal: ("records:read",),
            provenance_issuer=issuer,
        )

    def _executor(self, verifier):
        reg = ToolRegistry()
        reg.register(ToolSpec("t", "records:read", SCHEMA), lambda args: {"ok": True})
        return ToolExecutor(reg, InMemoryAuditSink(), provenance_verifier=verifier)

    def _wrong_verifier(self):
        # A verifier holding a DIFFERENT public key (a different trust root).
        other = SigningKey.generate()
        return ProvenanceVerifier(bytes(other.verify_key))

    def test_compatible_issuer_verifier_passes(self):
        issuer, verifier = make_authority(enforce_lifecycle=True)
        validate_provenance_configuration(self._resolver(issuer), self._executor(verifier))

    def test_missing_verifier_refuses_startup(self):
        issuer, _ = make_authority()
        with self.assertRaises(HostAuthorityError):
            validate_provenance_configuration(self._resolver(issuer), self._executor(None))

    def test_missing_issuer_refuses_startup(self):
        _, verifier = make_authority()
        resolver = HostAuthorityResolver(lambda c: "alice", lambda p: ("records:read",))
        with self.assertRaises(HostAuthorityError):
            validate_provenance_configuration(resolver, self._executor(verifier))

    def test_mismatched_key_refuses_startup(self):
        issuer, verifier = make_authority()
        wrong = self._wrong_verifier()
        with self.assertRaises(HostAuthorityError):
            validate_provenance_configuration(self._resolver(issuer), self._executor(wrong))

    def test_mismatched_issuer_id_refuses_startup(self):
        issuer, _ = make_authority()
        wrong = ProvenanceVerifier(issuer.public_key, expected_issuer_id="other-issuer")
        with self.assertRaises(HostAuthorityError):
            validate_provenance_configuration(self._resolver(issuer), self._executor(wrong))

    def test_gateway_construction_enforces_invariant(self):
        issuer, verifier = make_authority(enforce_lifecycle=True)
        resolver = self._resolver(issuer)
        good_executor = self._executor(verifier)
        # compatible -> constructs
        HostToolGateway(resolver, ToolExecutionBridge(good_executor))
        # mismatched key -> refuses
        wrong = self._wrong_verifier()
        bad_executor = self._executor(wrong)
        with self.assertRaises(HostAuthorityError):
            HostToolGateway(resolver, ToolExecutionBridge(bad_executor))



if __name__ == "__main__":
    unittest.main()
