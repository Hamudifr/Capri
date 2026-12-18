"""Tests for S171 recommendation and ad-tech security."""

import unittest

from capri_runtime.adtech_security import (
    AdBid,
    AdImpression,
    AdtechError,
    RecommendationProfile,
    check_bid,
    check_impression,
    check_profile,
    score_adtech_risk,
)


class TestModel(unittest.TestCase):
    def test_impression(self):
        i = AdImpression("i1", "ad1", True, True, True)
        self.assertEqual(i.impression_id, "i1")

    def test_impression_requires_id(self):
        with self.assertRaises(AdtechError):
            AdImpression("", "ad1", True, True, True)

    def test_bid(self):
        b = AdBid("b1", "bidder1", 1.5, True, True)
        self.assertEqual(b.bid_id, "b1")

    def test_bid_negative(self):
        with self.assertRaises(AdtechError):
            AdBid("b1", "bidder1", -1.0, True, True)

    def test_profile(self):
        p = RecommendationProfile("p1", True, False, True, True)
        self.assertEqual(p.profile_id, "p1")


class TestImpression(unittest.TestCase):
    def test_safe(self):
        v = check_impression(AdImpression("i1", "a", True, True, True))
        self.assertTrue(v.safe)

    def test_not_https(self):
        v = check_impression(AdImpression("i1", "a", False, True, True))
        self.assertIn("impression-not-https", v.reasons)

    def test_click_invalid(self):
        v = check_impression(AdImpression("i1", "a", True, False, True))
        self.assertIn("click-invalid", v.reasons)

    def test_viewability(self):
        v = check_impression(AdImpression("i1", "a", True, True, False))
        self.assertIn("viewability-unverified", v.reasons)


class TestBid(unittest.TestCase):
    def test_safe(self):
        v = check_bid(AdBid("b1", "x", 1.0, True, True))
        self.assertTrue(v.safe)

    def test_unsigned(self):
        v = check_bid(AdBid("b1", "x", 1.0, False, True))
        self.assertIn("bid-unsigned", v.reasons)

    def test_auction(self):
        v = check_bid(AdBid("b1", "x", 1.0, True, False))
        self.assertIn("auction-not-verified", v.reasons)


class TestProfile(unittest.TestCase):
    def test_safe(self):
        v = check_profile(RecommendationProfile("p1", True, False, True,
                                                True))
        self.assertTrue(v.safe)

    def test_consent(self):
        v = check_profile(RecommendationProfile("p1", False, False, True,
                                                True))
        self.assertIn("consent-missing", v.reasons)

    def test_manipulated(self):
        v = check_profile(RecommendationProfile("p1", True, True, True,
                                                True))
        self.assertIn("recommendation-manipulated", v.reasons)

    def test_not_explainable(self):
        v = check_profile(RecommendationProfile("p1", True, False, False,
                                                True))
        self.assertIn("recommendation-not-explainable", v.reasons)

    def test_filter_bubble(self):
        v = check_profile(RecommendationProfile("p1", True, False, True,
                                                False))
        self.assertIn("filter-bubble", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        i = check_impression(AdImpression("i1", "a", True, True, True))
        b = check_bid(AdBid("b1", "x", 1.0, True, True))
        p = check_profile(RecommendationProfile("p1", True, False, True,
                                                True))
        return score_adtech_risk(i, b, p, False)

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_bot_traffic(self):
        i = check_impression(AdImpression("i1", "a", True, True, True))
        b = check_bid(AdBid("b1", "x", 1.0, True, True))
        p = check_profile(RecommendationProfile("p1", True, False, True,
                                                True))
        r = score_adtech_risk(i, b, p, True)
        self.assertIn("bot-traffic", r.factors)

    def test_manipulation(self):
        i = check_impression(AdImpression("i1", "a", True, True, True))
        b = check_bid(AdBid("b1", "x", 1.0, True, True))
        p = check_profile(RecommendationProfile("p1", False, True, False,
                                                False))
        r = score_adtech_risk(i, b, p, False)
        self.assertIn("consent-missing", r.factors)
        self.assertIn("recommendation-manipulated", r.factors)

    def test_critical(self):
        i = check_impression(AdImpression("i1", "a", False, False, False))
        b = check_bid(AdBid("b1", "x", 1.0, False, False))
        p = check_profile(RecommendationProfile("p1", False, True, False,
                                                False))
        r = score_adtech_risk(i, b, p, True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
