"""Tests for capri_runtime.gateway_smoke_test - smoke test report contract."""
from __future__ import annotations

import unittest

from capri_runtime.gateway_smoke_test import (
    SmokeTestError,
    SmokeTestLedger,
    SmokeTestReport,
    failure_next_check,
)


def _ok(**overrides):
    base = dict(
        local_api_healthy=True, gateway_probe_status=401, gateway_log_confirmed=True,
        remote_callback_observed=True, task_terminal=True, answer_matched=True,
        route_restored=True, blocker="",
    )
    base.update(overrides)
    return SmokeTestReport(**base)


class SmokeTestReportTests(unittest.TestCase):

    def test_full_pass(self) -> None:
        self.assertTrue(_ok().passed)

    def test_checkpoint_failure_blocks_pass(self) -> None:
        for field in ("local_api_healthy", "gateway_log_confirmed",
                      "remote_callback_observed", "task_terminal",
                      "answer_matched", "route_restored"):
            self.assertFalse(_ok(**{field: False}).passed, field)

    def test_blocker_blocks_pass(self) -> None:
        self.assertFalse(_ok(blocker="route restoration failed").passed)

    def test_checkpoint_lookup(self) -> None:
        report = _ok()
        self.assertTrue(report.checkpoint("answer_matched"))
        self.assertTrue(report.checkpoint("route_restored"))
        with self.assertRaises(SmokeTestError):
            report.checkpoint("nonexistent")

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(SmokeTestError):
            _ok(blocker="x" * 600)
        with self.assertRaises(SmokeTestError):
            _ok(local_api_healthy="yes")
        with self.assertRaises(SmokeTestError):
            _ok(gateway_probe_status="401")
        with self.assertRaises(SmokeTestError):
            _ok(gateway_probe_status=True)


class FailureNextCheckTests(unittest.TestCase):

    def test_decision_table_entries(self) -> None:
        self.assertIn("restore the original route",
                      failure_next_check("web_page_loads_api_fails"))
        self.assertIn("tunnel lifetime",
                      failure_next_check("gateway_probe_connection_error"))
        self.assertIn("tunnel lifetime",
                      failure_next_check("gateway_probe_404"))
        self.assertIn("callback path",
                      failure_next_check("gateway_probe_auth_no_log"))
        self.assertIn("dispatcher",
                      failure_next_check("task_stays_queued_or_running"))
        self.assertIn("redacted error",
                      failure_next_check("task_wrong_answer"))

    def test_normalization(self) -> None:
        self.assertIn("tunnel lifetime", failure_next_check("Gateway Probe 404"))
        self.assertIn("tunnel lifetime", failure_next_check("gateway-probe-404"))

    def test_unknown_falls_back(self) -> None:
        self.assertTrue(failure_next_check("something-else").startswith("re-inspect"))

    def test_invalid_input_rejected(self) -> None:
        with self.assertRaises(SmokeTestError):
            failure_next_check("")
        with self.assertRaises(SmokeTestError):
            failure_next_check("   ")


class SmokeTestLedgerTests(unittest.TestCase):

    def test_record_and_retrieve(self) -> None:
        led = SmokeTestLedger(max_size=4)
        report = _ok()
        led.record(report)
        self.assertEqual(led.count(), 1)
        self.assertEqual(led.reports(), (report,))

    def test_bounded_fifo(self) -> None:
        led = SmokeTestLedger(max_size=2)
        for _ in range(4):
            led.record(_ok())
        self.assertEqual(led.count(), 2)

    def test_invalid_report_rejected(self) -> None:
        led = SmokeTestLedger()
        with self.assertRaises(SmokeTestError):
            led.record("not-a-report")

    def test_invalid_max_size_rejected(self) -> None:
        with self.assertRaises(SmokeTestError):
            SmokeTestLedger(max_size=0)
        with self.assertRaises(SmokeTestError):
            SmokeTestLedger(max_size=100)


if __name__ == "__main__":
    unittest.main()
