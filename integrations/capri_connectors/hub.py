"""Capri Connector Hub: one attributed record, pushed to every real tool.

The hub is the single entry point. A :class:`CapriRecord` (with attribution
from Capri's identity system) is fanned out to the configured destinations —
Linear for tracking, Google Sheets for the audit ledger, Supabase for durable
structured storage — and delivery is reported from Vercel. A failure in one
destination does not abort the others: the hub records per-target outcomes so
Capri can report honestly what was written where.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorConfig,
    ConnectorResult,
)
from .discord import DiscordNotifier
from .linear import LinearTracker
from .sheets import SheetsLedger
from .supabase import SupabaseStore
from .vercel import VercelReporter


@dataclass
class RecordOutcome:
    """The aggregated result of fanning one record out to all targets."""

    record: CapriRecord
    results: list[ConnectorResult] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return bool(self.results) and all(r.ok for r in self.results)

    @property
    def delivered(self) -> list[str]:
        return [r.action for r in self.results if r.ok]

    @property
    def failed(self) -> list[str]:
        return [r.action for r in self.results if not r.ok]

    def to_dict(self) -> dict:
        return {
            "record": self.record.to_dict(),
            "ok": self.ok,
            "delivered": self.delivered,
            "failed": self.failed,
            "results": [r.to_dict() for r in self.results],
        }


class CapriConnectorHub:
    """Fan attributed Capri records out to Linear, Sheets, and Supabase."""

    def __init__(self, config: ConnectorConfig) -> None:
        self.config = config
        self._linear: LinearTracker | None = None
        self._sheets: SheetsLedger | None = None
        self._supabase: SupabaseStore | None = None
        self._vercel: VercelReporter | None = None
        self._discord: DiscordNotifier | None = None
        self._wire()

    def _wire(self) -> None:
        cfg = self.config
        if cfg.linear_token:
            try:
                self._linear = LinearTracker(cfg.linear_token, cfg.linear_team_id)
            except CapriConnectorError:
                self._linear = None
        if cfg.sheets_token:
            try:
                self._sheets = SheetsLedger(cfg.sheets_token,
                                            cfg.sheets_spreadsheet_id)
            except CapriConnectorError:
                self._sheets = None
        if cfg.supabase_url and cfg.supabase_key and cfg.supabase_ref:
            try:
                self._supabase = SupabaseStore(
                    cfg.supabase_url, cfg.supabase_key, cfg.supabase_ref,
                    cfg.supabase_table)
            except CapriConnectorError:
                self._supabase = None
        if cfg.vercel_token:
            try:
                self._vercel = VercelReporter(cfg.vercel_token)
            except CapriConnectorError:
                self._vercel = None
        if cfg.discord_webhook:
            try:
                self._discord = DiscordNotifier(
                    cfg.discord_webhook,
                    relay_repo=cfg.discord_relay_repo,
                    relay_token=cfg.discord_relay_token,
                    relay_workflow=cfg.discord_relay_workflow,
                    relay_ref=cfg.discord_relay_ref,
                )
            except CapriConnectorError:
                self._discord = None

    @property
    def available(self) -> list[str]:
        return [
            name for name, present in (
                ("linear", self._linear is not None),
                ("sheets", self._sheets is not None),
                ("supabase", self._supabase is not None),
                ("vercel", self._vercel is not None),
                ("discord", self._discord is not None),
            ) if present
        ]

    def record(self, record: CapriRecord, *, to_linear: bool = True,
               to_sheets: bool = True, to_supabase: bool = True,
               to_discord: bool = True) -> RecordOutcome:
        """Fan one record out to every configured destination."""
        results: list[ConnectorResult] = []

        if to_linear and self._linear is not None:
            try:
                res = self._linear.create_issue(record)
                # Carry the Linear identifier back into the record's refs.
                if res.external_id:
                    object.__setattr__(
                        record, "refs",
                        {**record.refs, "linear": res.external_id})
                results.append(res)
            except CapriConnectorError as exc:
                results.append(ConnectorResult(
                    ok=False, action="linear.create_issue",
                    target=record.title, record_id=record.id,
                    error=str(exc)))

        if to_sheets and self._sheets is not None:
            try:
                results.append(self._sheets.append(record))
            except CapriConnectorError as exc:
                results.append(ConnectorResult(
                    ok=False, action="sheets.append", target=record.title,
                    record_id=record.id, error=str(exc)))

        if to_supabase and self._supabase is not None:
            try:
                results.append(self._supabase.insert(record))
            except CapriConnectorError as exc:
                results.append(ConnectorResult(
                    ok=False, action="supabase.insert", target=record.title,
                    record_id=record.id, error=str(exc)))

        if to_discord and self._discord is not None:
            try:
                results.append(self._discord.send(record))
            except CapriConnectorError as exc:
                results.append(ConnectorResult(
                    ok=False, action="discord.send", target=record.title,
                    record_id=record.id, error=str(exc)))

        return RecordOutcome(record=record, results=results)

    def record_work_item(self, title: str, *, detail: str = "",
                         actor: str = "capri", kind: str = "work_item",
                         source: str = "capri", **kwargs) -> RecordOutcome:
        """Convenience: build an attributed record and fan it out."""
        record = CapriRecord(kind=kind, title=title, detail=detail,
                             actor=actor, source=source)
        return self.record(record, **kwargs)

    def delivery_report(self) -> ConnectorResult:
        """Vercel delivery status; reports unconfigured honestly."""
        if self._vercel is None:
            return ConnectorResult(
                ok=False, action="vercel.status_summary", target="vercel",
                error="VERCEL_TOKEN not set")
        return self._vercel.status_summary()

    def audit(self) -> dict:
        """Read back the ledger and stored records for verification."""
        out: dict = {"sheets": [], "supabase": []}
        if self._sheets is not None:
            try:
                out["sheets"] = self._sheets.read_rows()
            except CapriConnectorError as exc:
                out["sheets_error"] = str(exc)
        if self._supabase is not None:
            try:
                out["supabase"] = self._supabase.query()
            except CapriConnectorError as exc:
                out["supabase_error"] = str(exc)
        return out

    def close(self) -> None:
        """Release all pooled keep-alive connections held by the adapters."""
        for adapter in (self._linear, self._sheets, self._supabase,
                        self._vercel, self._discord):
            client = getattr(adapter, "client", None)
            if client is not None and hasattr(client, "close"):
                client.close()
