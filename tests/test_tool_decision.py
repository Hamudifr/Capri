"""Tests for capri_runtime.tool_decision - search-first decision matrix."""
from __future__ import annotations

import unittest

from capri_runtime.tool_decision import (
    Decision,
    ToolCandidate,
    ToolDecision,
    ToolDecisionError,
    ToolDecisionLedger,
    decide,
)


def _cand(name="tool", kind="tool", fn=0.5, maint=0.5, comm=0.5, doc=0.5,
          license_ok=True, deps=0, exact=False):
    return ToolCandidate(name, kind, fn, maint, comm, doc, license_ok,
                         dependencies=deps, exact_match=exact)


class CandidateTests(unittest.TestCase):

    def test_valid(self) -> None:
        c = _cand()
        self.assertGreaterEqual(c.score(), 0.0)
        self.assertLessEqual(c.score(), 1.0)

    def test_invalid_name_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            _cand(name="")
        with self.assertRaises(ToolDecisionError):
            _cand(name="x" * 200)

    def test_invalid_score_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            _cand(fn=1.5)
        with self.assertRaises(ToolDecisionError):
            _cand(maint=-0.1)

    def test_invalid_license_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            _cand(license_ok="yes")

    def test_invalid_deps_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            _cand(deps=-1)


class DecideTests(unittest.TestCase):

    def test_adopt_exact_match(self) -> None:
        c = _cand("got", "http", 0.95, 0.9, 0.9, 0.9, True, 2, exact=True)
        d = decide("http client", (c,))
        self.assertIs(d.decision, Decision.ADOPT)
        self.assertEqual(d.chosen, "got")

    def test_extend_partial_match(self) -> None:
        c = _cand("httpx", "http", 0.75, 0.8, 0.8, 0.8)
        d = decide("http client", (c,))
        self.assertIs(d.decision, Decision.EXTEND)

    def test_compose_multiple_weak(self) -> None:
        c1 = _cand("a", "tool", 0.5, 0.5, 0.5, 0.5)
        c2 = _cand("b", "tool", 0.55, 0.5, 0.5, 0.5)
        d = decide("toolkit", (c1, c2))
        self.assertIs(d.decision, Decision.COMPOSE)

    def test_build_no_candidates(self) -> None:
        d = decide("need", ())
        self.assertIs(d.decision, Decision.BUILD)
        self.assertEqual(d.candidates_evaluated, 0)

    def test_build_unlicensed_only(self) -> None:
        c = _cand("gpl", "tool", 0.9, 0.9, 0.9, 0.9, False, 0, exact=True)
        d = decide("need", (c,))
        self.assertIs(d.decision, Decision.BUILD)

    def test_build_single_weak(self) -> None:
        c = _cand("tiny", "tool", 0.2, 0.2, 0.2, 0.2)
        d = decide("need", (c,))
        self.assertIs(d.decision, Decision.BUILD)
        self.assertEqual(d.chosen, "tiny")

    def test_best_candidate_chosen(self) -> None:
        c1 = _cand("weak", "tool", 0.4, 0.4, 0.4, 0.4)
        c2 = _cand("strong", "tool", 0.8, 0.8, 0.8, 0.8)
        d = decide("need", (c1, c2))
        self.assertEqual(d.chosen, "strong")

    def test_invalid_need_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            decide("", (_cand(),))

    def test_invalid_candidates_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            decide("need", "not-a-tuple")
        with self.assertRaises(ToolDecisionError):
            decide("need", (_cand(), "not-a-candidate"))


class ToolDecisionTests(unittest.TestCase):

    def test_valid(self) -> None:
        d = ToolDecision("need", Decision.ADOPT, "reason", 0.8, 1, "got")
        self.assertEqual(d.need, "need")

    def test_invalid_decision_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            ToolDecision("need", "adopt", "reason", 0.8, 1, "got")


class LedgerTests(unittest.TestCase):

    def test_record_and_retrieve(self) -> None:
        led = ToolDecisionLedger(max_size=4)
        c = _cand("httpx", "http", 0.75, 0.8, 0.8, 0.8)
        d = led.record("http client", (c,))
        self.assertIs(d.decision, Decision.EXTEND)
        self.assertEqual(led.count(), 1)
        self.assertEqual(led.for_need("http client"), (d,))
        self.assertEqual(led.for_need("other"), ())

    def test_bounded_fifo(self) -> None:
        led = ToolDecisionLedger(max_size=3)
        c = _cand()
        for i in range(5):
            led.record(f"need{i}", (c,))
        self.assertEqual(led.count(), 3)
        self.assertEqual([d.need for d in led.all()], ["need2", "need3", "need4"])

    def test_invalid_max_size_rejected(self) -> None:
        with self.assertRaises(ToolDecisionError):
            ToolDecisionLedger(max_size=0)
        with self.assertRaises(ToolDecisionError):
            ToolDecisionLedger(max_size=100)


if __name__ == "__main__":
    unittest.main()
