"""Tests for S50 — secure coding."""

from __future__ import annotations

import unittest

from capri_runtime.secure_coding import (
    AccessPolicy,
    KnownVulnerability,
    Resource,
    Role,
    detect_raw_query,
    encode_html,
    encode_js,
    encode_sql_literal,
    encode_url,
    generate_sbom,
    is_parameterized,
    scan_dependencies,
    can_access_resource,
)


class TestOutputEncoding(unittest.TestCase):
    def test_html_encoding(self) -> None:
        encoded = encode_html("<script>alert(1)</script>")
        self.assertNotIn("<script>", encoded)
        self.assertIn("&lt;script&gt;", encoded)

    def test_js_encoding(self) -> None:
        encoded = encode_js("'</script>'")
        self.assertNotIn("</script>", encoded)

    def test_url_encoding(self) -> None:
        self.assertEqual(encode_url("a b&c"), "a%20b%26c")

    def test_sql_literal_encoding(self) -> None:
        self.assertEqual(encode_sql_literal("O'Brien"), "O''Brien")


class TestParameterizedQueries(unittest.TestCase):
    def test_raw_query_detected(self) -> None:
        code = "cursor.execute('SELECT * FROM users WHERE id = ' + uid)"
        self.assertIn("string_concat", detect_raw_query(code))

    def test_fstring_query_detected(self) -> None:
        code = "cursor.execute(f'SELECT * FROM u WHERE id = {uid}')"
        self.assertIn("fstring_in_query", detect_raw_query(code))

    def test_clean_code(self) -> None:
        code = "cursor.execute('SELECT * FROM users WHERE id = ?', (uid,))"
        self.assertEqual(detect_raw_query(code), [])

    def test_parameterized_check(self) -> None:
        self.assertTrue(is_parameterized("SELECT * FROM u WHERE id = ?"))
        self.assertFalse(is_parameterized("SELECT * FROM u WHERE id = 1"))


class TestAccessControl(unittest.TestCase):
    def _policy(self) -> AccessPolicy:
        policy = AccessPolicy()
        policy.add_role(Role("admin", frozenset({"read", "write", "delete"})))
        policy.add_role(Role("viewer", frozenset({"read"})))
        return policy

    def test_role_permission(self) -> None:
        policy = self._policy()
        self.assertTrue(policy.is_allowed("viewer", "read"))
        self.assertFalse(policy.is_allowed("viewer", "write"))
        self.assertFalse(policy.is_allowed("unknown", "read"))  # deny by default

    def test_resource_ownership(self) -> None:
        policy = self._policy()
        resource = Resource("doc-1", owner="alice")
        # alice owns it -> can read via her role
        # (role:alice is not in the policy, so the role check fails -> deny)
        # Add alice as a viewer role to test ownership path
        policy.add_role(Role("role:alice", frozenset({"read"})))
        self.assertTrue(can_access_resource("alice", resource, policy, "read"))
        # bob is not the owner and has no grant -> denied even though viewer role exists
        policy.add_role(Role("role:bob", frozenset({"read"})))
        self.assertFalse(can_access_resource("bob", resource, policy, "read"))

    def test_shared_resource(self) -> None:
        policy = self._policy()
        policy.add_role(Role("role:bob", frozenset({"read"})))
        policy.add_role(Role("role:alice", frozenset({"read", "share:bob"})))
        resource = Resource("doc-1", owner="alice")
        self.assertTrue(can_access_resource("bob", resource, policy, "read"))


class TestDependencies(unittest.TestCase):
    def test_vulnerable_package_detected(self) -> None:
        vulns = [KnownVulnerability("requests", frozenset({"2.19.0"}), "CVE-2019-1", "high")]
        scan = scan_dependencies({"requests": "2.19.0", "flask": "2.0.0"}, vulns)
        self.assertIn("requests", scan.vulnerable_packages())
        self.assertFalse(scan.is_clean())

    def test_clean_scan(self) -> None:
        vulns = [KnownVulnerability("requests", frozenset({"2.19.0"}))]
        scan = scan_dependencies({"requests": "2.30.0"}, vulns)
        self.assertTrue(scan.is_clean())

    def test_sbom_generation(self) -> None:
        sbom = generate_sbom({"flask": "2.0.0", "requests": "2.30.0"})
        self.assertIn("flask@2.0.0", sbom)
        self.assertIn("requests@2.30.0", sbom)


if __name__ == "__main__":
    unittest.main()
