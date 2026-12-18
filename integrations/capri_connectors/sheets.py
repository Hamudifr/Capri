"""Google Sheets adapter: an auditable tabular ledger of Capri records.

Each record becomes one row with stable columns (timestamp, kind, title,
actor, source, detail, refs) so the ledger is readable, filterable and
re-verifiable — a tabular counterpart to the in-process attribution log.
"""

from __future__ import annotations

from .base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
    HttpClient,
)

SHEETS_API = "https://sheets.googleapis.com/v4"
SHEETS_TOKEN = "https://www.googleapis.com/oauth2/v2/auth/token"
DRIVE_API = "https://www.googleapis.com/drive/v3"

LEDGER_HEADER = ["record_id", "timestamp", "kind", "title", "actor",
                 "source", "detail", "refs"]


class SheetsLedger:
    """Append Capri records to a spreadsheet ledger, creating it if needed."""

    def __init__(self, token: str, spreadsheet_id: str = "") -> None:
        if not token:
            raise CapriConnectorError("GOOGLE_SHEETS_TOKEN not set")
        self.client = HttpClient(token=token, api_base=SHEETS_API)
        self.spreadsheet_id = spreadsheet_id
        # The header-row check (a GET) only needs to run once per ledger; cache
        # it so repeated appends skip the redundant round-trip.
        self._header_ready = False

    def create_spreadsheet(self, title: str) -> str:
        data = self.client.request("POST", "/spreadsheets", body={
            "properties": {"title": title},
        })
        sid = data.get("spreadsheetId", "")
        if not sid:
            raise CapriConnectorError("Sheets create returned no spreadsheetId")
        return sid

    def ensure_ledger(self, title: str = "Capri Records Ledger") -> str:
        """Return a spreadsheet id, creating the ledger (and header) if absent."""
        if not self.spreadsheet_id:
            self.spreadsheet_id = self.create_spreadsheet(title)
            self._header_ready = False
        if not self._header_ready:
            # Make sure the header row exists; create it if the sheet is empty.
            try:
                self._read("Sheet1!A1:H1")
            except CapriConnectorError:
                self._write("Sheet1!A1:H1", [LEDGER_HEADER])
            self._header_ready = True
        return self.spreadsheet_id

    def _row(self, record: CapriRecord) -> list[str]:
        return [
            record.id, record.timestamp, record.kind, record.title,
            record.actor, record.source, record.detail,
            "; ".join(f"{k}={v}" for k, v in record.refs.items()),
        ]

    def append(self, record: CapriRecord, *, sheet: str = "Sheet1") -> ConnectorResult:
        self.ensure_ledger()
        rows = [self._row(record)]
        data = self.client.request("POST",
                                   f"/spreadsheets/{self.spreadsheet_id}"
                                   f"/values/{sheet}!A:H:append",
                                   body={
                                       "valueInputOption": "RAW",
                                       "insertDataOption": "INSERT_ROWS",
                                       "values": rows,
                                   })
        return ConnectorResult(
            ok=True, action="sheets.append", target=self.spreadsheet_id,
            record_id=record.id,
            payload={"updates": data.get("updates", {})},
        )

    def read_rows(self, *, sheet: str = "Sheet1",
                  max_rows: int = 100) -> list[list[str]]:
        if not self.spreadsheet_id:
            raise CapriConnectorError("No spreadsheet id configured")
        return self._read(f"{sheet}!A1:H{max_rows}")

    def _read(self, a1: str) -> list[list[str]]:
        data = self.client.request(
            "GET", f"/spreadsheets/{self.spreadsheet_id}/values/{a1}",
            body=None)
        return data.get("values", []) or []

    def _write(self, a1: str, values: list[list[str]]) -> dict:
        return self.client.request(
            "PUT", f"/spreadsheets/{self.spreadsheet_id}/values/{a1}",
            body={"valueInputOption": "RAW", "values": values})
