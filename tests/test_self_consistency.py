"""Tests for capri_runtime.self_consistency — the self-consistency verifier.

Covers the soundness properties: majority decides, ties/minority downgrade,
never-inflate, single-sample, and the detailed breakdown.
"""
from __future__ import annotations

import unittest

from capri_runtime.proof import (
    PARTIAL,
    REFUTED,
    UNVERIFIABLE,
    VERIFIED,
    ProofClaim,
    ProofError,
    ProofReport,
    verify_claim,
    _report,
)
from capri_runtime.self_consistency import (
    SelfConsistencyError,
    SelfConsistencyDetail,
    SelfConsistencyVerifier,
)


def make_claim(confidence: float = 0.9) -> ProofClaim:
    return ProofClaim(
        statement="the answer is 42", claim_type="numeric",
        confidence=confidence,
    )


class _ScriptedVerifier:
    """A verifier that returns a fixed sequence of reports across calls."""

    def __init__(self, reports):
        self._reports = list(reports)
        self._i = 0
        self.name = "scripted"

    def verify(self, claim, ctx):
        report = self._reports[self._i % len(self._reports)]
        self._i += 1
        return report


def _report_for(claim, status, score=0.8):
    return _report(claim, "scripted", status, score)


class SelfConsistencyMajorityTests(unittest.TestCase):

    def test_majority_verified_returns_verified(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED), _report_for(claim, VERIFIED),
            _report_for(claim, REFUTED),
        ]), samples=3)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)

    def test_majority_refuted_returns_refuted(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, REFUTED), _report_for(claim, REFUTED),
            _report_for(claim, VERIFIED),
        ]), samples=3)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, REFUTED)

    def test_exact_tie_downgrades_to_partial(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED), _report_for(claim, REFUTED),
        ]), samples=2)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, PARTIAL)

    def test_two_of_four_no_strict_majority_downgrades(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED), _report_for(claim, REFUTED),
            _report_for(claim, VERIFIED), _report_for(claim, REFUTED),
        ]), samples=4)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, PARTIAL)

    def test_minority_with_unverifiable_downgrades(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED), _report_for(claim, REFUTED),
            _report_for(claim, VERIFIED), _report_for(claim, UNVERIFIABLE),
        ]), samples=4)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, PARTIAL)

    def test_three_of_four_strict_majority_verified(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED), _report_for(claim, REFUTED),
            _report_for(claim, VERIFIED), _report_for(claim, VERIFIED),
        ]), samples=4)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)


class SelfConsistencyConfidenceTests(unittest.TestCase):

    def test_confidence_is_mean_of_verified_scores(self):
        claim = make_claim(confidence=0.9)
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED, 0.6), _report_for(claim, VERIFIED, 0.8),
            _report_for(claim, REFUTED, 0.2),
        ]), samples=3)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)
        self.assertAlmostEqual(report.suggested_confidence, 0.7)  # mean(0.6, 0.8)

    def test_refuted_consensus_carries_no_confidence(self):
        claim = make_claim(confidence=0.9)
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, REFUTED, 0.2), _report_for(claim, REFUTED, 0.2),
        ]), samples=2)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, REFUTED)
        self.assertEqual(report.suggested_confidence, 0.0)

    def test_never_inflate_caps_at_claim_confidence(self):
        claim = make_claim(confidence=0.3)
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED, 0.95),
            _report_for(claim, VERIFIED, 0.95),
            _report_for(claim, VERIFIED, 0.95),
        ]), samples=3)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(report.suggested_confidence, 0.3)  # capped, not 0.95

    def test_single_sample_passes_through(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(
            _ScriptedVerifier([_report_for(claim, VERIFIED)]), samples=1)
        report = sc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)


class SelfConsistencyDetailTests(unittest.TestCase):

    def test_detailed_breakdown(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(_ScriptedVerifier([
            _report_for(claim, VERIFIED, 0.7), _report_for(claim, REFUTED),
            _report_for(claim, VERIFIED, 0.9),
        ]), samples=3)
        report, detail = sc.verify_detailed(claim, {})
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(detail.samples, 3)
        self.assertEqual(detail.majority_status, VERIFIED)
        self.assertIn((VERIFIED, 2), detail.status_counts)
        self.assertIn((REFUTED, 1), detail.status_counts)
        self.assertAlmostEqual(detail.verified_share, 2 / 3)
        self.assertEqual(detail.verified_sample_scores, (0.7, 0.9))

    def test_detail_validation_rejects_bad_status(self):
        with self.assertRaises(SelfConsistencyError):
            SelfConsistencyDetail(
                samples=3, status_counts=(("bogus", 3),),
                majority_status=VERIFIED,
                verified_sample_scores=(), consensus_confidence=0.5,
            )


class SelfConsistencyValidationTests(unittest.TestCase):

    def test_invalid_samples_rejected(self):
        with self.assertRaises(SelfConsistencyError):
            SelfConsistencyVerifier(lambda c, ctx: None, samples=0)
        with self.assertRaises(SelfConsistencyError):
            SelfConsistencyVerifier(lambda c, ctx: None, samples=100)

    def test_invalid_verifier_rejected(self):
        sc = SelfConsistencyVerifier(lambda c, ctx: None, samples=2)
        with self.assertRaises(SelfConsistencyError):
            sc.verify(make_claim(), {})  # returns None, not a ProofReport

    def test_name_includes_inner(self):
        claim = make_claim()
        sc = SelfConsistencyVerifier(
            _ScriptedVerifier([_report_for(claim, VERIFIED)]), samples=1)
        self.assertEqual(sc.name, "self-consistency:scripted")


class VerifyClaimConsensusTests(unittest.TestCase):
    """Self-consistency wired into the end-to-end verify_claim flow."""

    def test_verify_claim_single_pass_default(self):
        claim = ProofClaim(statement="42", claim_type="numeric",
                           confidence=0.9, subject="answer",
                           predicate="=", value="42")
        ctx = {"expected": 42.0, "independent": 42.0}
        self.assertEqual(verify_claim(claim, ctx).status, VERIFIED)

    def test_verify_claim_consensus_mode(self):
        claim = ProofClaim(statement="42", claim_type="numeric",
                           confidence=0.9, subject="answer",
                           predicate="=", value="42")
        ctx = {"expected": 42.0, "independent": 42.0}
        report = verify_claim(claim, ctx, samples=3)
        self.assertEqual(report.status, VERIFIED)

    def test_verify_claim_consensus_refutes_mismatch(self):
        claim = ProofClaim(statement="42", claim_type="numeric",
                           confidence=0.9, subject="answer",
                           predicate="=", value="42")
        ctx = {"expected": 42.0, "independent": 99.0}
        report = verify_claim(claim, ctx, samples=3)
        self.assertEqual(report.status, REFUTED)

    def test_verify_claim_invalid_samples_raises_proof_error(self):
        claim = ProofClaim(statement="42", claim_type="numeric",
                           confidence=0.9, subject="answer",
                           predicate="=", value="42")
        ctx = {"expected": 42.0, "independent": 42.0}
        with self.assertRaises(ProofError):
            verify_claim(claim, ctx, samples=0)


if __name__ == "__main__":
    unittest.main()
