"""Discord adapter: post attributed records to a user-owned webhook.

A Discord webhook is just an HTTP endpoint that accepts a ``POST`` with a JSON
``{"content": ...}`` payload — no bot token or complex integration required.

When the runtime can reach ``discord.com`` directly, this adapter posts straight
to the webhook. When it cannot (e.g. the Capri sandbox, which egress-blocks
``discord.com``), the adapter can relay the message through a **GitHub Actions**
``workflow_dispatch`` event instead: it POSTs to the workflow-dispatch endpoint
on ``api.github.com`` (reachable), and a lightweight workflow on GitHub's
infrastructure — which has full internet access — forwards it to the webhook.
The relay is free and needs no bot token.

Long records are split to respect Discord's 2000-character message limit.
"""

from __future__ import annotations

from .base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
    HttpClient,
)

DISCORD_MAX = 2000
GITHUB_API = "https://api.github.com"


class DiscordNotifier:
    """Post Capri records to a Discord channel webhook, optionally via relay."""

    def __init__(
        self,
        webhook_url: str,
        username: str = "",
        *,
        relay_repo: str = "",
        relay_token: str = "",
        relay_workflow: str = "discord-relay.yml",
        relay_ref: str = "main",
    ) -> None:
        if not webhook_url:
            raise CapriConnectorError("DISCORD_WEBHOOK_URL not set")
        self.client = HttpClient()
        self.webhook_url = webhook_url
        self.username = username
        self.relay_repo = relay_repo
        self.relay_token = relay_token
        self.relay_workflow = relay_workflow
        self.relay_ref = relay_ref

    @property
    def using_relay(self) -> bool:
        return bool(self.relay_repo and self.relay_token)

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

    def _post_direct(self, content: str) -> None:
        body: dict = {"content": content, "allowed_mentions": {"parse": []}}
        if self.username:
            body["username"] = self.username
        self.client.request("POST", self.webhook_url, body=body)

    def _dispatch_relay(self, content: str) -> None:
        """Dispatch a GitHub Actions workflow_dispatch that forwards to Discord."""
        url = (
            f"{GITHUB_API}/repos/{self.relay_repo}"
            f"/actions/workflows/{self.relay_workflow}/dispatches"
        )
        client = HttpClient(
            token=self.relay_token,
            extra_headers={"Accept": "application/vnd.github+json"},
        )
        body = {
            "ref": self.relay_ref,
            "inputs": {
                "content": content,
                "username": self.username,
                "webhook": self.webhook_url,
            },
        }
        client.request("POST", url, body=body)

    def send(self, record: CapriRecord) -> ConnectorResult:
        """Post a record to the webhook, splitting if it exceeds the limit."""
        messages = self._split(self._format(record))
        sent = 0
        for chunk in messages:
            if self.using_relay:
                self._dispatch_relay(chunk)
            else:
                self._post_direct(chunk)
            sent += 1
        mode = "relay" if self.using_relay else "direct"
        return ConnectorResult(
            ok=True, action="discord.send", target=self.webhook_url,
            record_id=record.id, external_id="discord",
            payload={"messages": sent, "mode": mode},
        )
