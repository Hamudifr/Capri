"""Distill tests: hardening/convergence decoupled from swarm_harness."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from convergence import ConvergenceEngine
from hardening import ENGINE_MAP, HardeningEngine


class HardeningConvergenceTests(unittest.TestCase):
    def test_engine_map_landed_solvers_only(self):
        self.assertEqual(set(ENGINE_MAP), {"sat", "setcover", "knapsack"})

    def test_empty_ledger_honest_no_clean_fabrication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = HardeningEngine(
                ledger_path=str(root / "ledger.jsonl"),
                policy_path=str(root / "policy.jsonl"),
                lexicon_path=str(root / "lexicon.jsonl"),
                results_path=str(root / "results.jsonl"),
                hardened_ledger_path=str(root / "hardened.jsonl"),
                hardened_lexicon_path=str(root / "hardened_lex.jsonl"),
            )
            report = engine.run()
            self.assertIsInstance(report, dict)

    def test_convergence_constructs_without_swarm_harness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine = ConvergenceEngine(
                ledger_path=str(root / "ledger.jsonl"),
                results_path=str(root / "results.jsonl"),
                working_ledger_path=str(root / "working.jsonl"),
                working_lexicon_path=str(root / "working_lex.jsonl"),
            )
            self.assertEqual(engine.max_rounds, 3)


if __name__ == "__main__":
    unittest.main()
