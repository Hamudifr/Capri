"""Regression tests for the Layer 30 self-improvement receipt contract."""
from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from swarm_self_improve import (
    SelfImprovementOrchestrator,
    _print_persistence_status,
)


class SelfImprovementOrchestratorPersistenceTests(unittest.TestCase):
    def _orchestrator(self, results_path: Path) -> SelfImprovementOrchestrator:
        orchestrator = SelfImprovementOrchestrator(
            results_path=str(results_path)
        )
        receipts = {
            "_stage_registry": {"skills_loaded": 1, "skills_invalid": 0},
            "_stage_digest": {"events": 1, "active_days": 1},
            "_stage_bughunt": {"findings": 0, "high_severity": 0},
            "_stage_evolution": {"proposals": 0, "proposed": 0, "dismissed": 0},
            "_stage_adoption": {"adopted": [], "held": [], "closed_loop": True},
            "_stage_apply": {"applied": [], "refused": [], "reverified": True},
            "_stage_solver_evolution": {
                "targets": [], "applied": [], "baseline_retained": [],
                "reverified": True,
            },
            "_stage_audit": {"level": "LOW", "flags": []},
        }
        for name, receipt in receipts.items():
            setattr(orchestrator, name, lambda receipt=receipt: receipt)
        return orchestrator

    def test_cli_reports_persisted_receipt_only_when_written(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            _print_persistence_status(
                {"receipt_persistence": {"status": "written"}},
                "results.jsonl",
            )
        self.assertEqual(
            output.getvalue().strip(),
            "ledger persisted -> results.jsonl",
        )

    def test_cli_reports_unconfirmed_receipt_without_claiming_success(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            _print_persistence_status(
                {
                    "receipt_persistence": {
                        "status": "unconfirmed",
                        "error": "disk unavailable",
                    }
                },
                "results.jsonl",
            )
        rendered = output.getvalue()
        self.assertIn("ledger persistence unconfirmed -> results.jsonl", rendered)
        self.assertIn("persistence error: disk unavailable", rendered)
        self.assertNotIn("ledger persisted ->", rendered)

    def test_successful_run_writes_one_parseable_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            report = self._orchestrator(path).run()

            self.assertEqual(report["health"], "healthy")
            self.assertEqual(
                report["receipt_persistence"]["status"], "written"
            )
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            stored = json.loads(lines[0])
            self.assertEqual(stored["health"], "healthy")
            self.assertEqual(
                stored["receipt_persistence"]["status"], "written"
            )
            self.assertEqual(stored, report)
            self.assertEqual(len(stored["stages"]), 8)

    def test_receipt_serialization_failure_downgrades_health(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            orchestrator = self._orchestrator(path)
            orchestrator._stage_registry = lambda: {
                "skills_loaded": 1,
                "not_json_serializable": object(),
            }

            report = orchestrator.run()

            self.assertEqual(report["health"], "degraded")
            self.assertEqual(
                report["receipt_persistence"]["status"], "unconfirmed"
            )
            self.assertEqual(
                report["receipt_persistence"]["error_type"], "TypeError"
            )
            self.assertEqual(len(report["stages"]), 8)
            self.assertEqual(path.read_text(encoding="utf-8"), "")

    def test_receipt_write_failure_downgrades_health(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing" / "results.jsonl"
            report = self._orchestrator(path).run()

            self.assertEqual(report["health"], "degraded")
            self.assertEqual(
                report["receipt_persistence"]["status"], "unconfirmed"
            )
            self.assertEqual(
                report["receipt_persistence"]["error_type"],
                "FileNotFoundError",
            )
            self.assertIn("receipt persistence", report["verdict"].lower())
            self.assertEqual(len(report["stages"]), 8)
            self.assertEqual(report["stage_errors"], [])
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
