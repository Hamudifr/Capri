"""Swarm harness distill tests: network off by default, host opt-in only."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

import swarm_harness as sh


class SwarmHarnessDistillTests(unittest.TestCase):
    def test_env_never_enables_http(self):
        with patch.dict(os.environ, {"CAPRI_LLM_URL": "https://example.invalid"}):
            self.assertIsInstance(sh.build_llm(), sh.NullLLM)
            self.assertIsInstance(sh.Swarm().llm, sh.NullLLM)
            self.assertFalse(sh.HttpLLMBackend().configured)

    def test_http_requires_explicit_host_args(self):
        backend = sh.HttpLLMBackend(url="https://example.invalid/v1", model="m")
        self.assertTrue(backend.configured)
        self.assertEqual(sh.HttpLLMBackend().complete("hi"), "")

    def test_router_uses_landed_engines_only(self):
        landed = {"solve_coloring", "solve_sat", "solve_tsp", "solve_setcover",
                  "solve_knapsack", "solve_complex", "solve_engine"}
        for module, _fn in sh.GoalRouter.ENGINE_MAP.values():
            self.assertIn(module, landed)
        decision = sh.GoalRouter(sh.NullLLM()).route("solve max clique n=12")
        self.assertEqual(decision.problem_class, "clique")
        self.assertEqual(decision.engine, ("solve_complex", "solve"))

    def test_inventor_reports_unavailable_honestly(self):
        board = sh.Blackboard()
        result = sh.InventorWorker(sh.NullLLM(), board).run({})
        self.assertFalse(result["applicable"])
        self.assertIn("not landed", result["reason"])


if __name__ == "__main__":
    unittest.main()
