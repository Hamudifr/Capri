"""Supabase adapter: durable, queryable structured records.

Stores Capri records in a Postgres table via Supabase's PostgREST REST API, so
records survive restarts and can be queried with SQL semantics. The data path
(insert/query) uses PostgREST; table creation is attempted through a SQL
endpoint when one is configured, otherwise the caller must create the table
(e.g. via the Supabase SQL editor or a migration).
"""

from __future__ import annotations

import urllib.parse

from .base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
    HttpClient,
)

TABLE_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS {table} ("
    " id TEXT PRIMARY KEY, "
    " kind TEXT NOT NULL, "
    " title TEXT NOT NULL, "
    " detail TEXT, "
    " actor TEXT, "
    " source TEXT, "
    " refs TEXT, "
    " timestamp TEXT NOT NULL);"
)


class SupabaseStore:
    """Insert and query Capri records through Supabase PostgREST."""

    def __init__(self, url: str, key: str, ref: str,
                 table: str = "capri_records",
                 sql_endpoint: str = "") -> None:
        if not url or not key or not ref:
            raise CapriConnectorError(
                "SUPABASE_URL / SUPABASE_KEY / SUPABASE_REF not set")
        self.base = HttpClient(
            token=key,
            extra_headers={"apikey": key, "Prefer": "return=representation"},
            api_base=f"{url.rstrip('/')}/rest/v1/",
        )
        self.ref = ref
        self.table = table
        self.sql_endpoint = sql_endpoint or f"{url.rstrip('/')}/rest/v1/"
        # CREATE TABLE IF NOT EXISTS only needs to run once per store instance;
        # cache it so repeated inserts skip the redundant SQL round-trip + DB
        # operation (a major per-record resource saving).
        self._table_ensured = False

    def ensure_table(self) -> ConnectorResult:
        """Create the records table if it does not yet exist (once per store)."""
        if self._table_ensured:
            return ConnectorResult(ok=True, action="supabase.ensure_table",
                                   target=self.table)
        sql = TABLE_SCHEMA.format(table=self.table)
        try:
            self.base.request("POST", self.sql_endpoint, body={"query": sql})
        except CapriConnectorError:
            # Already exists, or the SQL endpoint rejected the call; the
            # table is created elsewhere. Either way the data path can proceed.
            pass
        self._table_ensured = True
        return ConnectorResult(ok=True, action="supabase.ensure_table",
                               target=self.table)

    def insert(self, record: CapriRecord) -> ConnectorResult:
        self.ensure_table()
        payload = {
            "id": record.id, "kind": record.kind, "title": record.title,
            "detail": record.detail, "actor": record.actor,
            "source": record.source,
            "refs": "; ".join(f"{k}={v}" for k, v in record.refs.items()),
            "timestamp": record.timestamp,
        }
        data = self.base.request("POST", self.table, body=payload)
        return ConnectorResult(
            ok=True, action="supabase.insert", target=self.table,
            record_id=record.id, external_id=record.id,
            payload={"inserted": 1 if data else 0},
        )

    def query(self, *, select: str = "*", limit: int = 100) -> list[dict]:
        sel = urllib.parse.quote(select)
        path = f"{self.table}?select={sel}&limit={limit}"
        data = self.base.request("GET", path, body=None)
        return data if isinstance(data, list) else []

    def count(self) -> int:
        try:
            return len(self.query(select="id", limit=1))
        except CapriConnectorError:
            return 0
