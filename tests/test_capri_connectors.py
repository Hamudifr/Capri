"""Tests for the Capri connector toolkit.

Covers the record model, each adapter's mapping (with the network mocked so no
tokens or live services are required), and the hub's fan-out / failure
isolation. Provider transport is mocked at the HttpClient.request boundary.
"""

from __future__ import annotations

import http.client
import unittest
from unittest.mock import patch, Mock

from integrations.capri_connectors import (
    CapriConnectorError,
    CapriConnectorHub,
    CapriRecord,
    ConnectorConfig,
    DiscordNotifier,
    LinearTracker,
    SheetsLedger,
    SupabaseStore,
    VercelReporter,
)
from integrations.capri_connectors.base import HttpClient


class RecordModelTests(unittest.TestCase):
    def test_stable_id(self):
        r1 = CapriRecord(kind="work_item", title="Same", detail="x")
        r2 = CapriRecord(kind="work_item", title="Same", detail="x")
        self.assertEqual(r1.id, r2.id)
        self.assertTrue(r1.id.startswith("rec-"))

    def test_different_titles_differ(self):
        a = CapriRecord(kind="work_item", title="A")
        b = CapriRecord(kind="work_item", title="B")
        self.assertNotEqual(a.id, b.id)

    def test_to_dict_shape(self):
        r = CapriRecord(kind="decision", title="Pick X", actor="capri-a")
        d = r.to_dict()
        self.assertEqual(d["kind"], "decision")
        self.assertEqual(d["actor"], "capri-a")
        self.assertEqual(d["refs"], {})

    def test_timestamp_iso(self):
        r = CapriRecord(kind="work_item", title="t")
        self.assertTrue(r.timestamp.endswith("Z"))


class HttpClientTests(unittest.TestCase):
    def test_http_error_wrapped(self):
        client = HttpClient(token="t", api_base="https://x")
        # A 500 response is raised as CapriConnectorError (not retried).
        conn = Mock()
        resp = Mock()
        resp.status = 500
        resp.read.return_value = b"boom"
        conn.getresponse.return_value = resp
        with patch.object(HttpClient, "_get_conn", return_value=conn):
            with self.assertRaises(CapriConnectorError):
                client.request("GET", "/path", body=None)

    def test_connection_reused_for_same_host(self):
        client = HttpClient(token="t", api_base="https://x")
        conn = Mock()
        resp = Mock()
        resp.status = 200
        resp.read.return_value = b'{"ok": true}'
        conn.getresponse.return_value = resp
        with patch.object(HttpClient, "_get_conn", return_value=conn):
            client.request("GET", "/a", body=None)
            client.request("GET", "/b", body=None)
        # Both calls must reuse the SAME pooled connection (one handshake).
        self.assertEqual(conn.request.call_count, 2)

    def test_stale_connection_retried_once(self):
        client = HttpClient(token="t", api_base="https://x")
        resp = Mock()
        resp.status = 200
        resp.read.return_value = b'{"ok": true}'
        # First connection is stale (raises), second succeeds.
        stale = Mock()
        stale.request.side_effect = http.client.RemoteDisconnected("stale")
        fresh = Mock()
        fresh.getresponse.return_value = resp
        with patch.object(HttpClient, "_get_conn", side_effect=[stale, fresh]), \
                patch.object(HttpClient, "_drop") as drop:
            result = client.request("GET", "/path", body=None)
        self.assertTrue(result)
        self.assertEqual(drop.call_count, 1)  # stale dropped, fresh reused

    def test_close_clears_pool(self):
        client = HttpClient(token="t", api_base="https://x")
        conn = Mock()
        # Simulate a pooled connection (as the real _get_conn would store).
        client._pool[("https", "x", None)] = conn
        self.assertTrue(client._pool)
        client.close()
        self.assertFalse(client._pool)
        conn.close.assert_called_once()


class LinearTrackerTests(unittest.TestCase):
    def _tracker(self):
        return LinearTracker(token="tok", team_id="team-1")

    def test_create_issue_maps_record(self):
        tracker = self._tracker()
        record = CapriRecord(kind="work_item", title="Add skill",
                             detail="body", actor="capri-a")
        fake = {"issueCreate": {"success": True, "issue": {
            "id": "iid", "identifier": "CAP-1", "url": "https://x/CAP-1",
            "title": "Add skill"}}}
        with patch.object(tracker.client, "request",
                          return_value=fake) as mock_req:
            res = tracker.create_issue(record)
        self.assertTrue(res.ok)
        self.assertEqual(res.external_id, "CAP-1")
        # The graphql body carried the team id and attributed description.
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["body"]["variables"]["input"]["teamId"],
                         "team-1")
        desc = kwargs["body"]["variables"]["input"]["description"]
        self.assertIn("capri-a", desc)

    def test_missing_team_raises(self):
        tracker = LinearTracker(token="tok", team_id="")
        with self.assertRaises(CapriConnectorError):
            tracker.create_issue(CapriRecord(kind="work_item", title="x"))

    def test_missing_token_raises(self):
        with self.assertRaises(CapriConnectorError):
            LinearTracker(token="", team_id="t")

    def test_list_issues(self):
        tracker = self._tracker()
        fake = {"issues": {"nodes": [{"id": "1", "identifier": "CAP-1"}]}}
        with patch.object(tracker.client, "request", return_value=fake):
            nodes = tracker.list_issues(limit=5)
        self.assertEqual(len(nodes), 1)


class SheetsLedgerTests(unittest.TestCase):
    def _ledger(self, sid="sheet-1"):
        return SheetsLedger(token="tok", spreadsheet_id=sid)

    def test_append_writes_row(self):
        ledger = self._ledger()
        record = CapriRecord(kind="work_item", title="T", actor="capri-a",
                             refs={"linear": "CAP-1"})
        with patch.object(ledger, "ensure_ledger", return_value="sheet-1"), \
                patch.object(ledger.client, "request",
                             return_value={"updates": {"rowsAdded": 1}}) as req:
            res = ledger.append(record)
        self.assertTrue(res.ok)
        _, kwargs = req.call_args
        self.assertEqual(kwargs["body"]["values"][0][0], record.id)
        self.assertEqual(kwargs["body"]["values"][0][4], "capri-a")

    def test_read_rows(self):
        ledger = self._ledger()
        with patch.object(ledger.client, "request",
                          return_value={"values": [["id", "ts"]]}):
            rows = ledger.read_rows()
        self.assertEqual(rows, [["id", "ts"]])

    def test_no_spreadsheet_raises_on_read(self):
        ledger = SheetsLedger(token="tok", spreadsheet_id="")
        with self.assertRaises(CapriConnectorError):
            ledger.read_rows()

    def test_ensure_ledger_header_check_cached(self):
        ledger = self._ledger()
        record = CapriRecord(kind="work_item", title="T")
        # First append: header check GET + append POST.
        # Second append: header check is cached, only append POST.
        with patch.object(ledger.client, "request",
                          return_value={"updates": {"rowsAdded": 1}}) as req:
            ledger.append(record)
            ledger.append(record)
        # Two append POSTs, but only one header-check GET (the GET is cached).
        gets = [c for c in req.call_args_list if c.args[0] == "GET"]
        posts = [c for c in req.call_args_list if c.args[0] == "POST"]
        self.assertEqual(len(posts), 2)
        self.assertEqual(len(gets), 1)


class SupabaseStoreTests(unittest.TestCase):
    def _store(self):
        return SupabaseStore("https://x", "key", "ref", table="capri_records")

    def test_insert_maps_record(self):
        store = self._store()
        record = CapriRecord(kind="work_item", title="T", actor="capri-a")
        with patch.object(store, "ensure_table"), \
                patch.object(store.base, "request",
                             return_value=[{"id": record.id}]) as mock_req:
            res = store.insert(record)
        self.assertTrue(res.ok)
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["body"]["actor"], "capri-a")

    def test_query_returns_list(self):
        store = self._store()
        with patch.object(store.base, "request",
                          return_value=[{"id": "1"}, {"id": "2"}]):
            rows = store.query(limit=10)
        self.assertEqual(len(rows), 2)

    def test_missing_creds_raise(self):
        with self.assertRaises(CapriConnectorError):
            SupabaseStore("", "key", "ref")

    def test_ensure_table_runs_once(self):
        store = self._store()
        record = CapriRecord(kind="work_item", title="T")
        with patch.object(store.base, "request",
                          return_value=[{"id": record.id}]) as req:
            store.insert(record)
            store.insert(record)
            store.insert(record)
        # ensure_table caches: only the first insert triggers the SQL call,
        # the two later inserts skip it (resource optimization).
        sql_calls = [c for c in req.call_args_list
                     if "query" in (c.kwargs.get("body") or {})]
        self.assertEqual(len(sql_calls), 1)
        self.assertEqual(store._table_ensured, True)

    def test_ensure_table_manual_caches(self):
        store = self._store()
        with patch.object(store.base, "request", return_value={}) as req:
            store.ensure_table()
            store.ensure_table()
        self.assertEqual(req.call_count, 1)


class VercelReporterTests(unittest.TestCase):
    def _reporter(self):
        return VercelReporter(token="tok")

    def test_status_summary(self):
        reporter = self._reporter()
        projects = [{"id": "p1", "name": "app"}]
        dep = {"state": "READY", "url": "https://app.vercel.app",
               "createdAt": "2026-11-29T00:00:00Z"}
        with patch.object(reporter, "list_projects", return_value=projects), \
                patch.object(reporter, "latest_deployment", return_value=dep):
            res = reporter.status_summary()
        self.assertTrue(res.ok)
        self.assertEqual(res.payload["count"], 1)
        self.assertEqual(res.payload["projects"][0]["latest_state"], "READY")

    def test_missing_token_raises(self):
        with self.assertRaises(CapriConnectorError):
            VercelReporter(token="")

    def test_status_summary_single_project_skips_listing(self):
        reporter = self._reporter()
        dep = {"state": "READY", "url": "https://app.vercel.app",
               "createdAt": "2026-11-29T00:00:00Z"}
        # With a known project_id: no project listing, one deployment read.
        with patch.object(reporter, "list_projects") as list_projects, \
                patch.object(reporter, "latest_deployment", return_value=dep) as latest:
            res = reporter.status_summary(project_id="proj-1")
        list_projects.assert_not_called()
        latest.assert_called_once_with("proj-1")
        self.assertTrue(res.ok)
        self.assertEqual(res.payload["count"], 1)
        self.assertEqual(res.payload["projects"][0]["project"], "proj-1")


class DiscordNotifierTests(unittest.TestCase):
    def _notifier(self):
        return DiscordNotifier(webhook_url="https://discord.com/api/webhooks/x")

    def test_format_includes_attribution(self):
        n = self._notifier()
        record = CapriRecord(kind="work_item", title="Ship it",
                             actor="capri-a", source="capri",
                             refs={"linear": "CAP-5"})
        msg = n._format(record)
        self.assertIn("**work_item** — Ship it", msg)
        self.assertIn("capri-a", msg)
        self.assertIn("CAP-5", msg)

    def test_short_message_single_post(self):
        n = self._notifier()
        record = CapriRecord(kind="work_item", title="Short")
        with patch.object(n.client, "request", return_value={}) as req:
            res = n.send(record)
        self.assertTrue(res.ok)
        req.assert_called_once()
        _, kwargs = req.call_args
        self.assertEqual(kwargs["body"]["content"], n._format(record))
        self.assertEqual(kwargs["body"]["allowed_mentions"], {"parse": []})

    def test_long_message_splits(self):
        n = self._notifier()
        record = CapriRecord(kind="work_item", title="T",
                             detail="x" * 5000)
        with patch.object(n.client, "request", return_value={}) as req:
            res = n.send(record)
        self.assertTrue(res.ok)
        self.assertEqual(req.call_count, 3)  # 5000+ chars -> 3 x 2000
        self.assertEqual(res.payload["messages"], 3)

    def test_username_applied(self):
        n = DiscordNotifier(webhook_url="https://discord.com/api/webhooks/x",
                            username="Capri")
        record = CapriRecord(kind="work_item", title="T")
        with patch.object(n.client, "request", return_value={}) as req:
            n.send(record)
        _, kwargs = req.call_args
        self.assertEqual(kwargs["body"]["username"], "Capri")

    def test_missing_webhook_raises(self):
        with self.assertRaises(CapriConnectorError):
            DiscordNotifier(webhook_url="")

    def test_relay_dispatches_workflow(self):
        n = DiscordNotifier(
            webhook_url="https://discord.com/api/webhooks/x",
            relay_repo="me/repo",
            relay_token="gh-token",
            relay_workflow="discord-relay.yml",
            relay_ref="main",
        )
        record = CapriRecord(kind="work_item", title="Via relay")
        with patch.object(n.client, "request") as direct, \
                patch.object(HttpClient, "request", return_value={}) as relay:
            res = n.send(record)
        # direct path must NOT be used in relay mode
        direct.assert_not_called()
        # relay path posts to the workflow-dispatch endpoint on api.github.com
        relay.assert_called_once()
        args, kwargs = relay.call_args
        method, url = args[0], args[1]
        self.assertEqual(method, "POST")
        self.assertIn("/repos/me/repo/actions/workflows/", url)
        self.assertIn("dispatches", url)
        body = kwargs["body"]
        self.assertEqual(body["ref"], "main")
        self.assertEqual(body["inputs"]["content"], n._format(record))
        self.assertEqual(body["inputs"]["webhook"], "https://discord.com/api/webhooks/x")
        self.assertTrue(res.ok)
        self.assertEqual(res.payload["mode"], "relay")

    def test_relay_token_used_in_headers(self):
        n = DiscordNotifier(
            webhook_url="https://discord.com/api/webhooks/x",
            relay_repo="me/repo",
            relay_token="gh-token",
        )
        record = CapriRecord(kind="work_item", title="T")
        captured = {}

        def fake_request(self, method, path, *, body=None, timeout=30):
            captured["headers"] = self._headers(body is not None)
            return {}

        with patch.object(HttpClient, "request", fake_request):
            n.send(record)
        self.assertEqual(captured["headers"]["Authorization"], "Bearer gh-token")
        self.assertIn("Accept", captured["headers"])


class HubTests(unittest.TestCase):
    def _config(self, **kw):
        base = dict(linear_token="lt", sheets_token="st",
                    supabase_url="https://sb", supabase_key="sk",
                    supabase_ref="ref", linear_team_id="team-1")
        base.update(kw)
        return ConnectorConfig(**base)

    def test_available_targets(self):
        hub = CapriConnectorHub(self._config())
        self.assertEqual(
            set(hub.available), {"linear", "sheets", "supabase"})

    def test_discord_in_available_and_fanout(self):
        hub = CapriConnectorHub(self._config(discord_webhook="https://x"))
        self.assertIn("discord", hub.available)
        with patch.object(hub._linear, "create_issue",
                          return_value=_ok("linear.create_issue", "CAP-1")), \
                patch.object(hub._sheets, "append",
                             return_value=_ok("sheets.append")), \
                patch.object(hub._supabase, "insert",
                             return_value=_ok("supabase.insert")), \
                patch.object(hub._discord, "send",
                             return_value=_ok("discord.send")):
            outcome = hub.record_work_item("Ship thing", actor="capri-a")
        self.assertTrue(outcome.ok)
        self.assertIn("discord.send", outcome.delivered)
        self.assertEqual(len(outcome.delivered), 4)

    def test_discord_failure_isolated(self):
        hub = CapriConnectorHub(self._config(discord_webhook="https://x"))
        with patch.object(hub._linear, "create_issue",
                          return_value=_ok("linear.create_issue")), \
                patch.object(hub._sheets, "append",
                             return_value=_ok("sheets.append")), \
                patch.object(hub._supabase, "insert",
                             return_value=_ok("supabase.insert")), \
                patch.object(hub._discord, "send",
                             side_effect=CapriConnectorError("discord down")):
            outcome = hub.record_work_item("Ship thing")
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.failed, ["discord.send"])
        self.assertEqual(len(outcome.delivered), 3)

    def test_fanout_writes_all(self):
        hub = CapriConnectorHub(self._config())
        with patch.object(hub._linear, "create_issue",
                          return_value=_ok("linear.create_issue", "CAP-1")), \
                patch.object(hub._sheets, "append",
                             return_value=_ok("sheets.append")), \
                patch.object(hub._supabase, "insert",
                             return_value=_ok("supabase.insert")):
            outcome = hub.record_work_item("Ship thing", actor="capri-a")
        self.assertTrue(outcome.ok)
        self.assertEqual(len(outcome.delivered), 3)
        self.assertEqual(outcome.failed, [])

    def test_failure_isolated_per_target(self):
        hub = CapriConnectorHub(self._config())
        with patch.object(hub._linear, "create_issue",
                          side_effect=CapriConnectorError("linear down")), \
                patch.object(hub._sheets, "append",
                             return_value=_ok("sheets.append")), \
                patch.object(hub._supabase, "insert",
                             return_value=_ok("supabase.insert")):
            outcome = hub.record_work_item("Ship thing")
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.failed, ["linear.create_issue"])
        self.assertEqual(len(outcome.delivered), 2)

    def test_linear_ref_captured(self):
        hub = CapriConnectorHub(self._config())
        with patch.object(hub._linear, "create_issue",
                          return_value=_ok("linear.create_issue", "CAP-9")), \
                patch.object(hub._sheets, "append",
                             return_value=_ok("sheets.append")), \
                patch.object(hub._supabase, "insert",
                             return_value=_ok("supabase.insert")):
            outcome = hub.record_work_item("Track it")
        self.assertEqual(outcome.record.refs.get("linear"), "CAP-9")

    def test_credential_free_hub(self):
        hub = CapriConnectorHub(ConnectorConfig())
        self.assertEqual(hub.available, [])
        outcome = hub.record_work_item("x")
        self.assertFalse(outcome.ok)

    def test_audit_reads_back(self):
        hub = CapriConnectorHub(self._config())
        with patch.object(hub._sheets, "read_rows", return_value=[["id"]]), \
                patch.object(hub._supabase, "query", return_value=[{"id": "1"}]):
            audit = hub.audit()
        self.assertEqual(audit["sheets"], [["id"]])
        self.assertEqual(audit["supabase"], [{"id": "1"}])

    def test_delivery_report_unconfigured(self):
        hub = CapriConnectorHub(self._config(vercel_token=""))
        res = hub.delivery_report()
        self.assertFalse(res.ok)
        self.assertIn("VERCEL_TOKEN", res.error)

    def test_config_from_env(self):
        with patch.dict("os.environ", {
                "LINEAR_API_KEY": "lt", "GOOGLE_SHEETS_TOKEN": "st",
                "SUPABASE_URL": "https://sb", "SUPABASE_KEY": "sk",
                "SUPABASE_REF": "ref", "LINEAR_TEAM_ID": "team-1"},
                clear=False):
            cfg = ConnectorConfig.from_env()
        self.assertEqual(cfg.linear_token, "lt")
        self.assertEqual(cfg.supabase_table, "capri_records")


def _ok(action: str, external_id: str = "") -> object:
    """Build a successful ConnectorResult for hub tests."""
    from integrations.capri_connectors.base import ConnectorResult
    return ConnectorResult(ok=True, action=action, target="t",
                           external_id=external_id)


if __name__ == "__main__":
    unittest.main()
