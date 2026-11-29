"""Shared primitives for the Capri connector toolkit.

Capri's work should be provable, not just plausible. These adapters let Capri
push its attributed records into the team's real tools (Linear, Google Sheets,
Supabase, Vercel) so work is tracked, audited, persisted and delivered with
attribution — not just held in-process.

The canonical unit is the :class:`CapriRecord`: a single attributed event that
every adapter understands. Adapters translate a record into their own shape and
return a :class:`ConnectorResult` so the hub can report what happened without
leaking provider-specific error text.

Standard library only.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _timestamp() -> str:
    """Return a stable ISO-8601 UTC timestamp with a trailing Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stable_id(*parts: str) -> str:
    """Deterministic, collision-resistant id from the given parts (no hash())."""
    payload = "|".join(parts)
    return f"rec-{zlib.crc32(payload.encode('utf-8')) & 0xFFFFFFFF:08x}"


class CapriConnectorError(Exception):
    """Raised when a connector call fails for a recoverable, reportable reason."""


@dataclass(frozen=True, slots=True)
class CapriRecord:
    """One attributed event Capri records into an external tool."""

    kind: str
    title: str
    detail: str = ""
    actor: str = "capri"
    source: str = "capri"
    refs: dict[str, str] = field(default_factory=dict)
    timestamp: str = field(default_factory=_timestamp)
    id: str = field(init=False)

    def __post_init__(self) -> None:
        # frozen + slots: build id via object.__setattr__.
        object.__setattr__(self, "id", _stable_id(self.kind, self.title, self.timestamp))

    def to_dict(self) -> dict:
        return {
            "id": self.id, "kind": self.kind, "title": self.title,
            "detail": self.detail, "actor": self.actor, "source": self.source,
            "refs": dict(self.refs), "timestamp": self.timestamp,
        }


@dataclass(frozen=True, slots=True)
class ConnectorResult:
    """Outcome of a single adapter operation."""

    ok: bool
    action: str
    target: str
    record_id: str = ""
    external_id: str = ""
    external_url: str = ""
    error: str = ""
    payload: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok, "action": self.action, "target": self.target,
            "record_id": self.record_id, "external_id": self.external_id,
            "external_url": self.external_url, "error": self.error,
        }


class HttpClient:
    """Minimal stdlib HTTP client with JSON in/out and credential headers."""

    def __init__(self, *, token: str = "", extra_headers: dict[str, str] | None = None,
                 api_base: str = "") -> None:
        self.token = token
        self.extra_headers = extra_headers or {}
        self.api_base = api_base

    def _headers(self, content_type: bool) -> dict[str, str]:
        headers = dict(self.extra_headers)
        if self.token:
            headers.setdefault("Authorization", f"Bearer {self.token}")
        if content_type:
            headers["Content-Type"] = "application/json"
        return headers

    def request(self, method: str, path: str, *, body: dict | None = None,
                timeout: int = 30) -> dict:
        url = path if path.startswith("http") else f"{self.api_base}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            url, data=data, method=method,
            headers=self._headers(content_type=body is not None),
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8")[:200]
            except Exception:  # pragma: no cover - best-effort body read
                pass
            raise CapriConnectorError(
                f"{method} {path} -> HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise CapriConnectorError(f"{method} {path} -> network error: {exc}") from exc
        except (OSError, ValueError) as exc:
            raise CapriConnectorError(f"{method} {path} -> {exc}") from exc


class ConnectorConfig:
    """Credential + target configuration for the toolkit, from env."""

    def __init__(
        self,
        *,
        linear_token: str = "",
        sheets_token: str = "",
        supabase_url: str = "",
        supabase_key: str = "",
        vercel_token: str = "",
        discord_webhook: str = "",
        discord_relay_repo: str = "",
        discord_relay_token: str = "",
        discord_relay_workflow: str = "discord-relay.yml",
        discord_relay_ref: str = "main",
        linear_team_id: str = "",
        sheets_spreadsheet_id: str = "",
        supabase_ref: str = "",
        supabase_table: str = "capri_records",
    ) -> None:
        self.linear_token = linear_token
        self.sheets_token = sheets_token
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        self.vercel_token = vercel_token
        self.discord_webhook = discord_webhook
        self.discord_relay_repo = discord_relay_repo
        self.discord_relay_token = discord_relay_token
        self.discord_relay_workflow = discord_relay_workflow
        self.discord_relay_ref = discord_relay_ref
        self.linear_team_id = linear_team_id
        self.sheets_spreadsheet_id = sheets_spreadsheet_id
        self.supabase_ref = supabase_ref
        self.supabase_table = supabase_table

    @classmethod
    def from_env(cls) -> "ConnectorConfig":
        return cls(
            linear_token=os.environ.get("LINEAR_API_KEY", "").strip(),
            sheets_token=os.environ.get("GOOGLE_SHEETS_TOKEN", "").strip(),
            supabase_url=os.environ.get(
                "SUPABASE_URL", "").strip().rstrip("/"),
            supabase_key=os.environ.get("SUPABASE_KEY", "").strip(),
            vercel_token=os.environ.get("VERCEL_TOKEN", "").strip(),
            discord_webhook=os.environ.get(
                "DISCORD_WEBHOOK_URL", "").strip(),
            discord_relay_repo=os.environ.get(
                "DISCORD_RELAY_REPO", "").strip(),
            discord_relay_token=os.environ.get(
                "DISCORD_RELAY_TOKEN", "").strip(),
            discord_relay_workflow=os.environ.get(
                "DISCORD_RELAY_WORKFLOW", "discord-relay.yml").strip()
            or "discord-relay.yml",
            discord_relay_ref=os.environ.get(
                "DISCORD_RELAY_REF", "main").strip() or "main",
            linear_team_id=os.environ.get("LINEAR_TEAM_ID", "").strip(),
            sheets_spreadsheet_id=os.environ.get(
                "CAPRI_LEDGER_SHEET_ID", "").strip(),
            supabase_ref=os.environ.get("SUPABASE_REF", "").strip(),
            supabase_table=os.environ.get(
                "CAPRI_RECORDS_TABLE", "capri_records").strip() or "capri_records",
        )

    @property
    def supabase_base(self) -> str:
        if self.supabase_url and self.supabase_ref:
            return f"{self.supabase_url}/rest/v1/"
        return self.supabase_url
