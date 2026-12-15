"""HTTP service + CLI for the Capri connector toolkit.

Runs a small stdlib HTTP service so Capri's attributed records can be pushed
to the team's real tools from anywhere — and so the toolkit is demonstrable as
a live service. Endpoints mirror the hub: record a work item, read the audit
trail, and get a Vercel delivery report.

Credential-free demo mode is available so the service starts and is testable
without tokens.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .base import ConnectorConfig
from .hub import CapriConnectorHub


class _Handler(BaseHTTPRequestHandler):
    hub: CapriConnectorHub
    server_version = "CapriConnectorService/1.0"

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/" or self.path == "/health":
            self._send_json(200, {
                "service": "capri-connector-service",
                "available": self.hub.available,
            })
            return
        if self.path == "/audit":
            self._send_json(200, {"ok": True, "audit": self.hub.audit()})
            return
        if self.path == "/delivery":
            res = self.hub.delivery_report()
            self._send_json(200 if res.ok else 400,
                            {"ok": res.ok, "result": res.to_dict()})
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/record":
            self._send_json(404, {"error": "not found"})
            return
        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError):
            self._send_json(400, {"error": "invalid JSON body"})
            return
        title = (body.get("title") or "").strip()
        if not title:
            self._send_json(400, {"error": "title is required"})
            return
        outcome = self.hub.record_work_item(
            title,
            detail=body.get("detail", ""),
            actor=body.get("actor", "capri"),
            kind=body.get("kind", "work_item"),
            source=body.get("source", "capri"),
            to_linear=bool(body.get("to_linear", True)),
            to_sheets=bool(body.get("to_sheets", True)),
            to_supabase=bool(body.get("to_supabase", True)),
            to_discord=bool(body.get("to_discord", True)),
        )
        self._send_json(200 if outcome.ok else 400,
                        {"ok": outcome.ok, "outcome": outcome.to_dict()})

    def log_message(self, fmt, *args):  # keep the preview log clean
        pass


def make_server(host: str, port: int,
                hub: CapriConnectorHub) -> ThreadingHTTPServer:
    class _Server(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    handler = type("BoundHandler", (_Handler,), {"hub": hub})
    return _Server((host, port), handler)


def _demo(hub: CapriConnectorHub) -> int:
    """Credential-free demo: show what would be pushed and the format."""
    outcome = hub.record_work_item(
        "Capri connector toolkit demo",
        detail="**Demo record** — no tokens configured, so this only shows "
               "the record shape and which targets are available.",
        actor="capri", kind="work_item",
        to_linear=False, to_sheets=False, to_supabase=False)
    print(f"Available targets: {hub.available or 'none (credential-free)'}")
    print(json.dumps(outcome.to_dict(), indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capri connector toolkit")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8788)
    parser.add_argument("--demo", action="store_true",
                        help="credential-free demo of the record shape")
    args = parser.parse_args(argv)

    hub = CapriConnectorHub(ConnectorConfig.from_env())

    if args.demo:
        return _demo(hub)

    server = make_server(args.host, args.port, hub)
    print(f"Capri connector service listening on http://{args.host}:{args.port}")
    print(f"  available targets: {hub.available or 'none (credential-free)'}")
    print("  POST /record {\"title\": \"...\"}  |  GET /audit  |  GET /delivery")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        hub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
