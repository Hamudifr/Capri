import json
import os
import tempfile
import unittest

from capri_runtime.regression_baseline import (
    BaselineEntry,
    RegressionBaselineTracker,
    SuiteFailure,
    baseline_entries,
    classify_failures,
    compare_to_baseline,
    flaky_detection_keys,
    load_baseline,
    parse_unittest_output,
    save_baseline,
)


def _baseline(entries=None):
    if entries is None:
        entries = [
            {"module": "test_a.ModA.test_x", "test": "test_x", "outcome": "FAIL"},
            {"module": "test_b.ModB.test_y", "test": "test_y", "outcome": "ERROR"},
        ]
    return {
        "schema_version": 1,
        "captured_at": "2026-11-30T00:00:00Z",
        "captured_at_commit": "93ac1a6",
        "capture_command": "python3 -m unittest discover -s tests",
        "total_failures": len(entries),
        "failures": entries,
    }


class RegressionBaselineTrackerTests(unittest.TestCase):

    def test_parse_unittest_output(self):
        text = (
            "FAIL: test_x (test_a.ModA.test_x)\n"
            "FAIL: test_z (test_c.ModC.test_z)\n"
            "ERROR: test_y (test_b.ModB.test_y)\n"
            "------\n"
            "Ran 12 tests in 0.1s\n"
            "FAILED (failures=2, errors=1)\n"
        )
        failures = parse_unittest_output(text)
        self.assertEqual(len(failures), 3)
        by_key = {f.key: f for f in failures}
        self.assertEqual(by_key["test_a.ModA.test_x::test_x"].outcome, "FAIL")
        self.assertEqual(by_key["test_b.ModB.test_y::test_y"].outcome, "ERROR")
        self.assertEqual(by_key["test_c.ModC.test_z::test_z"].outcome, "FAIL")

    def test_parse_ignores_summary_line(self):
        text = "FAILED (failures=3, errors=2)\n"
        self.assertEqual(parse_unittest_output(text), [])

    def test_compare_clean_when_identical(self):
        baseline = _baseline()
        fresh = [
            SuiteFailure(module=e["module"], test=e["test"], outcome=e["outcome"])
            for e in baseline["failures"]
        ]
        report = compare_to_baseline(baseline, fresh)
        self.assertEqual(report.additional_failures, 0)
        self.assertEqual(report.new_count, 0)
        self.assertEqual(report.resolved_count, 0)
        self.assertEqual(report.pre_existing, tuple(
            classify_failures(baseline_entries(baseline), fresh)
        ))
        self.assertTrue(report.verified_clean)
        self.assertEqual(report.baseline_total, 2)
        self.assertEqual(report.baseline_fail_count, 1)
        self.assertEqual(report.baseline_error_count, 1)

    def test_detects_new_failure(self):
        baseline = _baseline()
        fresh = [
            SuiteFailure(module="test_a.ModA.test_x", test="test_x", outcome="FAIL"),
            SuiteFailure(module="test_b.ModB.test_y", test="test_y", outcome="ERROR"),
            SuiteFailure(module="test_d.ModD.test_new", test="test_new", outcome="FAIL"),
        ]
        report = compare_to_baseline(baseline, fresh)
        self.assertEqual(report.additional_failures, 1)
        self.assertEqual(report.new_count, 1)
        self.assertEqual(report.new[0].module, "test_d.ModD.test_new")
        self.assertFalse(report.verified_clean)

    def test_detects_resolved_failure(self):
        baseline = _baseline()
        fresh = [
            SuiteFailure(module="test_b.ModB.test_y", test="test_y", outcome="ERROR"),
        ]
        report = compare_to_baseline(baseline, fresh)
        self.assertEqual(report.resolved_count, 1)
        self.assertEqual(report.resolved[0].test, "test_x")
        self.assertEqual(report.new_count, 0)

    def test_outcome_change_is_new(self):
        baseline = _baseline()
        fresh = [
            SuiteFailure(module="test_a.ModA.test_x", test="test_x", outcome="ERROR"),
            SuiteFailure(module="test_b.ModB.test_y", test="test_y", outcome="ERROR"),
        ]
        report = compare_to_baseline(baseline, fresh)
        self.assertEqual(report.new_count, 1)
        self.assertEqual(report.new[0].key, "test_a.ModA.test_x::test_x")

    def test_classify_flaky(self):
        baseline = _baseline()
        fresh = [
            SuiteFailure(module="test_a.ModA.test_x", test="test_x", outcome="FAIL"),
            SuiteFailure(module="test_b.ModB.test_y", test="test_y", outcome="ERROR"),
        ]
        classified = classify_failures(
            baseline_entries(baseline), fresh, flaky_keys=["test_a.ModA.test_x::test_x"]
        )
        by_key = {c.key: c.category for c in classified}
        self.assertEqual(by_key["test_a.ModA.test_x::test_x"], "flaky")
        self.assertEqual(by_key["test_b.ModB.test_y::test_y"], "pre_existing")

    def test_environment_category_for_known_modules(self):
        baseline = _baseline([
            {"module": "test_durable_worker_restart.X.test_a", "test": "test_a", "outcome": "ERROR"},
        ])
        fresh = [SuiteFailure(module="test_durable_worker_restart.X.test_a",
                              test="test_a", outcome="ERROR")]
        report = compare_to_baseline(baseline, fresh)
        self.assertEqual(report.pre_existing[0].category, "environment")

    def test_flaky_detection_keys(self):
        texts = [
            "FAIL: test_a (test_a.ModA.test_a)\nFAIL: test_b (test_b.ModB.test_b)\n",
            "FAIL: test_b (test_b.ModB.test_b)\n",
        ]
        keys = flaky_detection_keys(texts)
        self.assertEqual(keys, {"test_a.ModA.test_a::test_a"})

    def test_load_and_save_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "baseline.json")
            data = _baseline()
            save_baseline(path, data)
            loaded = load_baseline(path)
            self.assertEqual(loaded["failures"], data["failures"])
            self.assertEqual(loaded["schema_version"], 1)

    def test_load_rejects_wrong_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "baseline.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"schema_version": 99, "failures": []}, handle)
            with self.assertRaises(ValueError):
                load_baseline(path)

    def test_tracker_verify_against_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "baseline.json")
            save_baseline(path, _baseline())
            tracker = RegressionBaselineTracker(path)
            self.assertTrue(tracker.verify_against_baseline())

    def test_tracker_verify_detects_injected_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "baseline.json")
            save_baseline(path, _baseline())
            tracker = RegressionBaselineTracker(path)
            injected = BaselineEntry(module="test_z.ModZ.test_injected",
                                     test="test_injected", outcome="FAIL")
            report = tracker.verify_against_injected_failure(injected)
            self.assertEqual(report.additional_failures, 1)
            self.assertEqual(report.new_count, 1)
            self.assertEqual(report.new[0].key, "test_z.ModZ.test_injected::test_injected")
            self.assertFalse(tracker.verify_against_baseline() is False)

    def test_tracker_report_with_capture_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "baseline.json")
            save_baseline(path, _baseline())
            text = (
                "FAIL: test_x (test_a.ModA.test_x)\n"
                "ERROR: test_y (test_b.ModB.test_y)\n"
                "Ran 12 tests\n"
            )
            tracker = RegressionBaselineTracker(path, capture_runner=lambda: text)
            report = tracker.report()
            self.assertEqual(report.additional_failures, 0)
            self.assertEqual(report.fresh_total, 2)
            self.assertTrue(report.verified_clean)

    def test_tracker_report_detects_new_via_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "baseline.json")
            save_baseline(path, _baseline())
            text = (
                "FAIL: test_x (test_a.ModA.test_x)\n"
                "ERROR: test_y (test_b.ModB.test_y)\n"
                "FAIL: test_new (test_d.ModD.test_new)\n"
            )
            tracker = RegressionBaselineTracker(path, capture_runner=lambda: text)
            report = tracker.report()
            self.assertEqual(report.additional_failures, 1)
            self.assertFalse(report.verified_clean)

    def test_real_baseline_file_loads_and_is_consistent(self):
        path = os.path.join(os.path.dirname(__file__), "regression_baseline.json")
        data = load_baseline(path)
        entries = baseline_entries(data)
        self.assertEqual(len(entries), data["total_failures"])
        self.assertEqual(
            data["total_failures"],
            data["fail_count"] + data["error_count"],
        )
        for entry in entries:
            self.assertIn(entry.outcome, ("FAIL", "ERROR"))
        # sorted, unique keys
        keys = [e.key for e in entries]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == "__main__":
    unittest.main()
