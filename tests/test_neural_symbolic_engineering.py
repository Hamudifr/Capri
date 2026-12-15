import unittest

from capri_runtime.neural_symbolic_engineering import (
    NeuralSymbolicConfig, NeuralSymbolicOperation, NeuralSymbolicRun,
    NeuralSymbolicEngineeringError, check_config, check_run,
    score_neural_symbolic_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", symbol_vocabulary_defined=True,
                neural_coupling_configured=True, reasoning_bridge_configured=True,
                constraints_configured=True)
    base.update(over)
    return NeuralSymbolicConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, symbolic_reasoning_executed=True,
                neural_output_verified=True, constraints_verified=True)
    base.update(over)
    return NeuralSymbolicRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, bridge_verified=True,
                consistency_checked=True)
    base.update(over)
    return NeuralSymbolicOperation(**base)


class TestS258NeuralSymbolic(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_symbols(self):
        v = check_config(_config(symbol_vocabulary_defined=False))
        self.assertFalse(v.safe)
        self.assertIn("symbols-undefined", v.reasons)

    def test_check_config_fail_coupling(self):
        v = check_config(_config(neural_coupling_configured=False))
        self.assertIn("coupling-unconfigured", v.reasons)

    def test_check_config_fail_bridge(self):
        v = check_config(_config(reasoning_bridge_configured=False))
        self.assertIn("bridge-unconfigured", v.reasons)

    def test_check_config_fail_constraints(self):
        v = check_config(_config(constraints_configured=False))
        self.assertIn("constraints-unconfigured", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_reasoning(self):
        v = check_run(_run(_config(), symbolic_reasoning_executed=False))
        self.assertFalse(v.safe)
        self.assertIn("reasoning-unexecuted", v.reasons)

    def test_check_run_fail_neural(self):
        v = check_run(_run(_config(), neural_output_verified=False))
        self.assertIn("neural-output-unverified", v.reasons)

    def test_check_run_fail_constraints(self):
        v = check_run(_run(_config(), constraints_verified=False))
        self.assertIn("constraints-unverified", v.reasons)

    def test_score_low_clean(self):
        risk = score_neural_symbolic_risk(_op(_run(_config())),
                                          check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_neural_symbolic_risk(_op(_run(_config())),
                                          check_config(_config()), check_run(_run(_config())),
                                          symbol_mismatch=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("symbol-mismatch", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(constraints_configured=False))
        risk = score_neural_symbolic_risk(_op(_run(_config(constraints_configured=False))),
                                          v, check_run(_run(_config())))
        self.assertIn("constraints-unconfigured", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), constraints_verified=False))
        risk = score_neural_symbolic_risk(_op(_run(_config(), constraints_verified=False)),
                                          check_config(_config()), v)
        self.assertIn("constraints-unverified", risk.factors)

    def test_score_bridge_unverified(self):
        risk = score_neural_symbolic_risk(_op(_run(_config()), bridge_verified=False),
                                          check_config(_config()), check_run(_run(_config())))
        self.assertIn("bridge-unverified", risk.factors)

    def test_score_consistency_unchecked(self):
        risk = score_neural_symbolic_risk(_op(_run(_config()), consistency_checked=False),
                                          check_config(_config()), check_run(_run(_config())))
        self.assertIn("consistency-unchecked", risk.factors)

    def test_score_capped(self):
        risk = score_neural_symbolic_risk(
            _op(_run(_config(symbol_vocabulary_defined=False,
                             neural_coupling_configured=False,
                             reasoning_bridge_configured=False, constraints_configured=False),
                    symbolic_reasoning_executed=False, neural_output_verified=False,
                    constraints_verified=False),
                bridge_verified=False, consistency_checked=False),
            check_config(_config(symbol_vocabulary_defined=False,
                                 neural_coupling_configured=False,
                                 reasoning_bridge_configured=False,
                                 constraints_configured=False)),
            check_run(_run(_config(symbol_vocabulary_defined=False,
                                   neural_coupling_configured=False,
                                   reasoning_bridge_configured=False,
                                   constraints_configured=False),
                           symbolic_reasoning_executed=False,
                           neural_output_verified=False, constraints_verified=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(NeuralSymbolicEngineeringError):
            NeuralSymbolicConfig(config_id="", symbol_vocabulary_defined=True,
                                 neural_coupling_configured=True,
                                 reasoning_bridge_configured=True, constraints_configured=True)


if __name__ == "__main__":
    unittest.main()
