"""Tests for the Capri Discord bot command logic.

The gateway wiring (bot.py) imports discord.py and needs a live connection, so
it is not tested here. The pure ``commands.handle`` function is fully tested
with a mocked hub, so the Capri behavior is verifiable credential-free.
"""

from __future__ import annotations

import unittest
from unittest.mock import Mock

from integrations.capri_discord_bot.commands import (
    HELP,
    PREFIX,
    handle,
)
from integrations.capri_connectors.base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
)


def _outcome(record, delivered, failed=None):
    """Build a minimal RecordOutcome-like object for handle()."""
    o = Mock()
    o.record = record
    o.delivered = delivered
    o.failed = failed or []
    return o


class HandleTests(unittest.TestCase):
    def setUp(self):
        self.hub = Mock()

    def test_empty_returns_help(self):
        self.assertEqual(handle(self.hub, ""), HELP)
        self.assertEqual(handle(self.hub, "   "), HELP)

    def test_help_command(self):
        self.assertEqual(handle(self.hub, "help"), HELP)
        self.assertEqual(handle(self.hub, "?"), HELP)

    def test_unknown_command(self):
        reply = handle(self.hub, "frobnicate")
        self.assertIn("Unknown command", reply)
        self.assertIn(PREFIX, reply)

    def test_targets(self):
        self.hub.available = ["linear", "sheets", "discord"]
        reply = handle(self.hub, "targets")
        self.assertIn("linear", reply)
        self.assertIn("sheets", reply)
        self.assertIn("discord", reply)

    def test_targets_empty(self):
        self.hub.available = []
        reply = handle(self.hub, "targets")
        self.assertIn("none", reply)

    def test_record_with_detail(self):
        record = CapriRecord(kind="work_item", title="Ship it", detail="Done")
        self.hub.record_work_item.return_value = _outcome(
            record, ["linear.create_issue", "discord.send"])
        reply = handle(self.hub, "record Ship it | Done")
        self.hub.record_work_item.assert_called_once_with(
            "Ship it", detail="Done")
        self.assertIn("Ship it", reply)
        self.assertIn("linear.create_issue", reply)
        self.assertIn("discord.send", reply)

    def test_record_without_detail(self):
        record = CapriRecord(kind="work_item", title="Just title")
        self.hub.record_work_item.return_value = _outcome(record, ["sheets.append"])
        reply = handle(self.hub, "record Just title")
        self.hub.record_work_item.assert_called_once_with("Just title", detail="")
        self.assertIn("Just title", reply)
        self.assertIn("sheets.append", reply)

    def test_record_missing_title(self):
        reply = handle(self.hub, "record")
        self.assertIn("Usage", reply)
        self.hub.record_work_item.assert_not_called()

    def test_record_failure_isolated(self):
        record = CapriRecord(kind="work_item", title="Partial")
        self.hub.record_work_item.return_value = _outcome(
            record, ["sheets.append"], failed=["supabase.insert"])
        reply = handle(self.hub, "record Partial")
        self.assertIn("sheets.append", reply)
        self.assertIn("supabase.insert", reply)

    def test_record_hub_raises(self):
        self.hub.record_work_item.side_effect = CapriConnectorError("boom")
        reply = handle(self.hub, "record X")
        self.assertIn("Record failed", reply)
        self.assertIn("boom", reply)

    def test_audit(self):
        self.hub.audit.return_value = {
            "sheets": [["1"], ["2"]],
            "supabase": [{"id": "a"}],
        }
        reply = handle(self.hub, "audit")
        self.assertIn("Sheets rows: `2`", reply)
        self.assertIn("Supabase records: `1`", reply)

    def test_audit_with_errors(self):
        self.hub.audit.return_value = {
            "sheets": [], "supabase": [],
            "sheets_error": "nope", "supabase_error": "bad",
        }
        reply = handle(self.hub, "audit")
        self.assertIn("nope", reply)
        self.assertIn("bad", reply)

    def test_delivery_ok(self):
        res = ConnectorResult(ok=True, action="vercel.status_summary",
                              target="vercel",
                              payload={"count": 1, "projects": [
                                  {"project": "Capri", "latest_state": "READY",
                                   "url": "https://capri.vercel.app"}]})
        self.hub.delivery_report.return_value = res
        reply = handle(self.hub, "delivery")
        self.assertIn("Capri", reply)
        self.assertIn("READY", reply)
        self.assertIn("capri.vercel.app", reply)

    def test_delivery_unavailable(self):
        res = ConnectorResult(ok=False, action="vercel.status_summary",
                              target="vercel", error="VERCEL_TOKEN not set")
        self.hub.delivery_report.return_value = res
        reply = handle(self.hub, "delivery")
        self.assertIn("VERCEL_TOKEN not set", reply)


if __name__ == "__main__":
    unittest.main()
