import unittest

from capri_runtime.agentic_engineering import (
    AgenticError, AgenticOperation, AgentLoop, ToolSchema,
    check_loop, check_tool, score_agentic_risk,
)


def _tool(**over):
    base = dict(schema_id="tool-1", parameters_declared=True,
                returns_documented=True, permissions_scoped=True,
                failure_handled=True)
    base.update(over)
    return ToolSchema(**base)


def _loop(**over):
    base = dict(loop_id="loop-1", planning_active=True,
                tool_calling_enabled=True, reflection_active=True,
                max_steps_bounded=True)
    base.update(over)
    return AgentLoop(**base)


def _op(tool, loop, **over):
    base = dict(operation_id="op-1", tool=tool, loop=loop,
                goal_stated=True, trajectory_logged=True)
    base.update(over)
    return AgenticOperation(**base)


class TestS227AgenticEngineering(unittest.TestCase):

    def test_check_tool_pass(self):
        self.assertTrue(check_tool(_tool()).safe)

    def test_check_tool_fail_params(self):
        v = check_tool(_tool(parameters_declared=False))
        self.assertFalse(v.safe)
        self.assertIn("parameters-undeclared", v.reasons)

    def test_check_tool_fail_returns(self):
        v = check_tool(_tool(returns_documented=False))
        self.assertIn("returns-undocumented", v.reasons)

    def test_check_tool_fail_permissions(self):
        v = check_tool(_tool(permissions_scoped=False))
        self.assertIn("permissions-unscoped", v.reasons)

    def test_check_tool_fail_failure(self):
        v = check_tool(_tool(failure_handled=False))
        self.assertIn("failure-unhandled", v.reasons)

    def test_check_loop_pass(self):
        self.assertTrue(check_loop(_loop()).safe)

    def test_check_loop_fail_planning(self):
        v = check_loop(_loop(planning_active=False))
        self.assertFalse(v.safe)
        self.assertIn("planning-inactive", v.reasons)

    def test_check_loop_fail_tool_calling(self):
        v = check_loop(_loop(tool_calling_enabled=False))
        self.assertIn("tool-calling-disabled", v.reasons)

    def test_check_loop_fail_reflection(self):
        v = check_loop(_loop(reflection_active=False))
        self.assertIn("reflection-inactive", v.reasons)

    def test_check_loop_fail_steps(self):
        v = check_loop(_loop(max_steps_bounded=False))
        self.assertIn("steps-unbounded", v.reasons)

    def test_score_low_clean(self):
        risk = score_agentic_risk(_op(_tool(), _loop()),
                                  check_tool(_tool()), check_loop(_loop()))
        self.assertEqual(risk.level, "low")
        self.assertEqual(risk.score, 0.0)
        self.assertEqual(risk.factors, [])

    def test_score_runaway_critical(self):
        risk = score_agentic_risk(_op(_tool(), _loop()),
                                  check_tool(_tool()), check_loop(_loop()),
                                  runaway=True)
        self.assertGreater(risk.score, 0.0)
        self.assertIn("agent-runaway", risk.factors)

    def test_score_tool_reason_weight(self):
        v = check_tool(_tool(permissions_scoped=False))
        risk = score_agentic_risk(_op(_tool(permissions_scoped=False), _loop()),
                                  v, check_loop(_loop()))
        self.assertIn("permissions-unscoped", risk.factors)

    def test_score_loop_reason_weight(self):
        v = check_loop(_loop(reflection_active=False))
        risk = score_agentic_risk(_op(_tool(), _loop(reflection_active=False)),
                                  check_tool(_tool()), v)
        self.assertIn("reflection-inactive", risk.factors)

    def test_score_goal_unstated(self):
        risk = score_agentic_risk(_op(_tool(), _loop(), goal_stated=False),
                                  check_tool(_tool()), check_loop(_loop()))
        self.assertIn("goal-unstated", risk.factors)

    def test_score_trajectory_unlogged(self):
        risk = score_agentic_risk(_op(_tool(), _loop(), trajectory_logged=False),
                                  check_tool(_tool()), check_loop(_loop()))
        self.assertIn("trajectory-unlogged", risk.factors)

    def test_score_capped(self):
        risk = score_agentic_risk(
            _op(_tool(parameters_declared=False, returns_documented=False,
                      permissions_scoped=False, failure_handled=False),
                _loop(planning_active=False, tool_calling_enabled=False,
                      reflection_active=False, max_steps_bounded=False),
                goal_stated=False, trajectory_logged=False),
            check_tool(_tool(parameters_declared=False, returns_documented=False,
                             permissions_scoped=False, failure_handled=False)),
            check_loop(_loop(planning_active=False, tool_calling_enabled=False,
                             reflection_active=False, max_steps_bounded=False)))
        self.assertEqual(risk.score, 100.0)

    def test_invalid_loop_id(self):
        with self.assertRaises(AgenticError):
            AgentLoop(loop_id="", planning_active=True, tool_calling_enabled=True,
                      reflection_active=True, max_steps_bounded=True)


if __name__ == "__main__":
    unittest.main()
