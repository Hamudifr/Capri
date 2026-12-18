"""Tests for the distill audit slice."""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from audit import RiskAudit


def _audit(tmp: str) -> RiskAudit:
    return RiskAudit(
        ledger_path=os.path.join(tmp, "ledger.jsonl"),
        policy_path=os.path.join(tmp, "policy.jsonl"),
        lexicon_path=os.path.join(tmp, "lexicon.jsonl"),
        results_path=os.path.join(tmp, "results.jsonl"),
    )


class AuditSliceTests(unittest.TestCase):
    def test_empty_memory_flags_not_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = _audit(tmp).run()
            self.assertTrue(report["persisted"])
            self.assertNotEqual(report["overall_risk"]["level"], "LOW")

    def test_malformed_lines_skipped_not_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "ledger.jsonl"), "w") as f:
                f.write("not json\n" + json.dumps({"problem_class": "sat"}) + "\n")
            report = _audit(tmp).run()
            self.assertIn("overall_risk", report)

    def test_persist_failure_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit = _audit(tmp)
            audit.results_path = os.path.join(tmp, "no", "r.jsonl")
            self.assertFalse(audit.run()["persisted"])


if __name__ == "__main__":
    unittest.main()
