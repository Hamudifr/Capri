"""Pilot-40 fixture set: shape, split balance, deterministic full pass."""
import importlib.util
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "run_pilot", ROOT / "evals" / "pilot40" / "run_pilot.py")
run_pilot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_pilot)


class Pilot40Tests(unittest.TestCase):
    def test_fixture_shape_and_split_balance(self):
        data = json.loads(
            (ROOT / "evals" / "pilot40" / "fixtures.json").read_text())
        self.assertEqual(data["version"], "pilot40-v1")
        self.assertEqual(len(data["tasks"]), 40)
        counts = Counter((t["category"], t["split"]) for t in data["tasks"])
        self.assertEqual(len(counts), 10)
        self.assertTrue(all(v == 4 for v in counts.values()))
        self.assertEqual(len({t["id"] for t in data["tasks"]}), 40)

    def test_full_pilot_passes_deterministically(self):
        first = run_pilot.run("all")
        second = run_pilot.run("all")
        self.assertEqual(first["passed"], 40)
        self.assertEqual(first["results"], second["results"])
        overall = first["summary"]["overall"]
        self.assertEqual(overall["tokens_sources"]["actual"], 0)
        self.assertIsNotNone(overall["tokens_per_verified_success"])


if __name__ == "__main__":
    unittest.main()
