"""Tests for capri_runtime.proof — the proof-carrying verification layer."""

import unittest

from capri_runtime.fact_extraction import FactLedger, extract_from_structured
from capri_runtime.proof import (
    CLAIM_TYPES,
    CodeInvariantVerifier,
    FactConsistencyVerifier,
    NumericProofVerifier,
    ProofClaim,
    ProofError,
    ProofReport,
    ProofVerifierRegistry,
    REFUTED,
    VERIFIED,
    PARTIAL,
    UNVERIFIABLE,
    proof_id_for,
    verify_claim,
)


def make_claim(**overrides) -> ProofClaim:
    base = dict(
        statement="Capri is a runtime",
        claim_type="logical",
        confidence=0.8,
        source="agent",
        subject="Capri",
        predicate="is",
        value="a runtime",
    )
    base.update(overrides)
    return ProofClaim(**base)


class ProofClaimValidationTests(unittest.TestCase):
    def test_deterministic_id(self):
        c1 = make_claim()
        c2 = make_claim()
        self.assertTrue(c1.claim_id)
        self.assertEqual(c1.claim_id, c2.claim_id)
        self.assertEqual(proof_id_for("Capri is a runtime"), c1.claim_id)

    def test_explicit_id_preserved(self):
        self.assertEqual(make_claim(claim_id="proof.x").claim_id, "proof.x")

    def test_claim_type_vocabulary(self):
        for t in CLAIM_TYPES:
            self.assertEqual(make_claim(claim_type=t).claim_type, t)
        with self.assertRaises(ProofError):
            make_claim(claim_type="bogus")

    def test_confidence_bounds(self):
        with self.assertRaises(ProofError):
            make_claim(confidence=2.0)
        with self.assertRaises(ProofError):
            make_claim(confidence=True)

    def test_surrogate_rejected(self):
        with self.assertRaises(ProofError):
            make_claim(statement="bad \ud800 claim")

    def test_bounded_evidence(self):
        with self.assertRaises(ProofError):
            make_claim(evidence=("x",) * 30)


class ReportTests(unittest.TestCase):
    def test_never_inflates_confidence(self):
        claim = make_claim(confidence=0.9)
        # A fully verified numeric claim caps suggested at the claim's confidence.
        report = NumericProofVerifier().verify(
            ProofClaim(statement="v", claim_type="numeric", confidence=0.9),
            {"expected": 1.0, "independent": 1.0},
        )
        self.assertEqual(report.status, VERIFIED)
        self.assertLessEqual(report.suggested_confidence, 0.9)

    def test_refuted_caps_low(self):
        report = NumericProofVerifier().verify(
            ProofClaim(statement="v", claim_type="numeric", confidence=0.95),
            {"expected": 1.0, "independent": 2.0, "tolerance": 1e-9},
        )
        self.assertEqual(report.status, REFUTED)
        self.assertLessEqual(report.suggested_confidence, 0.1)

    def test_passed_property(self):
        ok = NumericProofVerifier().verify(
            ProofClaim(statement="v", claim_type="numeric", confidence=0.5),
            {"expected": 1.0, "independent": 1.0},
        )
        self.assertTrue(ok.passed)
        bad = NumericProofVerifier().verify(
            ProofClaim(statement="v", claim_type="numeric", confidence=0.5),
            {"expected": 1.0, "independent": 9.0},
        )
        self.assertFalse(bad.passed)


class NumericVerifierTests(unittest.TestCase):
    def test_agreement_verifies(self):
        report = NumericProofVerifier().verify(
            make_claim(claim_type="numeric", statement="2+2=4", value="4"),
            {"expected": 4.0, "independent": 4.0},
        )
        self.assertEqual(report.status, VERIFIED)

    def test_disagreement_refutes(self):
        report = NumericProofVerifier().verify(
            make_claim(claim_type="numeric", statement="2+2=5"),
            {"expected": 5.0, "independent": 4.0},
        )
        self.assertEqual(report.status, REFUTED)
        self.assertTrue(report.problems)

    def test_within_tolerance_verifies(self):
        report = NumericProofVerifier().verify(
            make_claim(claim_type="numeric", statement="x"),
            {"expected": 1.0, "independent": 1.0 + 1e-12, "tolerance": 1e-9},
        )
        self.assertEqual(report.status, VERIFIED)

    def test_missing_evidence_unverifiable(self):
        report = NumericProofVerifier().verify(
            make_claim(claim_type="numeric", statement="x"), {"expected": 1.0}
        )
        self.assertEqual(report.status, UNVERIFIABLE)


class CodeVerifierTests(unittest.TestCase):
    SRC = "import os\n\ndef run():\n    return 1\n"

    def test_all_invariants_hold(self):
        report = CodeInvariantVerifier().verify(
            make_claim(claim_type="code", statement="run exists"),
            {"source": self.SRC, "functions": ["run"], "imports": ["import os"]},
        )
        self.assertEqual(report.status, VERIFIED)

    def test_missing_function_partial(self):
        report = CodeInvariantVerifier().verify(
            make_claim(claim_type="code", statement="run and jump exist"),
            {"source": self.SRC, "functions": ["run", "jump"]},
        )
        self.assertEqual(report.status, PARTIAL)
        self.assertTrue(any("jump" in p for p in report.problems))

    def test_forbidden_marker_refutes(self):
        report = CodeInvariantVerifier().verify(
            make_claim(claim_type="code", statement="clean code"),
            {"source": self.SRC + "\n# TODO: fix", "forbidden": ["TODO"]},
        )
        self.assertEqual(report.status, REFUTED)

    def test_no_invariants_unverifiable(self):
        report = CodeInvariantVerifier().verify(
            make_claim(claim_type="code", statement="x"), {"source": self.SRC}
        )
        self.assertEqual(report.status, UNVERIFIABLE)


class FactConsistencyTests(unittest.TestCase):
    def _ledger(self):
        ledger = FactLedger()
        ledger.add(extract_from_structured(
            {"subject": "Capri", "predicate": "is", "value": "a runtime"},
            source="https://capri.example", confidence=0.9,
        ))
        return ledger

    def test_matching_fact_verifies(self):
        report = FactConsistencyVerifier().verify(
            make_claim(value="a runtime"), {"ledger": self._ledger()}
        )
        self.assertEqual(report.status, VERIFIED)
        self.assertTrue(report.evidence_used)

    def test_contradicting_fact_refutes(self):
        report = FactConsistencyVerifier().verify(
            make_claim(value="a library"), {"ledger": self._ledger()}
        )
        self.assertEqual(report.status, REFUTED)
        self.assertTrue(report.problems)

    def test_no_known_fact_unverifiable(self):
        report = FactConsistencyVerifier().verify(
            make_claim(subject="Nope", predicate="is", value="x"),
            {"ledger": self._ledger()},
        )
        self.assertEqual(report.status, UNVERIFIABLE)

    def test_missing_subject_unverifiable(self):
        report = FactConsistencyVerifier().verify(
            make_claim(subject="", predicate=""), {"ledger": self._ledger()}
        )
        self.assertEqual(report.status, UNVERIFIABLE)

    def test_missing_ledger_unverifiable(self):
        report = FactConsistencyVerifier().verify(
            make_claim(), {"ledger": None}
        )
        self.assertEqual(report.status, UNVERIFIABLE)


class RegistryTests(unittest.TestCase):
    def test_verify_routes_to_verifier(self):
        registry = ProofVerifierRegistry()
        report = registry.verify(
            ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.8),
            {"expected": 4.0, "independent": 4.0},
        )
        self.assertEqual(report.status, VERIFIED)
        self.assertEqual(report.verifier_name, "numeric")

    def test_unknown_type_unverifiable(self):
        registry = ProofVerifierRegistry()
        # Manually register-less path: a type with no verifier.
        registry._verifiers.pop("code")
        report = registry.verify(
            make_claim(claim_type="code"), {"source": ""}
        )
        self.assertEqual(report.status, UNVERIFIABLE)

    def test_verify_claim_helper(self):
        report = verify_claim(
            ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.7),
            {"expected": 4.0, "independent": 4.0},
        )
        self.assertEqual(report.status, VERIFIED)

    def test_verify_claim_rejects_non_claim(self):
        with self.assertRaises(ProofError):
            verify_claim("not a claim", {})  # type: ignore[arg-type]


class ConformalCalibrationGateTests(unittest.TestCase):
    """The risk-controlled trust gate applied by verify_claim."""

    def _overconfident_calibrator(self):
        # History: verdicts at confidence 0.9 are right only 60% of the time,
        # so 0.9 is not trustworthy at the 10% risk level.
        from capri_runtime.conformal_calibration import ConformalCalibrator
        cal = ConformalCalibrator(risk_level=0.10)
        for _ in range(6):
            cal.record(0.9, True)
        for _ in range(4):
            cal.record(0.9, False)
        return cal

    def test_untrusted_positive_verdict_downgraded(self):
        cal = self._overconfident_calibrator()
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              calibrator=cal)
        self.assertEqual(report.status, UNVERIFIABLE)
        self.assertTrue(any("not trusted" in p for p in report.problems))

    def test_trusted_positive_verdict_passes(self):
        cal = self._overconfident_calibrator()
        # Confidence 1.0 is the maximum and stays trusted even under an
        # overconfident history.
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=1.0)
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              calibrator=cal)
        self.assertEqual(report.status, VERIFIED)

    def test_refuted_verdict_not_gated(self):
        cal = self._overconfident_calibrator()
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        report = verify_claim(claim, {"expected": 5.0, "independent": 4.0},
                              calibrator=cal)
        self.assertEqual(report.status, REFUTED)

    def test_no_calibrator_unchanged(self):
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0})
        self.assertEqual(report.status, VERIFIED)

    def test_uncalibrated_calibrator_passes_through(self):
        from capri_runtime.conformal_calibration import ConformalCalibrator
        cal = ConformalCalibrator(risk_level=0.10)  # no history yet
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              calibrator=cal)
        self.assertEqual(report.status, VERIFIED)

    def test_bad_calibrator_type_raises(self):
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        with self.assertRaises(ProofError):
            verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                         calibrator="not-a-calibrator")

    def test_gate_composes_with_self_consistency(self):
        cal = self._overconfident_calibrator()
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              samples=3, calibrator=cal)
        # Self-consistency still VERIFIES (all samples agree), but the
        # calibrated gate downgrades the untrusted confidence.
        self.assertEqual(report.status, UNVERIFIABLE)


class EvidenceObligationGateTests(unittest.TestCase):
    """The fail-closed evidence-obligation gate applied by verify_claim."""

    def _claim(self, **kw):
        base = dict(statement="2+2=4", claim_type="numeric", confidence=1.0,
                    evidence=("independent",))
        base.update(kw)
        return ProofClaim(**base)

    def test_all_must_discharged_stays_verified(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, RECORD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="independent", basis=RECORD)])
        self.assertEqual(report.status, VERIFIED)

    def test_unmet_must_record_folds_to_partial(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, RECORD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="missing", basis=RECORD)])
        self.assertEqual(report.status, PARTIAL)
        self.assertTrue(any("unmet MUST" in p for p in report.problems))

    def test_world_must_without_world_check_folds(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, WORLD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="delivered", basis=WORLD)])
        self.assertEqual(report.status, PARTIAL)

    def test_world_must_confirmed_by_world_check_stays_verified(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, WORLD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="delivered", basis=WORLD)],
                              world_check=lambda ob: True)
        self.assertEqual(report.status, VERIFIED)

    def test_world_must_refuted_by_world_check_folds(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, WORLD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="delivered", basis=WORLD)],
                              world_check=lambda ob: False)
        self.assertEqual(report.status, PARTIAL)

    def test_should_obligation_unmet_does_not_fold(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, RECORD, SHOULD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="advisory", basis=RECORD, severity=SHOULD)])
        self.assertEqual(report.status, VERIFIED)

    def test_refuted_verdict_not_gated(self):
        from capri_runtime.evidence_obligations import EvidenceObligation, RECORD
        claim = self._claim()
        report = verify_claim(claim, {"expected": 5.0, "independent": 4.0},
                              obligations=[EvidenceObligation(condition="missing", basis=RECORD)])
        self.assertEqual(report.status, REFUTED)

    def test_no_obligations_unchanged(self):
        claim = self._claim()
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0})
        self.assertEqual(report.status, VERIFIED)

    def test_bad_obligations_raises_proof_error(self):
        claim = self._claim()
        with self.assertRaises(ProofError):
            verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                         obligations="not-obligations")

    def test_composes_with_conformal_calibration(self):
        from capri_runtime.conformal_calibration import ConformalCalibrator
        from capri_runtime.evidence_obligations import EvidenceObligation, RECORD
        cal = ConformalCalibrator(risk_level=0.10)
        for _ in range(6):
            cal.record(0.9, True)
        for _ in range(4):
            cal.record(0.9, False)
        claim = ProofClaim(statement="2+2=4", claim_type="numeric", confidence=0.9)
        # Obligations fold VERIFIED -> PARTIAL; conformal then folds the
        # untrusted PARTIAL -> UNVERIFIABLE.
        report = verify_claim(claim, {"expected": 4.0, "independent": 4.0},
                              calibrator=cal,
                              obligations=[EvidenceObligation(condition="missing", basis=RECORD)])
        self.assertEqual(report.status, UNVERIFIABLE)


if __name__ == "__main__":
    unittest.main()
