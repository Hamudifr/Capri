"""Tests for S158 software supply-chain security."""

import unittest

from capri_runtime.supply_chain_security import (
    Dependency,
    SBOMDoc,
    SoftwareComponent,
    SupplyChainError,
    check_component,
    check_dependency,
    check_provenance,
    check_sbom,
    score_supply_chain_risk,
    verify_artifact_signature,
)


class TestModel(unittest.TestCase):
    def test_component(self):
        c = SoftwareComponent("c1", "libfoo", "1.2.3", "npm")
        self.assertEqual(c.component_id, "c1")

    def test_component_requires_fields(self):
        with self.assertRaises(SupplyChainError):
            SoftwareComponent("", "libfoo", "1.0")
        with self.assertRaises(SupplyChainError):
            SoftwareComponent("c1", "libfoo", "")

    def test_dependency(self):
        d = Dependency("libfoo", "1.2.3", "npm", pinned=True)
        self.assertEqual(d.name, "libfoo")

    def test_dependency_requires_name(self):
        with self.assertRaises(SupplyChainError):
            Dependency("", "1.0", "npm")

    def test_sbom(self):
        s = SBOMDoc("art1")
        self.assertEqual(s.artifact_id, "art1")


class TestChecks(unittest.TestCase):
    def test_dependency_pinned(self):
        v = check_dependency(Dependency("a", "1.0", "npm"))
        self.assertTrue(v.safe)

    def test_dependency_unpinned(self):
        v = check_dependency(Dependency("a", "1.0", "npm", pinned=False))
        self.assertIn("unpinned-version", v.reasons)

    def test_dependency_unknown_registry(self):
        v = check_dependency(Dependency("a", "1.0", "evil-registry"))
        self.assertIn("unknown-registry", v.reasons)

    def test_component_vulnerable(self):
        c = SoftwareComponent("c1", "log4j", "2.0")
        v = check_component(c, frozenset({"log4j"}))
        self.assertIn("vulnerable-component", v.reasons)

    def test_component_clean(self):
        c = SoftwareComponent("c1", "libfoo", "1.0")
        v = check_component(c, frozenset({"other"}))
        self.assertTrue(v.safe)

    def test_sbom_complete(self):
        s = SBOMDoc("art1", components=(SoftwareComponent("c1", "a", "1.0"),))
        v = check_sbom(s)
        self.assertTrue(v.complete)

    def test_sbom_no_components(self):
        v = check_sbom(SBOMDoc("art1"))
        self.assertIn("no-components", v.reasons)

    def test_sbom_duplicates(self):
        c1 = SoftwareComponent("c1", "a", "1.0")
        s = SBOMDoc("art1", components=(c1, c1))
        v = check_sbom(s)
        self.assertIn("duplicate-component-ids", v.reasons)

    def test_sbom_incomplete_flag(self):
        s = SBOMDoc("art1", components=(SoftwareComponent("c1", "a", "1.0"),),
                    complete=False)
        v = check_sbom(s)
        self.assertIn("sbom-incomplete", v.reasons)

    def test_provenance(self):
        from capri_runtime.supply_chain_security import ProvenanceRecord
        v = check_provenance(ProvenanceRecord("art1", True, "builder-x", 3))
        self.assertTrue(v.verified)

    def test_provenance_unsigned(self):
        from capri_runtime.supply_chain_security import ProvenanceRecord
        v = check_provenance(ProvenanceRecord("art1", False, "builder-x", 3))
        self.assertIn("provenance-unsigned", v.reasons)

    def test_provenance_low_slsa(self):
        from capri_runtime.supply_chain_security import ProvenanceRecord
        v = check_provenance(ProvenanceRecord("art1", True, "b", 1))
        self.assertIn("slsa-level-low", v.reasons)

    def test_signature_ok(self):
        v = verify_artifact_signature("art1", "sig-art1")
        self.assertTrue(v.valid)

    def test_signature_missing(self):
        v = verify_artifact_signature("art1", "")
        self.assertIn("signature-missing", v.reasons)

    def test_signature_mismatch(self):
        v = verify_artifact_signature("art1", "wrong")
        self.assertIn("signature-mismatch", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        sbom = SBOMDoc("art1",
                       components=(SoftwareComponent("c1", "a", "1.0"),),
                       dependencies=(Dependency("d", "1.0", "npm"),))
        from capri_runtime.supply_chain_security import (
            ProvenanceRecord)
        prov = check_provenance(ProvenanceRecord("art1", True, "b", 3))
        sig = verify_artifact_signature("art1", "sig-art1")
        dep = check_dependency(Dependency("d", "1.0", "npm"))
        comp = check_component(SoftwareComponent("c1", "a", "1.0"),
                               frozenset())
        return score_supply_chain_risk(sbom, (dep,), (comp,), prov, sig)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bad_signature(self):
        sbom = SBOMDoc("art1")
        from capri_runtime.supply_chain_security import ProvenanceRecord
        prov = check_provenance(ProvenanceRecord("art1", True, "b", 3))
        sig = verify_artifact_signature("art1", "")
        r = score_supply_chain_risk(
            sbom, (), (), prov, sig)
        self.assertIn("signature-missing", r.factors)

    def test_bad_provenance_and_deps(self):
        sbom = SBOMDoc("art1")
        from capri_runtime.supply_chain_security import ProvenanceRecord
        prov = check_provenance(ProvenanceRecord("art1", False, "b", 3))
        sig = verify_artifact_signature("art1", "sig-art1")
        dep = check_dependency(Dependency("d", "1.0", "npm", pinned=False))
        r = score_supply_chain_risk(sbom, (dep,), (), prov, sig)
        self.assertIn("provenance-unsigned", r.factors)
        self.assertIn("unpinned-version", r.factors)

    def test_critical(self):
        sbom = SBOMDoc("art1")
        from capri_runtime.supply_chain_security import ProvenanceRecord
        prov = check_provenance(ProvenanceRecord("art1", False, "b", 0))
        sig = verify_artifact_signature("art1", "")
        comp = check_component(SoftwareComponent("c1", "x", "1.0"),
                               frozenset({"x"}))
        r = score_supply_chain_risk(sbom, (), (comp,), prov, sig)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
