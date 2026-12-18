"""Tests for S136 bot & automation defense."""

import unittest

from capri_runtime.bot_defense import (
    BotDefenseError,
    BotDetector,
    BotProfile,
    ChallengePolicy,
    DetectionVerdict,
    apply_challenge,
    detect_bot,
    detect_scraping,
    score_bot_risk,
)


class TestBotProfile(unittest.TestCase):
    def test_create(self):
        p = BotProfile("ip-1", bot_class="scraper", confidence=0.7)
        self.assertEqual(p.bot_class, "scraper")

    def test_invalid_class(self):
        with self.assertRaises(BotDefenseError):
            BotProfile("ip-1", bot_class="botnet")

    def test_confidence_out_of_range(self):
        with self.assertRaises(BotDefenseError):
            BotProfile("ip-1", confidence=1.5)


class TestBotDetector(unittest.TestCase):
    def test_request_rate(self):
        d = BotDetector()
        for t in (0.0, 1.0, 2.0, 3.0):
            d.add_request(t)
        # 4 requests over 3 s => 4/3 * 60 = 80 requests/minute
        self.assertAlmostEqual(d.request_rate(window=60.0), 80.0)

    def test_empty_detector(self):
        d = BotDetector()
        self.assertEqual(d.request_rate(), 0.0)


class TestDetectBot(unittest.TestCase):
    def test_clean_traffic(self):
        d = BotDetector(headers={"user-agent": "Mozilla/5.0",
                                 "accept-language": "en-US"})
        v = detect_bot(d)
        self.assertFalse(v.bot)

    def test_high_rate(self):
        d = BotDetector()
        for i in range(200):
            d.add_request(i * 0.1)   # 20 s window, 200 requests
        v = detect_bot(d)
        self.assertTrue(v.bot)
        self.assertIn("high-request-rate", v.reasons)

    def test_bot_user_agent(self):
        d = BotDetector(headers={"user-agent": "bot"})
        v = detect_bot(d)
        self.assertIn("bot-user-agent", v.reasons)

    def test_missing_language_header(self):
        d = BotDetector(headers={"user-agent": "Mozilla/5.0"})
        v = detect_bot(d)
        self.assertIn("missing-language-header", v.reasons)


class TestChallenge(unittest.TestCase):
    def test_challenge_applied(self):
        profile = BotProfile("ip-1", confidence=0.8)
        policy = ChallengePolicy("p1", threshold=0.5)
        v = apply_challenge(profile, policy)
        self.assertTrue(v.challenged)
        self.assertEqual(v.reason, "challenge:captcha")

    def test_below_threshold(self):
        profile = BotProfile("ip-1", confidence=0.2)
        policy = ChallengePolicy("p1", threshold=0.5)
        v = apply_challenge(profile, policy)
        self.assertFalse(v.challenged)


class TestScraping(unittest.TestCase):
    def test_clean_access(self):
        v = detect_scraping(["/a", "/b", "/c"], min_paths=20)
        self.assertFalse(v.scraping)

    def test_high_volume(self):
        paths = [f"/p{i}" for i in range(25)]
        v = detect_scraping(paths, min_paths=20)
        self.assertTrue(v.scraping)
        self.assertIn("high-path-volume", v.reasons)

    def test_repeated_path(self):
        paths = ["/same"] * 25
        v = detect_scraping(paths, min_paths=20)
        self.assertIn("repeated-path-access", v.reasons)


class TestRisk(unittest.TestCase):
    def test_clean(self):
        d = BotDetector(headers={"user-agent": "Mozilla/5.0",
                                 "accept-language": "en-US"})
        v = detect_bot(d)
        s = detect_scraping(["/a", "/b"])
        r = score_bot_risk(v, s)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_detection_boost(self):
        d = BotDetector(headers={"user-agent": "bot"})
        v = detect_bot(d)
        r = score_bot_risk(v, detect_scraping(["/a"]))
        self.assertGreaterEqual(r.score, 40.0)
        self.assertIn("bot-user-agent", r.factors)

    def test_scraping_boost(self):
        paths = [f"/p{i}" for i in range(25)]
        s = detect_scraping(paths)
        d = BotDetector(headers={"user-agent": "Mozilla/5.0",
                                 "accept-language": "en-US"})
        r = score_bot_risk(detect_bot(d), s)
        self.assertGreaterEqual(r.score, 30.0)
        self.assertIn("high-path-volume", r.factors)

    def test_confidence_factor(self):
        r = score_bot_risk(DetectionVerdict(False, []),
                           detect_scraping(["/a"]), confidence=1.0)
        self.assertGreaterEqual(r.score, 30.0)

    def test_critical(self):
        d = BotDetector(headers={"user-agent": "bot"})
        v = detect_bot(d)
        paths = ["/same"] * 25
        s = detect_scraping(paths)
        r = score_bot_risk(v, s, confidence=1.0)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
