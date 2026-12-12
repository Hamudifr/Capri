"""Lumen — the Notion↔Discord bridge.

Lumen carries light between Notion and Discord: it writes recorded work
items to Notion as real pages and relays the outcome to Discord, and it
can fetch a Notion page and announce it in-channel. Bidirectional,
attributable, and verifiable without a live connection.

See :mod:`.bridge` (the bridge), :mod:`.notion_connector` (the Notion
half), and :mod:`.commands` (the Discord command logic).
"""

from __future__ import annotations

from .bridge import BridgeOutcome, LumenBridge, LumenConfig
from .commands import HELP, PREFIX, handle
from .notion_connector import NotionConnector

__all__ = [
    "LumenBridge",
    "LumenConfig",
    "BridgeOutcome",
    "NotionConnector",
    "handle",
    "HELP",
    "PREFIX",
]
