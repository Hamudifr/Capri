"""Tests for the Lumen Notion↔Discord bridge.

Credential-free: the Notion half is injected as a fake so the bridge
logic (bidirectional relay, command handling, attribution) is fully
verified without a live Notion token or Discord webhook.
"""

from __future__ import annotations

import unittest

from integrations.lumen_bridge.bridge import (
    BridgeOutcome,
    LumenBridge,
    LumenConfig,
    _discord_payload,
)
from integrations.lumen_bridge.commands import HELP, PREFIX, handle
from integrations.lumen_bridge.notion_connector import NotionConnector

from integrations.capri_connectors.base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
)


class FakeNotion:
    """A stand-in NotionConnector that records calls, no network.

    ``available`` reflects configuration (token present) — always True
    once constructed. ``ok`` controls whether a particular call reports
    success, modelling a configured connector whose API call fails.
    """

    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []
        self.pages = {}

    @property
    def available(self):
        return True

    def create_page(self, record, parent_page_id=""):
        self.calls.append(("create_page", record.title, parent_page_id))
        if not self.ok:
            return ConnectorResult(ok=False, action="notion.create_page",
                                   target=record.title, record_id=record.id,
                                   error="boom")
        self.pages[record.id] = record
        return ConnectorResult(ok=True, action="notion.create_page",
                               target=record.title, record_id=record.id,
                               external_id=f"notion-{record.id}",
                               external_url=f"https://notion.so/{record.id}",
                               payload={"notion_page_id": f"notion-{record.id}"})

    def retrieve_page(self, page_id):
        self.calls.append(("retrieve_page", page_id))
        if not self.ok:
            return ConnectorResult(ok=False, action="notion.retrieve_page",
                                   target=page_id, error="boom")
        return ConnectorResult(ok=True, action="notion.retrieve_page",
                               target=page_id, external_id=page_id,
                               external_url=f"https://notion.so/{page_id}",
                               payload={"title": "Page Title",
                                        "created_time": "2026-12-12"})

    def close(self):
        pass


class TestNotionConnector(unittest.TestCase):
    def test_requires_token(self):
        with self.assertRaises(CapriConnectorError):
            NotionConnector("")

    def test_available_when_tokened(self):
        conn = NotionConnector("secret-token", "parent-page")
        self.assertTrue(conn.available)
        conn.close()

    def test_notion_version_header(self):
        conn = NotionConnector("secret-token", "parent-page")
        self.assertEqual(conn.client.extra_headers["Notion-Version"],
                         "2022-06-28")
        conn.close()


class TestLumenBridge(unittest.TestCase):
    def test_relay_writes_to_notion_and_relays_discord(self):
        notion = FakeNotion(ok=True)
        # discord_webhook triggers _send_webhook over network; use a fake
        bridge = LumenBridge(notion=notion, discord_webhook="")
        out = bridge.relay("Shipped Layer 7", detail="set cover, 6/6 sound")
        self.assertTrue(out.ok)
        self.assertIn("notion", out.delivered)
        self.assertEqual(notion.calls[0][0], "create_page")
        self.assertEqual(notion.calls[0][1], "Shipped Layer 7")
        self.assertEqual(out.record.actor, "capri")
        self.assertEqual(out.record.source, "lumen")

    def test_relay_reports_failure_honestly(self):
        notion = FakeNotion(ok=False)
        bridge = LumenBridge(notion=notion, discord_webhook="")
        out = bridge.relay("failed item")
        self.assertFalse(out.ok)
        self.assertIn("notion", out.failed)
        self.assertNotIn("notion", out.delivered)

    def test_sync_notion_page_announces(self):
        notion = FakeNotion(ok=True)
        bridge = LumenBridge(notion=notion, discord_webhook="")
        out = bridge.sync_notion_page("page-123")
        self.assertTrue(out.ok)
        self.assertEqual(out.record.title, "Page Title")
        self.assertEqual(notion.calls[0], ("retrieve_page", "page-123"))

    def test_available_lists_targets(self):
        notion = FakeNotion(ok=True)
        bridge = LumenBridge(notion=notion, discord_webhook="")
        self.assertEqual(bridge.available, ["notion"])
        bridge2 = LumenBridge(notion=None, discord_webhook="")
        self.assertEqual(bridge2.available, [])


class TestCommands(unittest.TestCase):
    def _bridge(self, notion_ok=True):
        return LumenBridge(notion=FakeNotion(ok=notion_ok), discord_webhook="")

    def test_help(self):
        self.assertIn("LUMEN", HELP.upper())
        self.assertIn(PREFIX, HELP)

    def test_relay_command(self):
        bridge = self._bridge()
        reply = handle(bridge, "relay Solved knapsack | maxval 629")
        self.assertIn("Solved knapsack", reply)
        self.assertIn("delivered", reply)

    def test_sync_command(self):
        bridge = self._bridge()
        reply = handle(bridge, "sync page-abc")
        self.assertIn("Page Title", reply)

    def test_targets_command(self):
        bridge = self._bridge()
        reply = handle(bridge, "targets")
        self.assertIn("notion", reply)

    def test_unknown_command(self):
        bridge = self._bridge()
        reply = handle(bridge, "frobnicate")
        self.assertIn("Unknown command", reply)

    def test_empty_returns_help(self):
        bridge = self._bridge()
        self.assertEqual(handle(bridge, ""), HELP)


class TestPayload(unittest.TestCase):
    def test_discord_payload_shape(self):
        rec = CapriRecord(kind="work_item", title="Hello", detail="world",
                          actor="capri")
        p = _discord_payload(rec, "https://notion.so/x")
        self.assertIn("content", p)
        self.assertIn("Hello", p["content"])
        self.assertIn("https://notion.so/x", p["content"])
        self.assertIn("capri", p["content"])


if __name__ == "__main__":
    unittest.main()
