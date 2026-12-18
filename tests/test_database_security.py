"""Tests for capri_runtime.database_security (S116)."""

import unittest

from capri_runtime.database_security import (
    AccessVerdict,
    Database,
    DatabaseGuard,
    DatabaseRole,
    DatabaseSecurityError,
    Grant,
    InjectionVerdict,
    Privilege,
    QueryRisk,
    SensitiveColumn,
    check_injection,
    score_query,
)


class TestRolesAndGrants(unittest.TestCase):

    def test_unknown_privilege(self):
        with self.assertRaises(DatabaseSecurityError):
            Privilege("drop-all")

    def test_grant_check(self):
        db = Database("app")
        db.add_role(DatabaseRole("reader"))
        db.grant(Grant("reader", "users", frozenset({"select"})))
        self.assertTrue(db.has_privilege("reader", "users", "select"))
        self.assertFalse(db.has_privilege("reader", "users", "delete"))
        self.assertFalse(db.has_privilege("writer", "users", "select"))


class TestInjection(unittest.TestCase):

    def test_parameterized_safe(self):
        verdict: InjectionVerdict = check_injection(
            "SELECT * FROM users WHERE id = ?", parameterized=True)
        self.assertTrue(verdict.safe)

    def test_raw_union(self):
        verdict = check_injection(
            "SELECT a FROM t; UNION SELECT b FROM u",
            parameterized=False)
        self.assertFalse(verdict.safe)
        self.assertIn("union-select", verdict.reasons)

    def test_drop_table(self):
        verdict = check_injection("DROP TABLE users",
                                  parameterized=False)
        self.assertFalse(verdict.safe)
        self.assertIn("drop-table", verdict.reasons)

    def test_comment(self):
        verdict = check_injection("SELECT 1 -- comment",
                                  parameterized=False)
        self.assertIn("comment-terminator", verdict.reasons)


class TestSensitiveColumns(unittest.TestCase):

    def test_masked_access(self):
        guard = DatabaseGuard()
        guard.add_sensitive(SensitiveColumn("users", "ssn", masked=True))
        verdict: AccessVerdict = guard.check_access(
            "analyst", "users", "ssn", 100.0)
        self.assertTrue(verdict.allowed)
        self.assertTrue(verdict.masked)
        self.assertEqual(verdict.reason, "masked")
        self.assertEqual(len(guard.log), 1)

    def test_no_select(self):
        guard = DatabaseGuard()
        guard.add_sensitive(SensitiveColumn("users", "ssn"))
        verdict = guard.check_access("reader", "users", "ssn", 100.0,
                                     has_select=False)
        self.assertFalse(verdict.allowed)
        self.assertEqual(verdict.reason, "no-select-privilege")

    def test_non_sensitive(self):
        guard = DatabaseGuard()
        verdict = guard.check_access("reader", "users", "name", 100.0)
        self.assertTrue(verdict.allowed)
        self.assertEqual(verdict.reason, "not-sensitive")

    def test_bad_classification(self):
        with self.assertRaises(DatabaseSecurityError):
            SensitiveColumn("t", "c", classification="public")


class TestQueryRisk(unittest.TestCase):

    def test_injection_query_critical(self):
        risk: QueryRisk = score_query("DROP TABLE users",
                                      parameterized=False)
        self.assertEqual(risk.level, "critical")
        self.assertIn("drop-table", risk.factors)

    def test_write_medium(self):
        risk = score_query("INSERT INTO logs VALUES (1)",
                           parameterized=True, is_write=True)
        self.assertEqual(risk.level, "medium")

    def test_clean_read_low(self):
        risk = score_query("SELECT * FROM users",
                           parameterized=True)
        self.assertEqual(risk.level, "low")


if __name__ == "__main__":
    unittest.main()
