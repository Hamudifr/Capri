"""Tests for capri_runtime.content_engine - content quality gate."""
from __future__ import annotations

import unittest

from capri_runtime.content_engine import (
    BANNED_PHRASES,
    ContentDraft,
    ContentEngineError,
    check_campaign,
    check_draft,
)


def _draft(platform="x", body="a clean claim", claims=("a claim",)):
    return ContentDraft(platform, body, claims)


class ContentDraftTests(unittest.TestCase):

    def test_valid_draft(self) -> None:
        d = _draft()
        self.assertEqual(d.platform, "x")
        self.assertEqual(d.claims, ("a claim",))

    def test_invalid_platform_rejected(self) -> None:
        with self.assertRaises(ContentEngineError):
            _draft(platform="mastodon")

    def test_invalid_claims_rejected(self) -> None:
        with self.assertRaises(ContentEngineError):
            _draft(claims="not-a-tuple")
        with self.assertRaises(ContentEngineError):
            _draft(claims=("  ",))


class CheckDraftTests(unittest.TestCase):

    def test_clean_draft_passes(self) -> None:
        d = _draft("x", "Our parser cut build time by 40%.",
                   ("parser cuts build time 40%",))
        r = check_draft(d)
        self.assertTrue(r.passed)
        self.assertEqual(r.claim_count, 1)
        self.assertEqual(r.findings, ())

    def test_banned_phrase_flagged(self) -> None:
        d = _draft("linkedin", "This is a GAME-CHANGER for the industry.")
        r = check_draft(d)
        self.assertFalse(r.passed)
        self.assertIn("game-changer", r.banned_phrases)
        self.assertTrue(any(f.kind == "banned_phrase" for f in r.findings))

    def test_no_claim_flagged(self) -> None:
        r = check_draft(_draft("x", "No claim here.", ()))
        self.assertFalse(r.passed)
        self.assertTrue(any(f.kind == "no_claim" for f in r.findings))

    def test_multiple_claims_flagged(self) -> None:
        r = check_draft(_draft("youtube", "Two points.", ("c1", "c2")))
        self.assertTrue(any(f.kind == "multiple_claims" for f in r.findings))
        self.assertEqual(r.claim_count, 2)

    def test_engagement_bait_flagged(self) -> None:
        r = check_draft(_draft("x", "Here is the result. What do you think?"))
        self.assertTrue(any(f.kind == "engagement_bait" for f in r.findings))

    def test_non_trailing_question_not_bait(self) -> None:
        r = check_draft(_draft("newsletter",
                               "Why did we do this? Because the old way was slow."))
        self.assertFalse(any(f.kind == "engagement_bait" for f in r.findings))

    def test_invalid_draft_rejected(self) -> None:
        with self.assertRaises(ContentEngineError):
            check_draft("not-a-draft")


class CheckCampaignTests(unittest.TestCase):

    def test_duplicate_across_platforms_flagged(self) -> None:
        camp = check_campaign((
            _draft("x", "Same claim on every platform."),
            _draft("linkedin", "Same claim on every platform."),
            _draft("youtube", "A distinct script.", ("distinct",)),
        ))
        self.assertEqual(camp.drafts_checked, 3)
        self.assertEqual(camp.duplicates, ("linkedin",))
        self.assertFalse(camp.passed)

    def test_clean_campaign_passes(self) -> None:
        camp = check_campaign((
            _draft("x", "One claim here."),
            _draft("linkedin", "A different angle for professionals."),
        ))
        self.assertTrue(camp.passed)
        self.assertEqual(camp.duplicates, ())

    def test_same_platform_duplicate_not_flagged(self) -> None:
        # Duplication is only flagged across different platforms.
        camp = check_campaign((
            _draft("x", "Repeated on one platform."),
            _draft("x", "Repeated on one platform."),
        ))
        self.assertEqual(camp.duplicates, ())

    def test_invalid_campaign_rejected(self) -> None:
        with self.assertRaises(ContentEngineError):
            check_campaign("not-a-tuple")
        with self.assertRaises(ContentEngineError):
            check_campaign((_draft(), "bad"))

    def test_empty_campaign(self) -> None:
        camp = check_campaign(())
        self.assertEqual(camp.drafts_checked, 0)
        self.assertTrue(camp.passed)


class BanListTests(unittest.TestCase):

    def test_ban_list_is_non_empty(self) -> None:
        self.assertIn("game-changer", BANNED_PHRASES)
        self.assertIn("revolutionary", BANNED_PHRASES)


if __name__ == "__main__":
    unittest.main()
