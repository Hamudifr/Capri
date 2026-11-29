"""Tests for fuzzy name matching."""
from __future__ import annotations

import unittest

from capri_runtime.fuzzy_match import (
    FuzzyMatch,
    FuzzyMatchError,
    FuzzyMatcher,
    edit_similarity,
    normalize_name,
    reconcile,
    trigram_similarity,
)


class NormalizeTests(unittest.TestCase):
    def test_lowercases_and_collapses(self) -> None:
        self.assertEqual(normalize_name("Apple  Inc."), "apple inc")

    def test_strips_accents(self) -> None:
        self.assertEqual(normalize_name("Café Ñandú"), "cafe nandu")

    def test_strips_punctuation(self) -> None:
        self.assertEqual(normalize_name("Appl-e, Inc!"), "appl e inc")

    def test_empty_rejected(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            normalize_name("   ")

    def test_non_string_rejected(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            normalize_name(123)  # type: ignore[arg-type]


class TrigramTests(unittest.TestCase):
    def test_identical(self) -> None:
        self.assertEqual(trigram_similarity("apple inc", "apple inc"), 1.0)

    def test_similar(self) -> None:
        self.assertGreater(trigram_similarity("apple inc", "apple incs"), 0.6)

    def test_disjoint(self) -> None:
        self.assertEqual(trigram_similarity("abc", "xyz"), 0.0)


class EditTests(unittest.TestCase):
    def test_identical(self) -> None:
        self.assertEqual(edit_similarity("apple", "apple"), 1.0)

    def test_one_edit(self) -> None:
        # "appl" vs "apple" = 1 insertion of length-5 -> 0.8
        self.assertAlmostEqual(edit_similarity("appl", "apple"), 0.8, places=6)

    def test_disjoint(self) -> None:
        self.assertEqual(edit_similarity("abc", "xyz"), 0.0)


class MatcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.matcher = FuzzyMatcher(
            catalog=("Apple Inc", "Microsoft Corp", "Samsung Electronics"),
            threshold=0.6,
        )

    def test_best_match(self) -> None:
        m = self.matcher.best_match("apple inc")
        self.assertIsNotNone(m)
        self.assertEqual(m.matched, "Apple Inc")
        self.assertGreaterEqual(m.score, 0.6)

    def test_fuzzy_variant_matches(self) -> None:
        m = self.matcher.best_match("Apple")
        self.assertIsNotNone(m)
        self.assertEqual(m.matched, "Apple Inc")

    def test_below_threshold_returns_none(self) -> None:
        m = self.matcher.best_match("zzz qqqq wxxxx")
        self.assertIsNone(m)

    def test_match_raises_when_none(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            self.matcher.match("zzz qqqq wxxxx")

    def test_accent_variant_matches(self) -> None:
        m = self.matcher.best_match("Café")  # not in catalog, should be low
        # Café is unrelated to the catalog; expect None at 0.6.
        self.assertIsNone(m)

    def test_score_all_sorted(self) -> None:
        scored = self.matcher.score_all("apple inc")
        self.assertEqual(scored[0][0], "Apple Inc")
        # sorted descending by score
        scores = [s for _, s in scored]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_edit_method(self) -> None:
        matcher = FuzzyMatcher(
            catalog=("Apple Inc", "Microsoft Corp"), threshold=0.4, method="edit",
        )
        m = matcher.best_match("apple")
        self.assertIsNotNone(m)
        self.assertEqual(m.matched, "Apple Inc")
        self.assertEqual(m.method, "edit")

    def test_combined_method(self) -> None:
        matcher = FuzzyMatcher(
            catalog=("Apple Inc", "Microsoft Corp"), threshold=0.6,
            method="combined",
        )
        m = matcher.best_match("Apple Inc")
        self.assertIsNotNone(m)
        self.assertEqual(m.matched, "Apple Inc")

    def test_invalid_method(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            FuzzyMatcher(catalog=("a",), method="bogus")

    def test_invalid_threshold(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            FuzzyMatcher(catalog=("a",), threshold=1.5)

    def test_empty_catalog_entry_rejected(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            FuzzyMatcher(catalog=("  ",))

    def test_result_validation(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            FuzzyMatch("q", "m", 1.5, "trigram")


class ReconcileTests(unittest.TestCase):
    def test_variants_collapse(self) -> None:
        result = reconcile(["Apple Inc", "apple inc.", "APPLE INC"])
        # All three normalize to the same string; each maps to one canonical.
        canonicals = set(result.values())
        self.assertEqual(len(canonicals), 1)
        self.assertEqual(result["Apple Inc"], "Apple Inc")
        self.assertEqual(result["APPLE INC"], "Apple Inc")

    def test_distinct_entities_stay_distinct(self) -> None:
        result = reconcile(["Apple Inc", "Microsoft Corp"])
        self.assertEqual(result["Apple Inc"], "Apple Inc")
        self.assertEqual(result["Microsoft Corp"], "Microsoft Corp")

    def test_typo_variant_collapses(self) -> None:
        # "Apple In." is a near-typo variant of "Apple Inc" (trigram ~0.73);
        # both collapse to one canonical at the default threshold.
        result = reconcile(["Apple Inc", "Apple In."])
        canonicals = set(result.values())
        self.assertEqual(len(canonicals), 1)
        self.assertEqual(result["Apple In."], "Apple Inc")

    def test_empty_rejected(self) -> None:
        with self.assertRaises(FuzzyMatchError):
            reconcile(())


if __name__ == "__main__":
    unittest.main()
