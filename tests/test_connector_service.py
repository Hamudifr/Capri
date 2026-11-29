"""Integration tests for the Capri connector HTTP service (S30).

The service module (``integrations.capri_connectors.service``) runs a stdlib
HTTP server around ``CapriConnectorHub``. It previously had no coverage — the
old test file skipped it as "needing live services". In credential-free mode
the hub wires no adapters, so the whole service is testable offline by running
a real ``ThreadingHTTPServer`` on an ephemeral port and exercising the routes
over HTTP.
"""
from __future__ import annotations

import http.client
import json
import threading
import unittest

from integrations.capri_connectors.base import ConnectorConfig
from integrations.capri_connectors.hub import CapriConnectorHub
from integrations.capri_connectors.service import make_server, _demo


class ConnectorServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        # Credential-free: no tokens in the environment -> no adapters wired.
        self.hub = CapriConnectorHub(ConnectorConfig.from_env())
        self.server = make_server("127.0.0.1", 0, self.hub)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.hub.close()

    def _request(self, method: str, path: str, body: bytes | None = None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"} if body else {}
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        data = resp.read()
        conn.close()
        return resp.status, json.loads(data) if data else {}

    def test_health_endpoints(self) -> None:
        for path in ("/", "/health"):
            status, payload = self._request("GET", path)
            self.assertEqual(status, 200)
            self.assertEqual(payload["service"], "capri-connector-service")
            self.assertEqual(payload["available"], self.hub.available)

    def test_audit_endpoint(self) -> None:
        status, payload = self._request("GET", "/audit")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["audit"]["sheets"], [])
        self.assertEqual(payload["audit"]["supabase"], [])

    def test_delivery_endpoint_reports_unconfigured(self) -> None:
        status, payload = self._request("GET", "/delivery")
        # Credential-free -> vercel not configured -> 400 with honest error.
        self.assertEqual(status, 400)
        self.assertFalse(payload["ok"])
        self.assertIn("VERCEL_TOKEN", payload["result"]["error"])

    def test_unknown_get_returns_404(self) -> None:
        status, payload = self._request("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_record_post_accepts_valid_body(self) -> None:
        # Inject a working linear adapter so the fan-out delivers and the
        # outcome is ok (200). Credential-free hubs have no adapters, which
        # would honestly report ok=false (400).
        from unittest.mock import Mock

        from integrations.capri_connectors.base import ConnectorResult

        linear = Mock()
        linear.create_issue.return_value = ConnectorResult(
            ok=True, action="linear.create_issue", target="Capri task")
        self.hub._linear = linear
        body = json.dumps({"title": "Capri task", "detail": "do things"}).encode()
        status, payload = self._request("POST", "/record", body)
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertIn("outcome", payload)
        self.assertIn("linear.create_issue", payload["outcome"]["delivered"])

    def test_record_post_rejects_invalid_json(self) -> None:
        status, payload = self._request("POST", "/record", b"{not json")
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    def test_record_post_rejects_missing_title(self) -> None:
        body = json.dumps({"detail": "no title"}).encode()
        status, payload = self._request("POST", "/record", body)
        self.assertEqual(status, 400)
        self.assertIn("title", payload["error"])

    def test_unknown_post_returns_404(self) -> None:
        status, payload = self._request("POST", "/nope", b"{}")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_server_metadata(self) -> None:
        self.assertEqual(self.server.daemon_threads, True)
        self.assertEqual(self.server.allow_reuse_address, True)


class DemoTests(unittest.TestCase):
    def test_demo_runs_offline_and_returns_zero(self) -> None:
        hub = CapriConnectorHub(ConnectorConfig.from_env())
        try:
            self.assertEqual(_demo(hub), 0)
        finally:
            hub.close()


if __name__ == "__main__":
    unittest.main()
