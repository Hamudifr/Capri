"""Tests for S59 — supply-chain security."""

from __future__ import annotations

import unittest

from capri_runtime.supply_chain import (
    ArtifactProvenance,
    DependencySpec,
    SBOMEntry,
    SupplyChainError,
    Vendor,
    VendorRegister,
    is_pinned,
    scan_sbom,
    sign_artifact,
    validate_pins,
    verify_signature,
)


class TestProvenance(unittest.TestCase):
    def test_levels(self) -> None:
        p = ArtifactProvenance("pkg-1", level=3, signed=True)
        self.assertTrue(p.accepted)
        self.assertIn("reproducible", p.level_description)

    def test_level_1_not_accepted(self) -> None:
        p = ArtifactProvenance("pkg-1", level=1)
        self.assertFalse(p.accepted)

    def test_invalid_level(self) -> None:
        with self.assertRaises(SupplyChainError):
            ArtifactProvenance("pkg-1", level=9)


class TestPinning(unittest.TestCase):
    def test_pinned(self) -> None:
        self.assertTrue(is_pinned(DependencySpec("flask", "==2.0.0")))

    def test_range_not_pinned(self) -> None:
        self.assertFalse(is_pinned(DependencySpec("flask", "^2.0.0")))

    def test_validate_pins(self) -> None:
        specs = [
            DependencySpec("flask", "==2.0.0"),
            DependencySpec("requests", ">=2.0.0"),
        ]
        unpinned = validate_pins(specs)
        self.assertEqual([s.name for s in unpinned], ["requests"])


class TestSignatures(unittest.TestCase):
    def test_sign_and_verify(self) -> None:
        sig = sign_artifact("artifact-1", b"content", "secret")
        self.assertTrue(verify_signature(sig, b"content", "secret"))

    def test_tampered_content_rejected(self) -> None:
        sig = sign_artifact("artifact-1", b"content", "secret")
        self.assertFalse(verify_signature(sig, b"modified", "secret"))

    def test_wrong_secret_rejected(self) -> None:
        sig = sign_artifact("artifact-1", b"content", "secret")
        self.assertFalse(verify_signature(sig, b"content", "other"))


class TestSBOMScan(unittest.TestCase):
    def test_unpinned_detected(self) -> None:
        scan = scan_sbom([
            SBOMEntry("flask", "2.0.0", pinned=True),
            SBOMEntry("requests", "2.30.0", pinned=False),
        ])
        self.assertEqual([e.package for e in scan.unpinned()], ["requests"])
        self.assertFalse(scan.is_clean())

    def test_clean(self) -> None:
        scan = scan_sbom([SBOMEntry("flask", "2.0.0", pinned=True)])
        self.assertTrue(scan.is_clean())


class TestVendors(unittest.TestCase):
    def test_classification(self) -> None:
        self.assertEqual(Vendor("v1", 80).classification, "high_risk")
        self.assertEqual(Vendor("v2", 50).classification, "medium_risk")
        self.assertEqual(Vendor("v3", 10).classification, "low_risk")

    def test_acceptance(self) -> None:
        good = Vendor("v1", 10, has_soc2=True, provenance_level=2)
        self.assertTrue(good.acceptable)
        bad = Vendor("v2", 80, has_soc2=True, provenance_level=2)
        self.assertFalse(bad.acceptable)

    def test_register(self) -> None:
        register = VendorRegister()
        register.add(Vendor("v1", 10, has_soc2=True, provenance_level=1))
        register.add(Vendor("v2", 90, has_soc2=True, provenance_level=1))
        self.assertEqual(register.unacceptable(), ["v2"])


if __name__ == "__main__":
    unittest.main()
