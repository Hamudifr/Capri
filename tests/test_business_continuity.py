"""Tests for S96 — business continuity & disaster recovery."""

from __future__ import annotations

import unittest

from capri_runtime.business_continuity import (
    BCError,
    DependencyGraph,
    Objective,
    PlanValidation,
    RecoveryPlan,
    RecoveryPlanSet,
    RecoverySimulation,
    RecoveryStep,
    Service,
    SimulationResult,
    simulate_recovery,
    validate_plans,
)


def build_plan_set() -> RecoveryPlanSet:
    graph = DependencyGraph()
    graph.add_dependency("web", "db")
    graph.add_dependency("api", "db")
    plan_set = RecoveryPlanSet(graph=graph)
    plan_set.add_plan(RecoveryPlan("db", [
        RecoveryStep("start-db", "db", 1.0)]))
    plan_set.add_plan(RecoveryPlan("web", [
        RecoveryStep("start-web", "web", 1.0)]))
    plan_set.add_plan(RecoveryPlan("api", [
        RecoveryStep("start-api", "api", 1.0)]))
    plan_set.add_objective(Objective("db", rto=2.0, rpo=1.0))
    plan_set.add_objective(Objective("web", rto=4.0, rpo=1.0))
    plan_set.add_objective(Objective("api", rto=4.0, rpo=1.0))
    return plan_set


class TestService(unittest.TestCase):
    def test_invalid_criticality(self) -> None:
        with self.assertRaises(BCError):
            Service("x", criticality="ultra")


class TestGraph(unittest.TestCase):
    def test_topological_order(self) -> None:
        graph = build_plan_set().graph
        order = graph.topological_order()
        self.assertIsNotNone(order)
        assert order is not None
        self.assertLess(order.index("db"), order.index("web"))
        self.assertLess(order.index("db"), order.index("api"))

    def test_cycle(self) -> None:
        graph = DependencyGraph()
        graph.add_dependency("a", "b")
        graph.add_dependency("b", "a")
        self.assertIsNone(graph.topological_order())

    def test_all_services(self) -> None:
        graph = build_plan_set().graph
        self.assertEqual(graph.all_services(), {"db", "web", "api"})


class TestValidation(unittest.TestCase):
    def test_valid(self) -> None:
        result: PlanValidation = validate_plans(build_plan_set())
        self.assertTrue(result.valid, result.issues)

    def test_missing_plan(self) -> None:
        plan_set = build_plan_set()
        graph = plan_set.graph
        graph.add_dependency("cache", "db")
        result = validate_plans(plan_set)
        self.assertFalse(result.valid)
        self.assertIn("missing-plan:cache", result.issues)

    def test_rto_breach(self) -> None:
        plan_set = build_plan_set()
        plan_set.plan_for("web").steps.append(
            RecoveryStep("extra", "web", 10.0))
        result = validate_plans(plan_set)
        self.assertFalse(result.valid)
        self.assertTrue(any(i.startswith("rto-breach:web")
                            for i in result.issues))

    def test_cycle_detected(self) -> None:
        plan_set = build_plan_set()
        plan_set.graph.add_dependency("db", "web")
        plan_set.graph.add_dependency("web", "db")
        result = validate_plans(plan_set)
        self.assertFalse(result.valid)
        self.assertIn("cyclic-dependencies", result.issues)


class TestSimulation(unittest.TestCase):
    def test_simulate(self) -> None:
        result: SimulationResult = simulate_recovery(build_plan_set())
        self.assertEqual(result.recovered, ["db", "api", "web"])
        self.assertTrue(result.all_objectives_met)

    def test_order_respected(self) -> None:
        simulation = RecoverySimulation(build_plan_set())
        first = simulation.step()
        self.assertEqual(first, "db")
        simulation.step()
        simulation.step()
        self.assertEqual(len(simulation.recovered), 3)

    def test_objectives_met(self) -> None:
        simulation = RecoverySimulation(build_plan_set()).run()
        results = simulation.meets_objectives()
        self.assertTrue(all(results.values()))


if __name__ == "__main__":
    unittest.main()
