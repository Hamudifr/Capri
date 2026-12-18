"""Capri Discord bot: use Capri's connector toolkit from Discord, anywhere.

A thin Discord gateway client that listens for ``!capri`` commands and drives
the :class:`~integrations.capri_connectors.hub.CapriConnectorHub`, so a message
from Discord fans out to Linear, Google Sheets, Supabase and Discord with the
same attribution and failure isolation as the HTTP service.

The command logic (``commands.handle``) is pure and testable; the gateway wiring
(``bot.py``) is a thin wrapper around it.
"""

from .commands import HELP, PREFIX, build_hub, handle

__all__ = ["HELP", "PREFIX", "build_hub", "handle"]
