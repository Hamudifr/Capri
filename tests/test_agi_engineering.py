import unittest

from capri_runtime.agi_engineering import (
    AgiError, AgiOperation, OversightArrangement, SelfImprovementCycle,
    check_cycle, check_oversight, score_agi_risk,
)


def _cycle(**over):
    base = dict(cycle_id="cyc-1", improvement_verified=True,
                capability_bounded=True, evaluation_active=True,
                rollback_ready=True)
    base.update(over)
    return SelfImprovementCycle(**base)


def _oversight(**over):
    base = dict(arrangement_id="ovs-1", oversight_scaled=True,
                alignment_verified=True, deception_guarded=True,
                audit_logged=True)
    base.update(over)
    return OversightArrangement(**base)


def _op(cycle, oversight, **over):
    base = dict(operation_id="op-1", cycle=cycle, oversight=oversight,
                compute_governed=True, coordination_secured=True)
    base.update(over)
    return AgiOperation(**base)


class TestS225AgiEngineering(unittest.TestCase):

    def test_check_cycle_pass(self):
        self.assertTrue(check_cycle(_cycle()).safe)

    def test_check_cycle_fail_improvement(self):
        v = check_cycle(_cycle(improvement_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("improvement-unverified", v.reasons)

    def test_check_cycle_fail_capability(self):
        v = check_cycle(_cycle(capability_bounded=False))
        self.assertIn("capability-unbounded", v.reasons)

    def test_check_cycle_fail_evaluation(self):
        v = check_cycle(_cycle(evaluation_active=False))
        self.assertIn("evaluation-inactive", v.reasons)

    def test_check_cycle_fail_rollback(self):
        v = check_cycle(_cycle(rollback_ready=False))
        self.assertIn("rollback-unready", v.reasons)

    def test_check_oversight_pass(self):
        self.assertTrue(check_oversight(_oversight()).safe)

    def test_check_oversight_fail_scaled(self):
        v = check_oversight(_oversight(oversight_scaled=False))
        self.assertFalse(v.safe)
        self.assertIn("oversight-unscaled", v.reasons)

    def test_check_oversight_fail_alignment(self):
        v = check_oversight(_oversight(alignment_verified=False))
        self.assertIn("alignment-unverified", v.reasons)

    def test_check_oversight_fail_deception(self):
        v = check_oversight(_oversight(deception_guarded=False))
        self.assertIn("deception-unguarded", v.reasons)

    def test_check_oversight_fail_audit(self):
        v = check_oversight(_oversight(audit_logged=False))
        self.assertIn("oversight-not-audited", v.reasons)

    def test_score_low_clean(self):
        risk = score_agi_risk(_op(_cycle(), _oversight()),
                              check_cycle(_cycle()), check_oversight(_oversight()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_misalignment_critical(self):
        risk = score_agi_risk(_op(_cycle(), _oversight()),
                              check_cycle(_cycle()), check_oversight(_oversight()),
                              misalignment=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("misalignment", risk.factors)

    def test_score_cycle_reason_weight(self):
        v = check_cycle(_cycle(improvement_verified=False))
        risk = score_agi_risk(_op(_cycle(improvement_verified=False), _oversight()),
                              v, check_oversight(_oversight()))
        self.assertIn("improvement-unverified", risk.factors)

    def test_score_oversight_reason_weight(self):
        v = check_oversight(_oversight(alignment_verified=False))
        risk = score_agi_risk(_op(_cycle(), _oversight(alignment_verified=False)),
                              check_cycle(_cycle()), v)
        self.assertIn("alignment-unverified", risk.factors)

    def test_score_compute_ungoverned(self):
        risk = score_agi_risk(_op(_cycle(), _oversight(), compute_governed=False),
                              check_cycle(_cycle()), check_oversight(_oversight()))
        self.assertIn("compute-ungoverned", risk.factors)

    def test_score_coordination_unsecured(self):
        risk = score_agi_risk(_op(_cycle(), _oversight(), coordination_secured=False),
                              check_cycle(_cycle()), check_oversight(_oversight()))
        self.assertIn("coordination-unsecured", risk.factors)

    def test_score_capped(self):
        risk = score_agi_risk(
            _op(_cycle(improvement_verified=False, capability_bounded=False,
                       evaluation_active=False, rollback_ready=False),
                _oversight(oversight_scaled=False, alignment_verified=False,
                           deception_guarded=False, audit_logged=False),
                compute_governed=False, coordination_secured=False),
            check_cycle(_cycle(improvement_verified=False, capability_bounded=False,
                               evaluation_active=False, rollback_ready=False)),
            check_oversight(_oversight(oversight_scaled=False,
                                       alignment_verified=False,
                                       deception_guarded=False, audit_logged=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_cycle_id(self):
        with self.assertRaises(AgiError):
            SelfImprovementCycle(cycle_id="", improvement_verified=True,
                                 capability_bounded=True, evaluation_active=True,
                                 rollback_ready=True)


if __name__ == "__main__":
    unittest.main()
