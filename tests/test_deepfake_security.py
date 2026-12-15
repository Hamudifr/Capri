"""Tests for S135 deepfake / disinformation security."""

import unittest

from capri_runtime.deepfake_security import (
    DeepfakeSecurityError,
    MediaItem,
    ProvenanceRecord,
    SourceCredibility,
    DisinformationCascade,
    check_provenance,
    detect_deepfake,
    evaluate_source,
    model_spread,
    score_disinformation_risk,
)


class TestMediaItem(unittest.TestCase):
    def test_create(self):
        item = MediaItem("c1", kind="video", deepfake_score=0.8)
        self.assertEqual(item.content_id, "c1")

    def test_invalid_kind(self):
        with self.assertRaises(DeepfakeSecurityError):
            MediaItem("c1", kind="hologram")

    def test_score_out_of_range(self):
        with self.assertRaises(DeepfakeSecurityError):
            MediaItem("c1", deepfake_score=1.5)


class TestDetectDeepfake(unittest.TestCase):
    def test_detected(self):
        item = MediaItem("c1", deepfake_score=0.9)
        v = detect_deepfake(item)
        self.assertTrue(v.fake)
        self.assertIn("high-artifact-score", v.reasons)

    def test_authentic(self):
        item = MediaItem("c1", deepfake_score=0.1, has_provenance=True)
        v = detect_deepfake(item)
        self.assertFalse(v.fake)

    def test_custom_threshold(self):
        item = MediaItem("c1", deepfake_score=0.5)
        v = detect_deepfake(item, threshold=0.4)
        self.assertTrue(v.fake)

    def test_missing_provenance(self):
        item = MediaItem("c1", deepfake_score=0.1)
        v = detect_deepfake(item)
        self.assertIn("no-provenance", v.reasons)


class TestProvenance(unittest.TestCase):
    def test_no_record(self):
        item = MediaItem("c1")
        v = check_provenance(item, [])
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "no-record")

    def test_unsigned(self):
        item = MediaItem("c1")
        record = ProvenanceRecord("c1", signer="a", signed=False)
        v = check_provenance(item, [record])
        self.assertFalse(v.verified)
        self.assertEqual(v.reason, "record-unsigned")

    def test_verified(self):
        item = MediaItem("c1")
        record = ProvenanceRecord("c1", signer="a", signed=True)
        v = check_provenance(item, [record])
        self.assertTrue(v.verified)


class TestSourceCredibility(unittest.TestCase):
    def test_credible(self):
        src = SourceCredibility("news", trust_score=0.8,
                                verified_account=True, history_incidents=0)
        v = evaluate_source(src)
        self.assertTrue(v.credible)

    def test_unverified(self):
        src = SourceCredibility("x", trust_score=0.8,
                                verified_account=False)
        v = evaluate_source(src)
        self.assertFalse(v.credible)
        self.assertIn("unverified-account", v.reasons)

    def test_incident_history(self):
        src = SourceCredibility("x", trust_score=0.8,
                                verified_account=True, history_incidents=3)
        v = evaluate_source(src)
        self.assertIn("incident-history", v.reasons)

    def test_low_trust(self):
        src = SourceCredibility("x", trust_score=0.1,
                                verified_account=True)
        v = evaluate_source(src)
        self.assertIn("low-trust-score", v.reasons)


class TestCascade(unittest.TestCase):
    def test_reach_growth(self):
        cascade = DisinformationCascade("c1", initial_reach=100,
                                        shares_per_step=2.0, steps=3)
        self.assertEqual(cascade.reach_after(1), 200)
        self.assertEqual(cascade.reach_after(3), 800)

    def test_viral(self):
        cascade = DisinformationCascade("c1", initial_reach=50_000,
                                        shares_per_step=2.0, steps=2)
        v = model_spread(cascade)
        self.assertTrue(v.viral)
        self.assertEqual(v.max_reach, 200_000)

    def test_not_viral(self):
        cascade = DisinformationCascade("c1", initial_reach=100,
                                        shares_per_step=2.0, steps=2)
        v = model_spread(cascade)
        self.assertFalse(v.viral)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        item = MediaItem("c1", deepfake_score=0.1, has_provenance=True)
        src = SourceCredibility("news", trust_score=0.8,
                                verified_account=True)
        r = score_disinformation_risk(item, src, None)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_deepfake_boost(self):
        item = MediaItem("c1", deepfake_score=0.9)
        src = SourceCredibility("news", trust_score=0.8,
                                verified_account=True)
        r = score_disinformation_risk(item, src, None)
        self.assertIn("high-artifact-score", r.factors)

    def test_uncredible_source(self):
        item = MediaItem("c1", deepfake_score=0.1)
        src = SourceCredibility("x", trust_score=0.1,
                                verified_account=False)
        r = score_disinformation_risk(item, src, None)
        self.assertIn("unverified-account", r.factors)

    def test_viral_boost(self):
        item = MediaItem("c1", deepfake_score=0.1)
        src = SourceCredibility("news", trust_score=0.8,
                                verified_account=True)
        cascade = DisinformationCascade("c1", initial_reach=50_000,
                                        shares_per_step=2.0, steps=2)
        r = score_disinformation_risk(item, src, cascade)
        self.assertGreaterEqual(r.score, 30.0)


if __name__ == "__main__":
    unittest.main()
