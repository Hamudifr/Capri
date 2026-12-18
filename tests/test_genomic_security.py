"""Tests for S178 genomic-data and bio-sequence security."""

import unittest

from capri_runtime.genomic_security import (
    GenomicError,
    GenomicOperation,
    GenomeSample,
    SequenceRecord,
    check_sample,
    check_sequence,
    score_genomic_risk,
)


class TestModel(unittest.TestCase):
    def test_sample(self):
        s = GenomeSample("s1", True, True, True, True)
        self.assertEqual(s.sample_id, "s1")

    def test_sample_requires_id(self):
        with self.assertRaises(GenomicError):
            GenomeSample("", True, True, True, True)

    def test_sequence(self):
        q = SequenceRecord("q1", True, True, True, True)
        self.assertEqual(q.sequence_id, "q1")

    def test_operation(self):
        s = GenomeSample("s1", True, True, True, True)
        q = SequenceRecord("q1", True, True, True, True)
        o = GenomicOperation("o1", s, q, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestSample(unittest.TestCase):
    def test_safe(self):
        v = check_sample(GenomeSample("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_consent_unverified(self):
        v = check_sample(GenomeSample("s1", False, True, True, True))
        self.assertIn("sample-consent-unverified", v.reasons)

    def test_access_uncontrolled(self):
        v = check_sample(GenomeSample("s1", True, False, True, True))
        self.assertIn("sample-access-uncontrolled", v.reasons)

    def test_not_deidentified(self):
        v = check_sample(GenomeSample("s1", True, True, False, True))
        self.assertIn("sample-not-deidentified", v.reasons)

    def test_custody_unverified(self):
        v = check_sample(GenomeSample("s1", True, True, True, False))
        self.assertIn("sample-custody-unverified", v.reasons)


class TestSequence(unittest.TestCase):
    def test_safe(self):
        v = check_sequence(SequenceRecord("q1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unlinked_sample(self):
        v = check_sequence(SequenceRecord("q1", False, True, True, True))
        self.assertIn("sequence-unlinked-sample", v.reasons)

    def test_instrument_unverified(self):
        v = check_sequence(SequenceRecord("q1", True, False, True, True))
        self.assertIn("sequence-instrument-unverified", v.reasons)

    def test_integrity_unchecked(self):
        v = check_sequence(SequenceRecord("q1", True, True, False, True))
        self.assertIn("sequence-integrity-unchecked", v.reasons)

    def test_access_uncontrolled(self):
        v = check_sequence(SequenceRecord("q1", True, True, True, False))
        self.assertIn("sequence-access-uncontrolled", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        s = GenomeSample("s1", True, True, True, True)
        q = SequenceRecord("q1", True, True, True, True)
        op = GenomicOperation("o1", s, q, True, True)
        return score_genomic_risk(op, check_sample(s), check_sequence(q))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_reidentification(self):
        s = GenomeSample("s1", True, True, True, True)
        q = SequenceRecord("q1", True, True, True, True)
        op = GenomicOperation("o1", s, q, True, True)
        r = score_genomic_risk(op, check_sample(s), check_sequence(q), True)
        self.assertIn("genomic-reidentification", r.factors)

    def test_bad_sample_sequence(self):
        s = GenomeSample("s1", False, False, False, False)
        q = SequenceRecord("q1", False, False, False, False)
        op = GenomicOperation("o1", s, q, False, False)
        r = score_genomic_risk(op, check_sample(s), check_sequence(q))
        self.assertIn("sample-consent-unverified", r.factors)
        self.assertIn("sequence-unlinked-sample", r.factors)
        self.assertIn("usage-scope-unrestricted", r.factors)
        self.assertIn("retention-noncompliant", r.factors)

    def test_critical(self):
        s = GenomeSample("s1", False, False, False, False)
        q = SequenceRecord("q1", False, False, False, False)
        op = GenomicOperation("o1", s, q, False, False)
        r = score_genomic_risk(op, check_sample(s), check_sequence(q), True)
        self.assertGreaterEqual(r.score, 70.0)
        self.assertEqual(r.level, "critical")


if __name__ == "__main__":
    unittest.main()
