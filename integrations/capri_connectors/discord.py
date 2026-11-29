"""Discord adapter: post attributed records to a user-owned webhook.

A Discord webhook is just an HTTP endpoint that accepts a ``POST`` with a JSON
``{"content": ...}`` payload — no bot token or complex integration required.
This adapter formats a :class:`CapriRecord` (with its attribution) and posts it
to a webhook URL the user provides, so Capri's records can also surface in the
user's own Discord channel. Long records are split to respect Discord's
2000-character message limit.
"""

from __future__ import annotations

from .base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
    HttpClient,
)

DISCORD_MAX = 2000


class DiscordNotifier:
    """Post Capri records to a Discord channel webhook."""

    def __init__(self, webhook_url: str, username: str = "") -> None:
        if not webhook_url:
            raise CapriConnectorError("DISCORD_WEBHOOK_URL not set")
        self.client = HttpClient()
        self.webhook_url = webhook_url
        self.username = username

    def _format(self, record: CapriRecord) -> str:
        """Render a record as a Discord message with attribution."""
        lines = [
            f"**{record.kind}** — {record.title}",
            f"by `{record.actor}` · `{record.source}` · `{record.id}`",
        ]
        if record.detail:
            lines.append("")
            lines.append(record.detail)
        if record.refs:
            lines.append("")
            for key, value in record.refs.items():
                lines.append(f"🔗 {key}: {value}")
        return "\n".join(lines)

    def _split(self, text: str) -> list[str]:
        """Split text into Discord-sized messages (<= 2000 chars)."""
        if len(text) <= DISCORD_MAX:
            return [text]
        return [text[i:i + DISCORD_MAX] for i in range(0, len(text), DISCORD_MAX)]

    def send(self, record: CapriRecord) -> ConnectorResult:
        """Post a record to the webhook, splitting if it exceeds the limit."""
        messages = self._split(self._format(record))
        sent = 0
        for chunk in messages:
            body: dict = {"content": chunk,
                          "allowed_mentions": {"parse": []}}
            if self.username:
                body["username"] = self.username
            self.client.request("POST", self.webhook_url, body=body)
            sent += 1
        return ConnectorResult(
            ok=True, action="discord.send", target=self.webhook_url,
            record_id=record.id, external_id="discord",
            payload={"messages": sent},
        )
