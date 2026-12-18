"""Regression tests for the machine-readable visual prompt benchmark case."""
from __future__ import annotations

import json
import unittest
from pathlib import Path


CASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "evals"
    / "visual_prompting"
    / "yoruichi_full_body_v1.json"
)


class VisualPromptBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(CASE_PATH.read_text(encoding="utf-8"))

    def test_case_has_stable_identity_and_recorded_baseline(self):
        self.assertEqual(self.case["schema_version"], "1.0")
        self.assertEqual(
            self.case["case_id"], "yoruichi-full-body-beach-sunset-001"
        )
        self.assertEqual(
            self.case["status"], "baseline-recorded-next-trial-not-run"
        )
        self.assertEqual(self.case["baseline"]["framing"], "fail")
        self.assertEqual(self.case["baseline"]["identity"], "partial")
        self.assertFalse(
            self.case["reference_sources"][0]["image_inspected"]
        )

    def test_acceptance_dimensions_are_unique_and_complete(self):
        dimensions = self.case["acceptance"]["dimensions"]
        ids = [item["id"] for item in dimensions]
        self.assertEqual(len(ids), 8)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            set(ids),
            {
                "framing",
                "identity",
                "pose",
                "anatomy",
                "wardrobe",
                "style",
                "lighting_environment",
                "defects",
            },
        )
        for item in dimensions:
            self.assertIs(type(item["critical"]), bool)
            self.assertTrue(item["pass"].strip())

    def test_verdicts_and_critical_failure_rule_are_explicit(self):
        acceptance = self.case["acceptance"]
        self.assertEqual(
            set(acceptance["verdicts"]),
            {"pass", "partial", "fail", "not-observable"},
        )
        self.assertIn("critical", acceptance["rule"])
        self.assertIn("not-observable", acceptance["rule"])

    def test_trial_b_cannot_run_before_trial_a_passes(self):
        trials = {item["id"]: item for item in self.case["trials"]}
        self.assertEqual(set(trials), {"A", "B"})
        self.assertEqual(trials["A"]["status"], "not-run")
        self.assertEqual(
            trials["A"]["change"], "framing only"
        )
        self.assertEqual(
            trials["B"]["status"], "blocked-until-trial-A-passes"
        )
        self.assertEqual(
            trials["B"]["change"], "identity reference and face only"
        )

    def test_iteration_policy_prevents_unverifiable_claims(self):
        policy = self.case["iteration_policy"]
        self.assertTrue(policy["change_one_major_variable_per_trial"])
        self.assertTrue(policy["compare_against_previous_output"])
        self.assertTrue(policy["record_regressions"])
        self.assertTrue(policy["never_claim_success_without_visual_inspection"])


if __name__ == "__main__":
    unittest.main()
