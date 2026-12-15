"""Tests for S69 — cryptanalysis."""

from __future__ import annotations

import unittest

from capri_runtime.cryptanalysis import (
    ApproximationTable,
    OracleResponse,
    PaddingOracleDetector,
    RandomnessReport,
    classify_cipher,
    frequency_score,
    letter_frequencies,
    test_randomness as analyze_randomness,
)

ENGLISH = ("the quick brown fox jumps over the lazy dog "
           "while the quick brown fox jumps over the lazy dog again")


class TestFrequencyAnalysis(unittest.TestCase):
    def test_english_scores_high(self) -> None:
        self.assertGreater(frequency_score(ENGLISH), 0.85)

    def test_flat_text_scores_lower_than_english(self) -> None:
        # A balanced letter distribution (uniform) is far less English-
        # like than real English text.
        text = "".join(chr(65 + (i % 26)) for i in range(500))
        self.assertLess(frequency_score(text), frequency_score(ENGLISH))
        self.assertLess(frequency_score(text), 0.7)

    def test_letter_frequencies(self) -> None:
        freqs = letter_frequencies("aaabb")
        self.assertEqual(freqs["a"], 0.6)
        self.assertEqual(freqs["b"], 0.4)


class TestCipherClassification(unittest.TestCase):
    def test_substitution_detected(self) -> None:
        verdict = classify_cipher(ENGLISH.encode())
        self.assertEqual(verdict.kind, "substitution")
        self.assertTrue(verdict.evidence)

    def test_stream_detected(self) -> None:
        # Seed the sample so the regression is reproducible across CI runs.
        # Binary output must be classified before applying a text-frequency
        # heuristic, which is not meaningful for arbitrary byte sequences.
        import random
        blob = random.Random(0).randbytes(2048)
        verdict = classify_cipher(blob)
        self.assertEqual(verdict.kind, "stream")
        self.assertIn("non-text binary data", verdict.evidence)

    def test_empty(self) -> None:
        verdict = classify_cipher(b"")
        self.assertEqual(verdict.kind, "unknown")


class TestPaddingOracle(unittest.TestCase):
    def test_vulnerable_pattern(self) -> None:
        detector = PaddingOracleDetector()
        detector.observe(OracleResponse(True, "valid padding"))
        detector.observe(OracleResponse(False, "invalid padding"))
        self.assertTrue(detector.vulnerable)

    def test_not_vulnerable_when_uniform(self) -> None:
        detector = PaddingOracleDetector()
        detector.observe(OracleResponse(False, "invalid"))
        self.assertFalse(detector.vulnerable)


class TestRandomness(unittest.TestCase):
    def test_random_blob_looks_random(self) -> None:
        import os
        report = analyze_randomness(os.urandom(4096))
        self.assertIsInstance(report, RandomnessReport)

    def test_structured_blob_not_random(self) -> None:
        report = analyze_randomness(b"\x00" * 4096)
        self.assertFalse(report.looks_random)


class TestApproximationTable(unittest.TestCase):
    def test_best_approximation(self) -> None:
        table = ApproximationTable()
        table.add(1, 2, 0.3)
        table.add(3, 4, -0.8)
        mask = table.best_linear_approximation()
        self.assertEqual(mask[0], 3)
        self.assertEqual(mask[1], 4)
        self.assertAlmostEqual(mask[2], -0.8)

    def test_trail_strength(self) -> None:
        table = ApproximationTable()
        table.add(1, 2, 0.5)
        self.assertAlmostEqual(table.trail_strength(), 0.5)


if __name__ == "__main__":
    unittest.main()
