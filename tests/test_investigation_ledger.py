"""Tests for capri_runtime.investigation_ledger - OSINT two-record system."""
from __future__ import annotations

import unittest

from capri_runtime.investigation_ledger import (
    Evidence,
    EvidenceStatus,
    Hypothesis,
    HypothesisStatus,
    InvestigationCase,
    InvestigationError,
)


class EvidenceTests(unittest.TestCase):

    def test_valid(self) -> None:
        ev = Evidence("e1", "source", "2026-01-01", "note", EvidenceStatus.PROCESSED)
        self.assertEqual(ev.evidence_id, "e1")

    def test_invalid_id_rejected(self) -> None:
        with self.assertRaises(InvestigationError):
            Evidence("", "source", "", "", EvidenceStatus.PROCESSED)

    def test_invalid_status_rejected(self) -> None:
        with self.assertRaises(InvestigationError):
            Evidence("e1", "s", "", "", "processed")


class HypothesisTests(unittest.TestCase):

    def test_valid(self) -> None:
        h = Hypothesis("h1", "claim", HypothesisStatus.OPEN, 0.5, (), (), "falsifier")
        self.assertEqual(h.claim, "claim")

    def test_invalid_confidence_rejected(self) -> None:
        with self.assertRaises(InvestigationError):
            Hypothesis("h1", "claim", HypothesisStatus.OPEN, 1.5, (), (), "")

    def test_invalid_support_rejected(self) -> None:
        with self.assertRaises(InvestigationError):
            Hypothesis("h1", "claim", HypothesisStatus.OPEN, 0.5, "e1", (), "")


class CaseTests(unittest.TestCase):

    def setUp(self) -> None:
        self.case = InvestigationCase("case-1", "Where was the photo taken?")

    def test_add_evidence_and_hypothesis(self) -> None:
        ev = self.case.add_evidence("e1", "metadata")
        self.assertIs(ev.status, EvidenceStatus.UNPROCESSED)
        h = self.case.add_hypothesis("h1", "at the pier", falsifier="coords differ")
        self.assertIs(h.status, HypothesisStatus.OPEN)
        self.assertEqual(len(self.case.evidence_all()), 1)
        self.assertEqual(len(self.case.hypotheses()), 1)

    def test_duplicate_ids_rejected(self) -> None:
        self.case.add_evidence("e1", "src")
        with self.assertRaises(InvestigationError):
            self.case.add_evidence("e1", "src2")
        self.case.add_hypothesis("h1", "claim")
        with self.assertRaises(InvestigationError):
            self.case.add_hypothesis("h1", "claim2")

    def test_support_and_contradiction_linkage(self) -> None:
        self.case.add_evidence("e1", "s1")
        self.case.add_evidence("e2", "s2")
        self.case.add_evidence("e3", "s3")
        self.case.add_hypothesis("h1", "claim")
        self.case.add_support("e1", "h1")
        self.case.add_support("e2", "h1")
        self.case.add_contradiction("e3", "h1")
        h = self.case.hypothesis("h1")
        self.assertEqual(h.support, ("e1", "e2"))
        self.assertEqual(h.contrad, ("e3",))

    def test_status_transitions_and_verdicts(self) -> None:
        self.case.add_hypothesis("h1", "claim one")
        self.case.add_hypothesis("h2", "claim two")
        self.case.verify("h1")
        self.case.falsify("h2")
        verdicts = self.case.verdicts()
        self.assertEqual(
            {v.hypothesis_id: v.status for v in verdicts},
            {"h1": HypothesisStatus.VERIFIED, "h2": HypothesisStatus.CONTRADICTED},
        )

    def test_blocked_evidence_does_not_change_hypothesis_status(self) -> None:
        case = InvestigationCase("c", "who owns the domain?")
        case.add_evidence("b1", "WHOIS", status=EvidenceStatus.BLOCKED)
        h = case.add_hypothesis("H", "privacy proxy")
        self.assertIs(h.status, HypothesisStatus.OPEN)

    def test_bounded_fifo_eviction(self) -> None:
        case = InvestigationCase("c", "q", max_evidence=2, max_hypotheses=2)
        for i in range(4):
            case.add_evidence(f"ev{i}", f"src{i}")
            case.add_hypothesis(f"hy{i}", f"claim {i}")
        self.assertEqual([e.evidence_id for e in case.evidence_all()], ["ev2", "ev3"])
        self.assertEqual([h.hypothesis_id for h in case.hypotheses()], ["hy2", "hy3"])

    def test_evicted_evidence_dropped_from_support(self) -> None:
        case = InvestigationCase("c", "q", max_evidence=1)
        case.add_evidence("x1", "s1")
        case.add_hypothesis("H", "claim")
        case.add_support("x1", "H")
        self.assertEqual(case.hypothesis("H").support, ("x1",))
        case.add_evidence("x2", "s2")  # evicts x1
        self.assertEqual(case.hypothesis("H").support, ())

    def test_missing_ids_rejected(self) -> None:
        self.case.add_hypothesis("h1", "claim")
        with self.assertRaises(InvestigationError):
            self.case.add_support("missing", "h1")
        with self.assertRaises(InvestigationError):
            self.case.add_support("missing", "h1")
        self.case.add_evidence("e1", "src")
        with self.assertRaises(InvestigationError):
            self.case.add_support("e1", "missing")
        with self.assertRaises(InvestigationError):
            self.case.evidence("missing")
        with self.assertRaises(InvestigationError):
            self.case.hypothesis("missing")

    def test_invalid_bounds_rejected(self) -> None:
        with self.assertRaises(InvestigationError):
            InvestigationCase("c", "q", max_evidence=0)
        with self.assertRaises(InvestigationError):
            InvestigationCase("c", "q", max_hypotheses=200)


if __name__ == "__main__":
    unittest.main()
