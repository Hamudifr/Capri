"""Capri connector toolkit — push attributed records into real tools.

A stdlib-only set of adapters that let Capri record its work where the team
already works:

- **Linear** — track work items and decisions as issues (with attribution).
- **Google Sheets** — an auditable tabular ledger of every record.
- **Supabase** — durable, queryable structured records that survive restarts.
- **Vercel** — delivery evidence via deployment status.

The :class:`CapriConnectorHub` fans a single attributed :class:`CapriRecord`
out to every configured destination and reports honestly what was written.

    python -m integrations.capri_connectors.service --demo
    python -m integrations.capri_connectors.service --port 8788
"""

from __future__ import annotations

from .base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorConfig,
    ConnectorResult,
    HttpClient,
)
from .discord import DiscordNotifier
from .hub import CapriConnectorHub, RecordOutcome
from .linear import LinearTracker
from .sheets import SheetsLedger
from .supabase import SupabaseStore
from .vercel import VercelReporter

__all__ = [
    "CapriConnectorError",
    "CapriRecord",
    "ConnectorConfig",
    "ConnectorResult",
    "HttpClient",
    "DiscordNotifier",
    "CapriConnectorHub",
    "RecordOutcome",
    "LinearTracker",
    "SheetsLedger",
    "SupabaseStore",
    "VercelReporter",
]
