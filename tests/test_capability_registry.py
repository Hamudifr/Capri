"""Tests for the capability registry."""
from __future__ import annotations

import unittest

from capri_runtime.capability_registry import (
    Capability,
    CapabilityRegistry,
    CapabilityRegistryError,
    _MAX_CAPABILITIES,
    default_registry,
)


def _cap(name="test", module="m", domain="d", implements="", desc="x",
         maturity="workspace-verified"):
    return Capability(name=name, module=module, domain=domain,
                      implements=implements, description=desc, maturity=maturity)


class RegisterTests(unittest.TestCase):
    def test_register_and_get(self) -> None:
        reg = CapabilityRegistry()
        cap = _cap("facts", "fact_extraction", "Knowledge", "—", "extract facts")
        reg.register(cap)
        self.assertEqual(reg.get("facts").module, "fact_extraction")

    def test_duplicate_name_overwrites(self) -> None:
        reg = CapabilityRegistry([_cap("dup", desc="v1")])
        reg.register(_cap("dup", desc="v2"))
        self.assertEqual(reg.size, 1)
        self.assertEqual(reg.get("dup").description, "v2")

    def test_invalid_maturity(self) -> None:
        with self.assertRaises(CapabilityRegistryError):
            _cap(maturity="bogus")

    def test_invalid_capability_type(self) -> None:
        reg = CapabilityRegistry()
        with self.assertRaises(CapabilityRegistryError):
            reg.register("not-a-capability")  # type: ignore[arg-type]

    def test_registry_limit(self) -> None:
        reg = CapabilityRegistry()
        for i in range(_MAX_CAPABILITIES):
            reg.register(_cap(f"c{i}"))
        with self.assertRaises(CapabilityRegistryError):
            reg.register(_cap(f"c{_MAX_CAPABILITIES}"))


class QueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reg = CapabilityRegistry([
            _cap("a", "mod_a", "Knowledge", "S03", "facts"),
            _cap("b", "mod_b", "Security", "S03", "authz"),
            _cap("c", "mod_c", "Knowledge", "S15", "audit"),
        ])

    def test_by_domain(self) -> None:
        knowledge = self.reg.by_domain("Knowledge")
        self.assertEqual({c.name for c in knowledge}, {"a", "c"})

    def test_by_skill(self) -> None:
        s03 = self.reg.by_skill("S03")
        self.assertEqual({c.name for c in s03}, {"a", "b"})

    def test_has(self) -> None:
        self.assertTrue(self.reg.has("a"))
        self.assertFalse(self.reg.has("nope"))

    def test_get_unknown_raises(self) -> None:
        with self.assertRaises(CapabilityRegistryError):
            self.reg.get("nope")

    def test_invalid_domain_query(self) -> None:
        with self.assertRaises(CapabilityRegistryError):
            self.reg.by_domain("")


class DigestTests(unittest.TestCase):
    def test_digest_stable(self) -> None:
        c1 = _cap("a", desc="same")
        c2 = _cap("a", desc="same")
        self.assertEqual(c1.digest, c2.digest)

    def test_digest_changes_on_change(self) -> None:
        c1 = _cap("a", desc="v1")
        c2 = _cap("a", desc="v2")
        self.assertNotEqual(c1.digest, c2.digest)


class DefaultRegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.reg = default_registry()

    def test_populated(self) -> None:
        self.assertGreater(self.reg.size, 10)

    def test_summary(self) -> None:
        summary = self.reg.summary()
        self.assertEqual(summary["capabilities"], self.reg.size)
        self.assertIn("domains", summary)
        self.assertIn("skills_implemented", summary)
        self.assertIn("maturity", summary)

    def test_skills_recorded(self) -> None:
        s03 = self.reg.by_skill("S03")
        self.assertTrue(s03)
        self.assertTrue(any(c.name == "Authorization Matrix" for c in s03))

    def test_pipeline_registered(self) -> None:
        self.assertTrue(self.reg.has("Verified Research Pipeline"))

    def test_all_domains_present(self) -> None:
        domains = {c.domain for c in self.reg.all()}
        for expected in ("Knowledge", "Agents", "Security", "Reliability",
                         "Delivery", "Data", "APIs"):
            self.assertIn(expected, domains)


if __name__ == "__main__":
    unittest.main()
