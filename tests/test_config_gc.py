"""Tests for capri_runtime.config_gc - permission redundancy detector."""
from __future__ import annotations

import unittest

from capri_runtime.config_gc import (
    ConfigGCError,
    GcCandidate,
    Grant,
    PermissionScan,
    parse_grant,
    scan_permissions,
)


class ParseGrantTests(unittest.TestCase):

    def test_parses_tool_and_spec(self) -> None:
        g = parse_grant("Bash(git push)")
        self.assertEqual(g.tool, "Bash")
        self.assertEqual(g.spec, "git push")
        self.assertEqual(g.raw, "Bash(git push)")

    def test_wildcard_spec(self) -> None:
        self.assertEqual(parse_grant("Read(*)").spec, "*")

    def test_non_grant_form_returns_none(self) -> None:
        self.assertIsNone(parse_grant("no-parens-here"))
        self.assertIsNone(parse_grant("Bash(unclosed"))

    def test_invalid_entry_rejected(self) -> None:
        with self.assertRaises(ConfigGCError):
            parse_grant("")


class ScanPermissionTests(unittest.TestCase):

    def test_duplicate_detected(self) -> None:
        scan = scan_permissions(
            ("Bash(git push)", "Read(/etc/*)", "Bash(git push)", "Write(a)"))
        self.assertEqual(scan.total, 4)
        self.assertEqual(scan.duplicates, ("Bash(git push)",))

    def test_wildcard_shadows_specific(self) -> None:
        scan = scan_permissions((
            "Bash(*)", "Bash(git push)", "Bash(ls)", "Read(/etc/*)", "Read(*)"))
        self.assertEqual(scan.shadowed,
                         ("Bash(git push)", "Bash(ls)", "Read(/etc/*)"))
        self.assertEqual(scan.clean, ("Bash(*)", "Read(*)"))

    def test_no_cross_tool_shadow(self) -> None:
        scan = scan_permissions(("Bash(*)", "Read(x)"))
        self.assertEqual(scan.shadowed, ())
        self.assertEqual(scan.clean, ("Bash(*)", "Read(x)"))

    def test_wildcard_not_shadowed(self) -> None:
        scan = scan_permissions(("Bash(*)", "Bash(x)"))
        self.assertNotIn("Bash(*)", scan.shadowed)

    def test_no_wildcard_means_no_shadow(self) -> None:
        scan = scan_permissions(("Bash(git push)", "Bash(ls)"))
        self.assertEqual(scan.shadowed, ())
        self.assertEqual(scan.duplicates, ())
        self.assertEqual(scan.clean, ("Bash(git push)", "Bash(ls)"))

    def test_empty_scan(self) -> None:
        scan = scan_permissions(())
        self.assertEqual(scan.total, 0)
        self.assertEqual(scan.candidates, ())


class CandidateTests(unittest.TestCase):

    def test_candidates_ranked_and_typed(self) -> None:
        scan = scan_permissions(
            ("Bash(*)", "Bash(git push)", "Bash(git push)", "Write(a)"))
        cands = scan.candidates
        self.assertEqual(len(cands), 2)
        self.assertEqual(len([c for c in cands if c.signal == "duplicate"]), 1)
        self.assertEqual(len([c for c in cands if c.signal == "shadowed"]), 1)
        self.assertTrue(all(c.confidence == "high" for c in cands))
        self.assertEqual(scan.clean, ("Bash(*)", "Write(a)"))

    def test_candidates_are_gc_objects(self) -> None:
        scan = scan_permissions(("Bash(*)", "Bash(x)"))
        self.assertTrue(all(isinstance(c, GcCandidate) for c in scan.candidates))

    def test_invalid_candidate_rejected(self) -> None:
        with self.assertRaises(ConfigGCError):
            GcCandidate("x", "bogus", "high", "e")
        with self.assertRaises(ConfigGCError):
            GcCandidate("x", "duplicate", "low", "e")


class InputValidationTests(unittest.TestCase):

    def test_scan_requires_tuple_of_str(self) -> None:
        with self.assertRaises(ConfigGCError):
            scan_permissions("not-a-tuple")
        with self.assertRaises(ConfigGCError):
            scan_permissions(("ok", 123))


if __name__ == "__main__":
    unittest.main()
