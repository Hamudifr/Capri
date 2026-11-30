"""Tests for S90 — fuzzing & security testing."""

from __future__ import annotations

import random
import unittest

from capri_runtime.fuzzing_security import (
    CorpusEntry,
    CoverageTracker,
    FuzzResult,
    FuzzingCampaign,
    FuzzingError,
    MutationEngine,
    mutate,
)


class TestMutation(unittest.TestCase):
    def test_mutate_changes(self) -> None:
        rng = random.Random(42)
        original = b"hello world"
        mutated = mutate(original, rng)
        # Repeated mutations eventually differ.
        seen = set()
        for _ in range(20):
            seen.add(mutate(original, rng))
        self.assertGreater(len(seen), 1)

    def test_empty_seed(self) -> None:
        rng = random.Random(0)
        out = mutate(b"", rng)
        self.assertEqual(len(out), 1)

    def test_engine(self) -> None:
        engine = MutationEngine()
        out = engine.mutate(b"abc", random.Random(1))
        self.assertIsInstance(out, bytes)


class TestCoverage(unittest.TestCase):
    def test_ratio(self) -> None:
        tracker = CoverageTracker()
        tracker.hit("a")
        tracker.hit("a")
        tracker.hit("b")
        self.assertEqual(tracker.coverage_ratio(3), 2 / 3)
        self.assertEqual(tracker.interesting(2), ["a"])


class TestCampaign(unittest.TestCase):
    def test_run_and_crash(self) -> None:
        campaign = FuzzingCampaign([b"seed", b"seed2"])
        rng = random.Random(7)
        results = campaign.run(200, rng)
        self.assertEqual(len(results), 200)
        self.assertEqual(campaign.runs, 200)
        report = campaign.campaign_report()
        self.assertIn("runs", report)
        self.assertGreaterEqual(report["corpus_size"], 2)

    def test_crash_input(self) -> None:
        campaign = FuzzingCampaign([b"\xde\xad"])
        results = campaign.run(100, random.Random(1))
        self.assertTrue(any(r.crash for r in results))
        self.assertTrue(campaign.crashes)

    def test_triage(self) -> None:
        campaign = FuzzingCampaign([b"seed"])
        result = FuzzResult(b"\xde\xad\xbe\xef")
        verdict = campaign.triage_crash(result)
        self.assertTrue(verdict.reproducible)
        self.assertEqual(verdict.crash_type, "crash")
        hang = FuzzResult(b"x" * 2048, hang=True)
        verdict2 = campaign.triage_crash(hang)
        self.assertEqual(verdict2.crash_type, "hang")

    def test_no_seeds(self) -> None:
        with self.assertRaises(FuzzingError):
            FuzzingCampaign([])

    def test_corpus_entry(self) -> None:
        entry = CorpusEntry("c1", b"data")
        self.assertEqual(entry.name, "c1")
        self.assertEqual(entry.data, b"data")


if __name__ == "__main__":
    unittest.main()
