import unittest

import capri_runtime.counterterror_security as m


class TestCounterterrorThreat(unittest.TestCase):
    def test_all_healthy(self):
        t = m.ThreatProfile("T1", True, True, True, True)
        self.assertTrue(m.check_threat(t).safe)

    def test_monitoring_inactive(self):
        t = m.ThreatProfile("T2", False, True, True, True)
        v = m.check_threat(t)
        self.assertFalse(v.safe)
        self.assertIn("threat-monitoring-inactive", v.reasons)

    def test_radicalization_unassessed(self):
        t = m.ThreatProfile("T3", True, False, True, True)
        self.assertIn("radicalization-unassessed", m.check_threat(t).reasons)

    def test_threat_unidentified(self):
        t = m.ThreatProfile("T4", True, True, False, True)
        self.assertIn("threat-unidentified", m.check_threat(t).reasons)

    def test_reporting_unsecured(self):
        t = m.ThreatProfile("T5", True, True, True, False)
        self.assertIn("reporting-channels-unsecured", m.check_threat(t).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.CounterterrorError):
            m.ThreatProfile("  ", True, True, True, True)


class TestCounterterrorInterdiction(unittest.TestCase):
    def test_all_healthy(self):
        a = m.PlotInterdiction("A1", True, True, True, True)
        self.assertTrue(m.check_interdiction(a).safe)

    def test_plot_undetected(self):
        a = m.PlotInterdiction("A2", False, True, True, True)
        self.assertFalse(m.check_interdiction(a).safe)

    def test_interdiction_unauthorized(self):
        a = m.PlotInterdiction("A3", True, False, True, True)
        self.assertIn("interdiction-unauthorized", m.check_interdiction(a).reasons)

    def test_integrity_unverified(self):
        a = m.PlotInterdiction("A4", True, True, False, True)
        self.assertIn("operational-integrity-unverified", m.check_interdiction(a).reasons)

    def test_evidence_not_preserved(self):
        a = m.PlotInterdiction("A5", True, True, True, False)
        self.assertIn("evidence-not-preserved", m.check_interdiction(a).reasons)

    def test_empty_id_raises(self):
        with self.assertRaises(m.CounterterrorError):
            m.PlotInterdiction("", True, True, True, True)


class TestCounterterrorOperation(unittest.TestCase):
    def _op(self):
        t = m.ThreatProfile("T", True, True, True, True)
        a = m.PlotInterdiction("A", True, True, True, True)
        return m.CounterterrorOperation("O1", t, a, True, True)

    def test_healthy_score_low(self):
        op = self._op()
        score = m.score_counterterror_risk(op, m.check_threat(op.threat),
                                           m.check_interdiction(op.interdiction))
        self.assertEqual(score.score, 0.0)
        self.assertEqual(score.level, "low")

    def test_attack_penalty(self):
        op = self._op()
        score = m.score_counterterror_risk(op, m.check_threat(op.threat),
                                           m.check_interdiction(op.interdiction),
                                           attack=True)
        self.assertEqual(score.score, 30.0)
        self.assertIn("attack-occurred", score.factors)

    def test_target_hardening_inactive(self):
        t = m.ThreatProfile("T", True, True, True, True)
        a = m.PlotInterdiction("A", True, True, True, True)
        op = m.CounterterrorOperation("O", t, a, False, True)
        score = m.score_counterterror_risk(op, m.check_threat(t), m.check_interdiction(a))
        self.assertEqual(score.score, 15.0)

    def test_intelligence_fusion_inactive(self):
        t = m.ThreatProfile("T", True, True, True, True)
        a = m.PlotInterdiction("A", True, True, True, True)
        op = m.CounterterrorOperation("O", t, a, True, False)
        score = m.score_counterterror_risk(op, m.check_threat(t), m.check_interdiction(a))
        self.assertEqual(score.score, 10.0)

    def test_capped_at_100(self):
        t = m.ThreatProfile("T", False, False, False, False)
        a = m.PlotInterdiction("A", False, False, False, False)
        op = m.CounterterrorOperation("O", t, a, False, False)
        score = m.score_counterterror_risk(op, m.check_threat(t),
                                           m.check_interdiction(a), attack=True)
        self.assertEqual(score.score, 100.0)
        self.assertEqual(score.level, "critical")

    def test_empty_operation_id(self):
        t = m.ThreatProfile("T", True, True, True, True)
        a = m.PlotInterdiction("A", True, True, True, True)
        with self.assertRaises(m.CounterterrorError):
            m.CounterterrorOperation("  ", t, a, True, True)


if __name__ == "__main__":
    unittest.main()
