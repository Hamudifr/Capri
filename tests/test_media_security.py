"""Tests for capri_runtime.media_security (S127)."""

import unittest

from capri_runtime.media_security import (
    AccessVerdict,
    DrmLicense,
    MediaAsset,
    MediaRisk,
    MediaSecurityError,
    PiracyVerdict,
    Watermark,
    WatermarkVerdict,
    check_media_access,
    check_watermark,
    detect_piracy,
    score_media_risk,
)


class TestAccess(unittest.TestCase):

    def test_unprotected_asset(self):
        asset = MediaAsset("Movie", "a1", drm_protected=False)
        verdict: AccessVerdict = check_media_access(asset, None, 0.0)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "unprotected-asset")

    def test_no_license(self):
        asset = MediaAsset("Movie", "a1", drm_protected=True)
        verdict = check_media_access(asset, None, 0.0)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "no-license")

    def test_expired_license(self):
        asset = MediaAsset("Movie", "a1", drm_protected=True)
        license_ = DrmLicense("a1", "user1", expires_at=100.0)
        verdict = check_media_access(asset, license_, 200.0)
        self.assertEqual(verdict.reason, "license-expired")

    def test_license_granted(self):
        asset = MediaAsset("Movie", "a1", drm_protected=True)
        license_ = DrmLicense("a1", "user1")
        verdict = check_media_access(asset, license_, 0.0)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "license-granted")

    def test_asset_mismatch(self):
        asset = MediaAsset("Movie", "a1", drm_protected=True)
        license_ = DrmLicense("a2", "user1")
        verdict = check_media_access(asset, license_, 0.0)
        self.assertEqual(verdict.reason, "license-asset-mismatch")


class TestWatermark(unittest.TestCase):

    def test_intact(self):
        watermark = Watermark("a1", "WM1")
        verdict: WatermarkVerdict = check_watermark(watermark)
        self.assertTrue(verdict.intact)

    def test_missing(self):
        watermark = Watermark("a1", "WM1", embedded=False)
        verdict = check_watermark(watermark)
        self.assertIn("watermark-missing", verdict.reasons)

    def test_tampered(self):
        watermark = Watermark("a1", "WM1", intact=False)
        verdict = check_watermark(watermark)
        self.assertIn("watermark-tampered", verdict.reasons)


class TestPiracy(unittest.TestCase):

    def test_clean(self):
        asset = MediaAsset("Movie", "a1")
        verdict: PiracyVerdict = detect_piracy(asset, None)
        self.assertFalse(verdict.pirated)
        self.assertEqual(verdict.score, 0.0)

    def test_unauthorized_copies(self):
        asset = MediaAsset("Movie", "a1")
        verdict = detect_piracy(asset, None, unauthorized_copies=5)
        self.assertTrue(verdict.pirated)
        self.assertIn("unauthorized-copies", verdict.reasons)

    def test_tampered_watermark(self):
        asset = MediaAsset("Movie", "a1")
        watermark = Watermark("a1", "WM1", intact=False)
        verdict = detect_piracy(asset, watermark, unauthorized_copies=1)
        self.assertTrue(verdict.pirated)
        self.assertIn("watermark-tampered", verdict.reasons)


class TestMediaRisk(unittest.TestCase):

    def test_protected_clean(self):
        asset = MediaAsset("Movie", "a1", drm_protected=True,
                           watermarked=True)
        risk: MediaRisk = score_media_risk(
            asset, Watermark("a1", "WM1"))
        self.assertEqual(risk.level, "low")

    def test_unprotected_high(self):
        asset = MediaAsset("Movie", "a1")
        risk = score_media_risk(asset)
        self.assertEqual(risk.level, "high")

    def test_piracy_critical(self):
        asset = MediaAsset("Movie", "a1", drm_protected=True)
        watermark = Watermark("a1", "WM1", intact=False)
        piracy = detect_piracy(asset, watermark, unauthorized_copies=5)
        risk = score_media_risk(asset, watermark, piracy)
        self.assertEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
