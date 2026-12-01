"""Tests for capri_runtime.diversity_consensus — the diversity-of-thought verifier.

Covers the soundness properties: majority decides status, diversity-aware
confidence (narrow vs broad support), never-inflate, ties downgrade, and
composition with self-consistency.
"""
from __future__ import annotations

import unittest

from capri_runtime.proof import (
    PARTIAL,
    REFUTED,
    VERIFIED,
    ProofClaim,
    ProofError,
    ProofReport,
    verify_claim,
    _report,
)
from capri_runtime.self_consistency import SelfConsistencyVerifier
from capri_runtime.diversity_consensus import (
    DiversityConsensusError,
    DiversityConsensusDetail,
    DiversityConsensusVerifier,
)


def make_claim(confidence: float = 0.9) -> ProofClaim:
    return ProofClaim(
        statement="the answer is 42", claim_type="numeric",
        confidence=confidence,
    )


class _ScriptedVerifier:
    """A verifier with a fixed name that returns a fixed report."""

    def __init__(self, name, status, score=0.9):
        self.name = name
        self._report = _report(make_claim(), name, status, score)

    def verify(self, claim, ctx):
        return self._report


def _verified(name, score=0.9):
    return _ScriptedVerifier(name, VERIFIED, score)


def _refuted(name, score=0.2):
    return _ScriptedVerifier(name, REFUTED, score)


class DiversityConsensusMajorityTests(unittest.TestCase):

    def test_majority_refuted(self):
        dc = DiversityConsensusVerifier([
            _verified("numeric"), _refuted("code"), _refuted("logical"),
        ])
        self.assertEqual(dc.verify(make_claim(), {}).status, REFUTED)

    def test_majority_verified_two_of_three(self):
        dc = DiversityConsensusVerifier([
            _verified("numeric"), _verified("code"), _refuted("logical"),
        ])
        self.assertEqual(dc.verify(make_claim(), {}).status, VERIFIED)

    def test_tie_downgrades_to_partial(self):
        dc = DiversityConsensusVerifier([
            _verified("numeric"), _refuted("code"),
        ])
        self.assertEqual(dc.verify(make_claim(), {}).status, PARTIAL)

    def test_single_verifier_passes_through(self):
        dc = DiversityConsensusVerifier([_verified("numeric")])
        self.assertEqual(dc.verify(make_claim(), {}).status, VERIFIED)


class DiversityConsensusConfidenceTests(unittest.TestCase):

    def test_narrow_support_capped_at_half(self):
        # Two verifiers that share the SAME name count as one perspective.
        dc = DiversityConsensusVerifier([
            _verified("numeric", 0.95), _verified("numeric", 0.95),
            _refuted("code"),
        ])
        report = dc.verify(make_claim(), {})
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(report.suggested_confidence, 0.5)  # narrow ceiling

    def test_broad_support_reaches_full_confidence(self):
        dc = DiversityConsensusVerifier([
            _verified("numeric", 0.95), _verified("code", 0.8),
            _refuted("logical"),
        ])
        report = dc.verify(make_claim(), {})
        self.assertEqual(report.status, VERIFIED)
        # Broad support: mean(0.95, 0.8), not capped at 0.5.
        self.assertAlmostEqual(report.suggested_confidence, 0.875)

    def test_narrow_support_never_inflate(self):
        claim = make_claim(confidence=0.3)
        dc = DiversityConsensusVerifier([_verified("numeric", 0.95)])
        report = dc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(report.suggested_confidence, 0.3)  # min(0.3, 0.5)

    def test_broad_support_never_inflate(self):
        claim = make_claim(confidence=0.3)
        dc = DiversityConsensusVerifier([
            _verified("numeric", 0.95), _verified("code", 0.95),
        ])
        report = dc.verify(claim, {})
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(report.suggested_confidence, 0.3)  # capped at claim

    def test_refuted_consensus_carries_no_confidence(self):
        dc = DiversityConsensusVerifier([
            _refuted("numeric"), _refuted("code"),
        ])
        report = dc.verify(make_claim(), {})
        self.assertEqual(report.status, REFUTED)
        self.assertEqual(report.suggested_confidence, 0.0)


class DiversityConsensusCompositionTests(unittest.TestCase):

    def test_composes_with_self_consistency(self):
        # Each diverse verifier is itself a self-consistency verifier.
        ensemble = DiversityConsensusVerifier([
            SelfConsistencyVerifier(_verified("numeric", 0.9), samples=3),
            SelfConsistencyVerifier(_verified("code", 0.8), samples=3),
        ])
        report = ensemble.verify(make_claim(), {})
        self.assertEqual(report.status, VERIFIED)
        self.assertAlmostEqual(report.suggested_confidence, 0.85)


class DiversityConsensusDetailTests(unittest.TestCase):

    def test_detailed_breakdown(self):
        dc = DiversityConsensusVerifier([
            _verified("numeric", 0.9), _verified("code", 0.7),
            _refuted("logical"),
        ])
        report, detail = dc.verify_detailed(make_claim(), {})
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(detail.verifier_count, 3)
        self.assertEqual(detail.distinct_verifiers_verified, 2)
        self.assertEqual(detail.majority_status, VERIFIED)
        self.assertIn((VERIFIED, 2), detail.status_counts)
        self.assertIn((REFUTED, 1), detail.status_counts)

    def test_detail_validation_rejects_bad_status(self):
        with self.assertRaises(DiversityConsensusError):
            DiversityConsensusDetail(
                verifier_count=3, status_counts=(("bogus", 3),),
                distinct_verifiers_verified=1, majority_status=VERIFIED,
                consensus_confidence=0.5,
            )


class DiversityConsensusValidationTests(unittest.TestCase):

    def test_empty_ensemble_rejected(self):
        with self.assertRaises(DiversityConsensusError):
            DiversityConsensusVerifier([])

    def test_non_callable_verifier_rejected(self):
        with self.assertRaises(DiversityConsensusError):
            DiversityConsensusVerifier([object()])

    def test_name_is_diversity_consensus(self):
        dc = DiversityConsensusVerifier([_verified("numeric")])
        self.assertEqual(dc.name, "diversity-consensus")


class VerifyClaimDiversityTests(unittest.TestCase):
    """Diversity consensus wired into the end-to-end verify_claim flow."""

    def test_verify_claim_diversity_consensus(self):
        claim = make_claim(confidence=0.9)
        ensemble = (_verified("numeric", 0.9), _verified("code", 0.8))
        report = verify_claim(claim, {}, verifiers=ensemble)
        self.assertEqual(report.status, VERIFIED)
        self.assertAlmostEqual(report.suggested_confidence, 0.85)

    def test_verify_claim_diversity_narrow_support_capped(self):
        claim = make_claim(confidence=0.9)
        # Two verifiers, same name -> narrow support -> capped at 0.5.
        ensemble = (_verified("numeric", 0.95), _verified("numeric", 0.95))
        report = verify_claim(claim, {}, verifiers=ensemble)
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(report.suggested_confidence, 0.5)

    def test_verify_claim_empty_ensemble_raises_proof_error(self):
        claim = make_claim()
        with self.assertRaises(ProofError):
            verify_claim(claim, {}, verifiers=())

    def test_verify_claim_self_consistency_still_wired(self):
        claim = ProofClaim(statement="42", claim_type="numeric",
                           confidence=0.9, subject="answer",
                           predicate="=", value="42")
        ctx = {"expected": 42.0, "independent": 42.0}
        report = verify_claim(claim, ctx, samples=3)
        self.assertEqual(report.status, VERIFIED)


if __name__ == "__main__":
    unittest.main()
