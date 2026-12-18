"""Tests for the role-by-operation authorization matrix (capri_runtime/authz_matrix.py)."""
from __future__ import annotations

import unittest

from capri_runtime.authz_matrix import (
    AuthzAuditReport,
    AuthzCell,
    AuthzMatrixChecker,
    AuthzMatrixError,
    AuthzPolicy,
    RuleBasedAuthzPolicy,
    summarize,
)


ROLES = ("admin", "agent", "guest")
OPS = ("propose", "vote", "ratify", "register")


def _policy():
    return RuleBasedAuthzPolicy({
        "admin": frozenset({"propose", "vote", "ratify", "register"}),
        "agent": frozenset({"propose", "vote"}),
        "guest": frozenset(),
    })


class CellTests(unittest.TestCase):
    def test_cell_validates(self) -> None:
        c = AuthzCell("admin", "propose", True)
        self.assertEqual(c.role, "admin")
        self.assertTrue(c.allowed)

    def test_cell_invalid_role(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            AuthzCell("", "propose", True)

    def test_cell_invalid_operation(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            AuthzCell("admin", "  ", True)

    def test_cell_non_bool(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            AuthzCell("admin", "propose", "yes")


class PolicyTests(unittest.TestCase):
    def test_default_policy_fail_closed(self) -> None:
        p = AuthzPolicy()
        self.assertFalse(p.decide("admin", "propose"))

    def test_rule_based_allows(self) -> None:
        p = _policy()
        self.assertTrue(p.decide("admin", "ratify"))
        self.assertTrue(p.decide("agent", "vote"))

    def test_rule_based_denies(self) -> None:
        p = _policy()
        self.assertFalse(p.decide("agent", "ratify"))
        self.assertFalse(p.decide("guest", "propose"))

    def test_rule_based_unknown_role_denies(self) -> None:
        p = _policy()
        self.assertFalse(p.decide("stranger", "propose"))

    def test_rule_based_invalid_grants(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            RuleBasedAuthzPolicy({"admin": "propose"})  # not a frozenset


class BuildMatrixTests(unittest.TestCase):
    def setUp(self) -> None:
        self.checker = AuthzMatrixChecker(_policy())

    def test_full_grid_size(self) -> None:
        cells = self.checker.build_matrix(ROLES, OPS)
        self.assertEqual(len(cells), len(ROLES) * len(OPS))

    def test_cell_verdicts(self) -> None:
        cells = self.checker.build_matrix(ROLES, OPS)
        by_key = {(c.role, c.operation): c for c in cells}
        self.assertTrue(by_key[("admin", "ratify")].allowed)
        self.assertFalse(by_key[("agent", "ratify")].allowed)
        self.assertFalse(by_key[("guest", "propose")].allowed)

    def test_requires_roles_and_ops(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            self.checker.build_matrix((), OPS)
        with self.assertRaises(AuthzMatrixError):
            self.checker.build_matrix(ROLES, ())

    def test_rejects_non_policy(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            AuthzMatrixChecker("not-a-policy")

    def test_bounded_dimensions(self) -> None:
        big_roles = tuple(f"r{i}" for i in range(65))
        with self.assertRaises(AuthzMatrixError):
            self.checker.build_matrix(big_roles, OPS)


class CheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.checker = AuthzMatrixChecker(_policy())

    def test_internal_consistency_passes(self) -> None:
        report = self.checker.check(ROLES, OPS)
        self.assertTrue(report.passed)
        self.assertEqual(report.mismatches, ())

    def test_expected_grid_matches(self) -> None:
        expected = {
            (r, o): (r == "admin" or (r == "agent" and o in ("propose", "vote")))
            for r in ROLES for o in OPS
        }
        report = self.checker.check(ROLES, OPS, expected=expected)
        self.assertTrue(report.passed)

    def test_expected_grid_mismatch_detected(self) -> None:
        # Claim agent can ratify, but the policy denies it.
        expected = {(r, o): True for r in ROLES for o in OPS}
        report = self.checker.check(ROLES, OPS, expected=expected)
        self.assertFalse(report.passed)
        self.assertGreater(len(report.mismatches), 0)

    def test_expected_missing_cell_is_mismatch(self) -> None:
        expected = {("admin", "propose"): True}  # most cells missing
        report = self.checker.check(ROLES, OPS, expected=expected)
        self.assertFalse(report.passed)

    def test_policy_error_is_mismatch(self) -> None:
        class BrokenPolicy(AuthzPolicy):
            def decide(self, role, operation):
                raise RuntimeError("boom")

        report = AuthzMatrixChecker(BrokenPolicy()).check(ROLES, OPS)
        self.assertFalse(report.passed)
        self.assertEqual(len(report.mismatches), len(ROLES) * len(OPS))

    def test_policy_non_boolean_is_mismatch(self) -> None:
        class WeirdPolicy(AuthzPolicy):
            def decide(self, role, operation):
                return "yes"

        report = AuthzMatrixChecker(WeirdPolicy()).check(ROLES, OPS)
        self.assertFalse(report.passed)

    def test_expected_invalid_type(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            self.checker.check(ROLES, OPS, expected="nope")


class ReportTests(unittest.TestCase):
    def test_report_invalid(self) -> None:
        with self.assertRaises(AuthzMatrixError):
            AuthzAuditReport((), (), True)

    def test_summarize(self) -> None:
        report = AuthzMatrixChecker(_policy()).check(ROLES, OPS)
        s = summarize(report)
        self.assertEqual(s["total_cells"], len(ROLES) * len(OPS))
        self.assertEqual(s["allowed"] + s["denied"], s["total_cells"])
        self.assertTrue(s["passed"])


if __name__ == "__main__":
    unittest.main()
