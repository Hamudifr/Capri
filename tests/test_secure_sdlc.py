"""Tests for capri_runtime.secure_sdlc (S111)."""

import unittest

from capri_runtime.secure_sdlc import (
    SDLCError,
    SDLCPhase,
    SDLCProject,
    ReleaseReadiness,
    SecurityCheck,
    SecurityReview,
    PhaseGate,
    ReviewFinding,
    VulnerabilityRecord,
    evaluate_release,
)


def _project() -> SDLCProject:
    project = SDLCProject("app")
    for phase_name, order in [("requirement", 1), ("design", 2),
                              ("development", 3), ("testing", 4)]:
        gate = PhaseGate(SDLCPhase(phase_name, order))
        gate.add_check(SecurityCheck(f"{phase_name}-threat-model",
                                     phase_name))
        project.add_gate(gate)
    return project


class TestPhasesAndGates(unittest.TestCase):

    def test_phase_validation(self):
        with self.assertRaises(SDLCError):
            SDLCPhase("ops", 1)

    def test_check_validation(self):
        with self.assertRaises(SDLCError):
            SecurityCheck("x", "ops")

    def test_gate_requires_required_checks(self):
        gate = PhaseGate(SDLCPhase("design", 2))
        gate.add_check(SecurityCheck("threat-model", "design"))
        self.assertFalse(gate.passed(set()))
        self.assertTrue(gate.passed({"threat-model"}))

    def test_optional_check_not_required(self):
        gate = PhaseGate(SDLCPhase("design", 2))
        gate.add_check(SecurityCheck("threat-model", "design"))
        gate.add_check(SecurityCheck("optional-scan", "design",
                                     required=False))
        self.assertTrue(gate.passed({"threat-model"}))


class TestReviews(unittest.TestCase):

    def test_open_findings(self):
        review = SecurityReview("r1", "design")
        review.add_finding(ReviewFinding("f1", "high", "x"))
        review.add_finding(ReviewFinding("f2", "low", "y", resolved=True))
        self.assertEqual(len(review.open_findings), 1)
        self.assertEqual(review.open_findings[0].finding_id, "f1")


class TestVulnerabilities(unittest.TestCase):

    def test_resolve_statuses(self):
        vuln = VulnerabilityRecord("v1", "high")
        vuln.resolve("fixed")
        self.assertEqual(vuln.status, "fixed")
        with self.assertRaises(SDLCError):
            vuln.resolve("ignored")


class TestReleaseReadiness(unittest.TestCase):

    def test_not_ready_with_failed_gate(self):
        project = _project()
        readiness: ReleaseReadiness = evaluate_release(project)
        self.assertFalse(readiness.ready)
        self.assertFalse(readiness.gates_passed)
        self.assertIn("gate-failure", readiness.blocking_findings)

    def test_ready_when_all_pass(self):
        project = _project()
        for gate in project.gates:
            for check in gate.checks:
                project.complete_check(check.name)
        readiness = evaluate_release(project)
        self.assertTrue(readiness.ready)
        self.assertTrue(readiness.gates_passed)

    def test_blocked_by_critical_finding(self):
        project = _project()
        for gate in project.gates:
            for check in gate.checks:
                project.complete_check(check.name)
        review = SecurityReview("r1", "design")
        review.add_finding(ReviewFinding("f1", "critical", "crash"))
        project.reviews.append(review)
        readiness = evaluate_release(project)
        self.assertFalse(readiness.ready)
        self.assertEqual(readiness.open_critical, 1)

    def test_blocked_by_open_high_vuln(self):
        project = _project()
        for gate in project.gates:
            for check in gate.checks:
                project.complete_check(check.name)
        project.vulnerabilities.append(
            VulnerabilityRecord("v1", "high", status="open"))
        readiness = evaluate_release(project)
        self.assertFalse(readiness.ready)
        self.assertEqual(readiness.open_critical, 1)

    def test_deferred_vuln_does_not_block(self):
        project = _project()
        for gate in project.gates:
            for check in gate.checks:
                project.complete_check(check.name)
        vuln = VulnerabilityRecord("v1", "high", status="open")
        vuln.resolve("deferred")
        project.vulnerabilities.append(vuln)
        readiness = evaluate_release(project)
        self.assertTrue(readiness.ready)


if __name__ == "__main__":
    unittest.main()
