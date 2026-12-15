"""Tests for S204 judicial/court-system security."""

import unittest

from capri_runtime.judicial_security import (
    CaseDocket,
    JudicialError,
    JudicialOperation,
    HearingSession,
    check_docket,
    check_hearing,
    score_judicial_risk,
)


class TestModel(unittest.TestCase):
    def test_docket(self):
        d = CaseDocket("d1", True, True, True, True)
        self.assertEqual(d.docket_id, "d1")

    def test_docket_requires_id(self):
        with self.assertRaises(JudicialError):
            CaseDocket("", True, True, True, True)

    def test_hearing(self):
        h = HearingSession("h1", True, True, True, True)
        self.assertEqual(h.hearing_id, "h1")

    def test_operation(self):
        d = CaseDocket("d1", True, True, True, True)
        h = HearingSession("h1", True, True, True, True)
        o = JudicialOperation("o1", d, h, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestDocket(unittest.TestCase):
    def test_safe(self):
        v = check_docket(CaseDocket("d1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_integrity_unverified(self):
        v = check_docket(CaseDocket("d1", False, True, True, True))
        self.assertIn("docket-integrity-unverified", v.reasons)

    def test_access_unrestricted(self):
        v = check_docket(CaseDocket("d1", True, False, True, True))
        self.assertIn("docket-access-unrestricted", v.reasons)

    def test_not_audited(self):
        v = check_docket(CaseDocket("d1", True, True, False, True))
        self.assertIn("docket-not-audited", v.reasons)

    def test_confidentiality_unprotected(self):
        v = check_docket(CaseDocket("d1", True, True, True, False))
        self.assertIn("docket-confidentiality-unprotected", v.reasons)


class TestHearing(unittest.TestCase):
    def test_safe(self):
        v = check_hearing(HearingSession("h1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_proceeding_unverified(self):
        v = check_hearing(HearingSession("h1", False, True, True, True))
        self.assertIn("proceeding-integrity-unverified", v.reasons)

    def test_recording_unsecured(self):
        v = check_hearing(HearingSession("h1", True, False, True, True))
        self.assertIn("hearing-recording-unsecured", v.reasons)

    def test_participant_uncontrolled(self):
        v = check_hearing(HearingSession("h1", True, True, False, True))
        self.assertIn("participant-access-uncontrolled", v.reasons)

    def test_ruling_unchecked(self):
        v = check_hearing(HearingSession("h1", True, True, True, False))
        self.assertIn("ruling-integrity-unchecked", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        d = CaseDocket("d1", True, True, True, True)
        h = HearingSession("h1", True, True, True, True)
        op = JudicialOperation("o1", d, h, True, True)
        return score_judicial_risk(op, check_docket(d), check_hearing(h))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_tampering(self):
        d = CaseDocket("d1", True, True, True, True)
        h = HearingSession("h1", True, True, True, True)
        op = JudicialOperation("o1", d, h, True, True)
        risk = score_judicial_risk(op, check_docket(d), check_hearing(h),
                                   True)
        self.assertIn("judicial-record-tampering", risk.factors)

    def test_bad_docket_hearing(self):
        d = CaseDocket("d1", False, False, False, False)
        h = HearingSession("h1", False, False, False, False)
        op = JudicialOperation("o1", d, h, False, False)
        risk = score_judicial_risk(op, check_docket(d), check_hearing(h))
        self.assertIn("docket-integrity-unverified", risk.factors)
        self.assertIn("proceeding-integrity-unverified", risk.factors)
        self.assertIn("officer-credentials-unverified", risk.factors)
        self.assertIn("public-record-integrity-unchecked", risk.factors)

    def test_critical(self):
        d = CaseDocket("d1", False, False, False, False)
        h = HearingSession("h1", False, False, False, False)
        op = JudicialOperation("o1", d, h, False, False)
        risk = score_judicial_risk(op, check_docket(d), check_hearing(h),
                                   True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
