import unittest

from capri_runtime.graph_neural_engineering import (
    GraphNeuralConfig, GraphNeuralEngineeringError, GraphNeuralOperation,
    GraphNeuralRun, check_config, check_run, score_graph_neural_risk,
)


def _config(**over):
    base = dict(config_id="cfg-1", message_passing_configured=True,
                aggregation_set=True, pooling_configured=True,
                graph_structure_handled=True)
    base.update(over)
    return GraphNeuralConfig(**base)


def _run(config, **over):
    base = dict(run_id="run-1", config=config, task_verified=True,
                message_passing_verified=True, over_smoothing_checked=True)
    base.update(over)
    return GraphNeuralRun(**base)


def _op(run, **over):
    base = dict(operation_id="op-1", run=run, node_task_verified=True,
                edge_task_verified=True)
    base.update(over)
    return GraphNeuralOperation(**base)


class TestS252GraphNeural(unittest.TestCase):

    def test_check_config_pass(self):
        self.assertTrue(check_config(_config()).safe)

    def test_check_config_fail_message(self):
        v = check_config(_config(message_passing_configured=False))
        self.assertFalse(v.safe)
        self.assertIn("message-passing-unconfigured", v.reasons)

    def test_check_config_fail_aggregation(self):
        v = check_config(_config(aggregation_set=False))
        self.assertIn("aggregation-unset", v.reasons)

    def test_check_config_fail_pooling(self):
        v = check_config(_config(pooling_configured=False))
        self.assertIn("pooling-unconfigured", v.reasons)

    def test_check_config_fail_structure(self):
        v = check_config(_config(graph_structure_handled=False))
        self.assertIn("structure-unhandled", v.reasons)

    def test_check_run_pass(self):
        self.assertTrue(check_run(_run(_config())).safe)

    def test_check_run_fail_task(self):
        v = check_run(_run(_config(), task_verified=False))
        self.assertFalse(v.safe)
        self.assertIn("task-unverified", v.reasons)

    def test_check_run_fail_message(self):
        v = check_run(_run(_config(), message_passing_verified=False))
        self.assertIn("message-passing-unverified", v.reasons)

    def test_check_run_fail_smoothing(self):
        v = check_run(_run(_config(), over_smoothing_checked=False))
        self.assertIn("over-smoothing-unchecked", v.reasons)

    def test_score_low_clean(self):
        risk = score_graph_neural_risk(_op(_run(_config())),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_failure_critical(self):
        risk = score_graph_neural_risk(_op(_run(_config())),
                                       check_config(_config()), check_run(_run(_config())),
                                       failure=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("graph-failure", risk.factors)

    def test_score_config_reason_weight(self):
        v = check_config(_config(aggregation_set=False))
        risk = score_graph_neural_risk(_op(_run(_config(aggregation_set=False))),
                                       v, check_run(_run(_config())))
        self.assertIn("aggregation-unset", risk.factors)

    def test_score_run_reason_weight(self):
        v = check_run(_run(_config(), over_smoothing_checked=False))
        risk = score_graph_neural_risk(_op(_run(_config(), over_smoothing_checked=False)),
                                       check_config(_config()), v)
        self.assertIn("over-smoothing-unchecked", risk.factors)

    def test_score_node_task_unverified(self):
        risk = score_graph_neural_risk(_op(_run(_config()), node_task_verified=False),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertIn("node-task-unverified", risk.factors)

    def test_score_edge_task_unverified(self):
        risk = score_graph_neural_risk(_op(_run(_config()), edge_task_verified=False),
                                       check_config(_config()), check_run(_run(_config())))
        self.assertIn("edge-task-unverified", risk.factors)

    def test_score_capped(self):
        risk = score_graph_neural_risk(
            _op(_run(_config(message_passing_configured=False, aggregation_set=False,
                             pooling_configured=False, graph_structure_handled=False),
                    task_verified=False, message_passing_verified=False,
                    over_smoothing_checked=False),
                node_task_verified=False, edge_task_verified=False),
            check_config(_config(message_passing_configured=False, aggregation_set=False,
                                 pooling_configured=False, graph_structure_handled=False)),
            check_run(_run(_config(message_passing_configured=False, aggregation_set=False,
                                   pooling_configured=False,
                                   graph_structure_handled=False),
                           task_verified=False, message_passing_verified=False,
                           over_smoothing_checked=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_config_id(self):
        with self.assertRaises(GraphNeuralEngineeringError):
            GraphNeuralConfig(config_id="", message_passing_configured=True,
                              aggregation_set=True, pooling_configured=True,
                              graph_structure_handled=True)


if __name__ == "__main__":
    unittest.main()
