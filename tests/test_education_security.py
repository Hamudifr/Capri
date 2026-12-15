"""Tests for S197 education/academic-institution security."""

import unittest

from capri_runtime.education_security import (
    EducationError,
    EducationOperation,
    ResearchData,
    StudentRecord,
    check_research,
    check_student,
    score_education_risk,
)


class TestModel(unittest.TestCase):
    def test_student(self):
        s = StudentRecord("s1", True, True, True, True)
        self.assertEqual(s.record_id, "s1")

    def test_student_requires_id(self):
        with self.assertRaises(EducationError):
            StudentRecord("", True, True, True, True)

    def test_research(self):
        r = ResearchData("r1", True, True, True, True)
        self.assertEqual(r.data_id, "r1")

    def test_operation(self):
        s = StudentRecord("s1", True, True, True, True)
        r = ResearchData("r1", True, True, True, True)
        o = EducationOperation("o1", s, r, True, True)
        self.assertEqual(o.operation_id, "o1")


class TestStudent(unittest.TestCase):
    def test_safe(self):
        v = check_student(StudentRecord("s1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_unencrypted(self):
        v = check_student(StudentRecord("s1", False, True, True, True))
        self.assertIn("student-record-unencrypted", v.reasons)

    def test_access_unrestricted(self):
        v = check_student(StudentRecord("s1", True, False, True, True))
        self.assertIn("student-record-access-unrestricted", v.reasons)

    def test_integrity_unverified(self):
        v = check_student(StudentRecord("s1", True, True, False, True))
        self.assertIn("student-record-integrity-unverified", v.reasons)

    def test_not_audited(self):
        v = check_student(StudentRecord("s1", True, True, True, False))
        self.assertIn("student-record-not-audited", v.reasons)


class TestResearch(unittest.TestCase):
    def test_safe(self):
        v = check_research(ResearchData("r1", True, True, True, True))
        self.assertTrue(v.safe)

    def test_access_uncontrolled(self):
        v = check_research(ResearchData("r1", False, True, True, True))
        self.assertIn("research-access-uncontrolled", v.reasons)

    def test_integrity_unverified(self):
        v = check_research(ResearchData("r1", True, False, True, True))
        self.assertIn("research-integrity-unverified", v.reasons)

    def test_provenance_undocumented(self):
        v = check_research(ResearchData("r1", True, True, False, True))
        self.assertIn("research-provenance-undocumented", v.reasons)

    def test_data_unencrypted(self):
        v = check_research(ResearchData("r1", True, True, True, False))
        self.assertIn("research-data-unencrypted", v.reasons)


class TestRisk(unittest.TestCase):
    def _clean(self):
        s = StudentRecord("s1", True, True, True, True)
        r = ResearchData("r1", True, True, True, True)
        op = EducationOperation("o1", s, r, True, True)
        return score_education_risk(op, check_student(s), check_research(r))

    def test_clean(self):
        r = self._clean()
        self.assertLess(r.score, 20.0)
        self.assertEqual(r.level, "low")

    def test_breach(self):
        s = StudentRecord("s1", True, True, True, True)
        r = ResearchData("r1", True, True, True, True)
        op = EducationOperation("o1", s, r, True, True)
        risk = score_education_risk(op, check_student(s), check_research(r),
                                    True)
        self.assertIn("student-data-breach", risk.factors)

    def test_bad_student_research(self):
        s = StudentRecord("s1", False, False, False, False)
        r = ResearchData("r1", False, False, False, False)
        op = EducationOperation("o1", s, r, False, False)
        risk = score_education_risk(op, check_student(s),
                                    check_research(r))
        self.assertIn("student-record-unencrypted", risk.factors)
        self.assertIn("research-access-uncontrolled", risk.factors)
        self.assertIn("learning-platform-unsecured", risk.factors)
        self.assertIn("academic-integrity-unchecked", risk.factors)

    def test_critical(self):
        s = StudentRecord("s1", False, False, False, False)
        r = ResearchData("r1", False, False, False, False)
        op = EducationOperation("o1", s, r, False, False)
        risk = score_education_risk(op, check_student(s),
                                    check_research(r), True)
        self.assertGreaterEqual(risk.score, 70.0)
        self.assertEqual(risk.level, "critical")


if __name__ == "__main__":
    unittest.main()
