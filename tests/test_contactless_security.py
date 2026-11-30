"""Tests for S147 RFID / NFC contactless security."""

import unittest

from capri_runtime.contactless_security import (
    ContactlessSecurityError,
    Reader,
    Tag,
    TagRead,
    check_tag_auth,
    detect_clone_risk,
    detect_skimming,
    score_contactless_risk,
    validate_read,
)


class TestTag(unittest.TestCase):
    def test_create(self):
        t = Tag("t1")
        self.assertEqual(t.tag_id, "t1")

    def test_requires_id(self):
        with self.assertRaises(ContactlessSecurityError):
            Tag("")

    def test_invalid_kind(self):
        with self.assertRaises(ContactlessSecurityError):
            Tag("t1", kind="hybrid")

    def test_invalid_security_level(self):
        with self.assertRaises(ContactlessSecurityError):
            Tag("t1", security_level="max")


class TestRead(unittest.TestCase):
    def test_valid(self):
        r = TagRead(tag_id="t1", reader_id="r1", distance_cm=5.0)
        v = validate_read(r)
        self.assertTrue(v.valid)

    def test_missing_tag(self):
        v = validate_read(TagRead(tag_id="", reader_id="r1"))
        self.assertIn("missing-tag-id", v.reasons)

    def test_invalid_distance(self):
        v = validate_read(TagRead(tag_id="t1", reader_id="r1",
                                  distance_cm=0.0))
        self.assertIn("invalid-distance", v.reasons)


class TestAuth(unittest.TestCase):
    def test_reader_no_auth(self):
        v = check_tag_auth(Tag("t1", security_level="high"),
                           Reader("r1", requires_auth=False))
        self.assertTrue(v.authenticated)

    def test_tag_no_security(self):
        v = check_tag_auth(Tag("t1"), Reader("r1", requires_auth=True))
        self.assertFalse(v.authenticated)
        self.assertEqual(v.reason, "tag-no-security")

    def test_challenge(self):
        v = check_tag_auth(Tag("t1", security_level="high"),
                           Reader("r1", requires_auth=True),
                           challenge="nonce")
        self.assertTrue(v.authenticated)
        self.assertEqual(v.reason, "challenge-response-verified")

    def test_missing_challenge(self):
        v = check_tag_auth(Tag("t1", security_level="high"),
                           Reader("r1", requires_auth=True))
        self.assertFalse(v.authenticated)
        self.assertEqual(v.reason, "missing-challenge")


class TestSkimming(unittest.TestCase):
    def test_within_range(self):
        v = detect_skimming(TagRead("t1", "r1", distance_cm=5.0))
        self.assertFalse(v.skimming)

    def test_beyond_range(self):
        v = detect_skimming(TagRead("t1", "r1", distance_cm=30.0))
        self.assertTrue(v.skimming)
        self.assertIn("read-beyond-range", v.reasons)


class TestClone(unittest.TestCase):
    def test_clean(self):
        t = Tag("t1", security_level="high")
        reads = [TagRead("t1", "r1")]
        v = detect_clone_risk(t, reads)
        self.assertFalse(v.clone_risk)

    def test_no_security(self):
        t = Tag("t1", security_level="none")
        reads = [TagRead("t1", "r1")]
        v = detect_clone_risk(t, reads)
        self.assertIn("no-tag-security", v.reasons)

    def test_reader_fanout(self):
        t = Tag("t1", security_level="high")
        reads = [TagRead("t1", f"r{i}") for i in range(5)]
        v = detect_clone_risk(t, reads)
        self.assertIn("reader-fanout", v.reasons)

    def test_unexpected_reader(self):
        t = Tag("t1", security_level="high", last_seen_reader="r1")
        reads = [TagRead("t1", "r2")]
        v = detect_clone_risk(t, reads)
        self.assertIn("unexpected-reader-seen", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        tag = Tag("t1", security_level="high")
        reader = Reader("r1", requires_auth=True, registered=True)
        read = validate_read(TagRead("t1", "r1", 5.0))
        auth = check_tag_auth(tag, reader, challenge="n")
        skimming = detect_skimming(TagRead("t1", "r1", 5.0))
        clone = detect_clone_risk(tag, [TagRead("t1", "r1")])
        return tag, reader, read, auth, skimming, clone

    def test_clean(self):
        tag, reader, read, auth, skimming, clone = self._clean()
        r = score_contactless_risk(tag, reader, read, auth, skimming, clone)
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_unregistered_reader(self):
        tag, reader, read, auth, skimming, clone = self._clean()
        reader = Reader("r1", requires_auth=True, registered=False)
        auth = check_tag_auth(tag, reader, challenge="n")
        r = score_contactless_risk(tag, reader, read, auth, skimming, clone)
        self.assertIn("reader-unregistered", r.factors)

    def test_skimming_and_clone(self):
        tag, reader, read, auth, skimming, clone = self._clean()
        skimming = detect_skimming(TagRead("t1", "r1", 30.0))
        tag2 = Tag("t1", security_level="none")
        clone = detect_clone_risk(tag2, [TagRead("t1", "r1")])
        r = score_contactless_risk(tag2, reader, read, auth, skimming, clone)
        self.assertIn("read-beyond-range", r.factors)
        self.assertIn("no-tag-security", r.factors)

    def test_critical(self):
        tag = Tag("t1", security_level="none")
        reader = Reader("r1", requires_auth=True, registered=False)
        read = validate_read(TagRead("t1", "r1", 5.0))
        auth = check_tag_auth(tag, reader)
        skimming = detect_skimming(TagRead("t1", "r1", 30.0))
        clone = detect_clone_risk(tag, [TagRead("t1", "r1")])
        r = score_contactless_risk(tag, reader, read, auth, skimming, clone)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
