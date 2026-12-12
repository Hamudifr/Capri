"""Lumen — the Notion↔Discord bridge.

**Lumen** is the bridge that carries light between Notion and Discord.
It is genuinely *bidirectional*:

* **Discord → Notion**: a recorded work item (or a free-form note) is
  written to Notion as a real page, with the detail and attribution.
* **Notion → Discord**: when a Notion page is created or a block is
  appended, a summary is relayed to Discord (via a webhook), so the
  team sees it in-channel.

The bridge reuses the shared :class:`CapriRecord` /
:class:`ConnectorResult` primitives so every hop is attributable and
reportable. A failure in one direction does not abort the other: Lumen
reports honestly what was written where.

Standard library only; the Notion and Discord halves are injected, so the
bridge is fully testable without a live connection.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..capri_connectors.base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorConfig,
    ConnectorResult,
)
from .notion_connector import NotionConnector


@dataclass
class LumenConfig:
    """Lumen's own configuration: Notion credentials + Discord webhook."""

    notion_token: str = ""
    notion_parent_page_id: str = ""
    discord_webhook: str = ""

    @classmethod
    def from_env(cls) -> "LumenConfig":
        import os
        return cls(
            notion_token=os.environ.get("NOTION_TOKEN", "").strip(),
            notion_parent_page_id=os.environ.get(
                "NOTION_PARENT_PAGE_ID", "").strip(),
            discord_webhook=os.environ.get(
                "DISCORD_WEBHOOK_URL", "").strip(),
        )


@dataclass
class BridgeOutcome:
    """Aggregated result of a bidirectional Lumen operation."""

    record: CapriRecord
    to_notion: ConnectorResult | None = None
    to_discord: ConnectorResult | None = None

    @property
    def ok(self) -> bool:
        hops = [r for r in (self.to_notion, self.to_discord) if r is not None]
        return bool(hops) and all(r.ok for r in hops)

    @property
    def delivered(self) -> list[str]:
        out = []
        if self.to_notion and self.to_notion.ok:
            out.append("notion")
        if self.to_discord and self.to_discord.ok:
            out.append("discord")
        return out

    @property
    def failed(self) -> list[str]:
        out = []
        if self.to_notion and not self.to_notion.ok:
            out.append("notion")
        if self.to_discord and not self.to_discord.ok:
            out.append("discord")
        return out

    def to_dict(self) -> dict:
        return {
            "record": self.record.to_dict(),
            "ok": self.ok,
            "delivered": self.delivered,
            "failed": self.failed,
            "to_notion": self.to_notion.to_dict() if self.to_notion else None,
            "to_discord": self.to_discord.to_dict() if self.to_discord else None,
        }


def _discord_payload(record: CapriRecord, external_url: str = "") -> dict:
    """Shape a record into a Discord webhook payload."""
    text = f"**{record.kind}** — {record.title}"
    if record.detail:
        text += f"\n{record.detail}"
    if external_url:
        text += f"\n<{external_url}>"
    text += f"\n*by {record.actor}*"
    return {"content": text}


def _send_webhook(webhook_url: str, payload: dict) -> ConnectorResult:
    """POST a payload to a Discord webhook via the shared HttpClient."""
    from ..capri_connectors.base import HttpClient
    client = HttpClient(api_base=webhook_url)
    try:
        client.request("POST", "", body=payload)
        return ConnectorResult(ok=True, action="discord.webhook",
                               target=webhook_url.split("//")[-1][:32])
    except CapriConnectorError as exc:
        return ConnectorResult(ok=False, action="discord.webhook",
                               target=webhook_url.split("//")[-1][:32],
                               error=str(exc))
    finally:
        client.close()


class LumenBridge:
    """The Notion↔Discord bridge."""

    def __init__(self, config: LumenConfig | None = None,
                 notion: NotionConnector | None = None,
                 discord_webhook: str = "") -> None:
        self.config = config or LumenConfig()
        self.discord_webhook = discord_webhook or self.config.discord_webhook
        self._notion: NotionConnector | None = None
        if notion is not None:
            self._notion = notion
        elif self.config.notion_token:
            try:
                self._notion = NotionConnector(
                    self.config.notion_token,
                    self.config.notion_parent_page_id)
            except CapriConnectorError:
                self._notion = None

    @property
    def available(self) -> list[str]:
        targets = []
        if self._notion is not None and self._notion.available:
            targets.append("notion")
        if self.discord_webhook:
            targets.append("discord")
        return targets

    # ------------------------------------------------------------------
    # Discord → Notion (write to Notion, relay to Discord)
    # ------------------------------------------------------------------

    def relay(self, title: str, detail: str = "", *,
              kind: str = "work_item", actor: str = "capri") -> BridgeOutcome:
        """Record a work item: write it to Notion, then relay the result
        to Discord. The Notion page URL (if created) is included in the
        Discord post, closing the loop."""
        record = CapriRecord(kind=kind, title=title, detail=detail,
                             actor=actor, source="lumen")

        # 1) Discord → Notion
        notion_res: ConnectorResult | None = None
        notion_url = ""
        if self._notion is not None and self._notion.available:
            notion_res = self._notion.create_page(record)
            notion_url = notion_res.external_url

        # 2) Notion → Discord (relay the outcome)
        discord_res: ConnectorResult | None = None
        if self.discord_webhook:
            payload = _discord_payload(record, notion_url)
            discord_res = _send_webhook(self.discord_webhook, payload)

        return BridgeOutcome(record=record, to_notion=notion_res,
                             to_discord=discord_res)

    # ------------------------------------------------------------------
    # Notion → Discord (read from Notion, post to Discord)
    # ------------------------------------------------------------------

    def sync_notion_page(self, page_id: str) -> BridgeOutcome:
        """Fetch a Notion page and relay its title + block count to
        Discord. This is the Notion→Discord direction: a Notion-side
        update is announced in-channel."""
        notion_res: ConnectorResult | None = None
        title = f"notion:{page_id}"
        if self._notion is not None and self._notion.available:
            notion_res = self._notion.retrieve_page(page_id)
            if notion_res.ok:
                title = notion_res.payload.get("title", title)
        # CapriRecord is frozen: build it after we know the title.
        record = CapriRecord(kind="notion_sync", title=title,
                             detail=f"page_id: {page_id}",
                             actor="lumen", source="notion")

        discord_res: ConnectorResult | None = None
        if self.discord_webhook and notion_res and notion_res.ok:
            payload = _discord_payload(
                record, notion_res.external_url)
            discord_res = _send_webhook(self.discord_webhook, payload)

        return BridgeOutcome(record=record, to_notion=notion_res,
                             to_discord=discord_res)

    def close(self) -> None:
        if self._notion is not None:
            self._notion.close()
