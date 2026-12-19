from __future__ import annotations

import unittest
from pathlib import Path

from benchmarks.atlas_packet.run import evaluate

ROOT = Path(__file__).resolve().parent.parent


class AtlasPacketBenchmarkTests(unittest.TestCase):
    """CI gate: labelled packet benchmark must meet recorded threshold floors."""

    def test_benchmark_meets_thresholds(self):
        result = evaluate(ROOT)
        self.assertEqual(result["failures"], [], result["metrics"])
        self.assertGreaterEqual(result["metrics"]["labelled_queries"], 20)
        self.assertEqual(result["metrics"]["budget_compliance"], 1.0)
        self.assertEqual(result["metrics"]["missing_route_files"], [])

    def test_no_match_query_reports_null_savings(self):
        result = evaluate(ROOT)
        no_match = [q for q in result["per_query"] if q["id"] == "no-match"]
        self.assertEqual(len(no_match), 1)
        self.assertIsNone(no_match[0]["savings_ratio"])
        self.assertEqual(no_match[0]["status"], "no_match")


if __name__ == "__main__":
    unittest.main()
