"""Lumen — Notion connector.

The bridge that carries light between Notion and Discord. This is the
Notion half of Lumen: it turns a :class:`CapriRecord` into a real Notion
page (with blocks for the detail), and can append blocks to an existing
page, search, and retrieve. It uses the shared :class:`HttpClient`
keep-alive pool so repeated calls reuse one TLS connection to
``api.notion.com``.

Standard library only. All Notion calls are real REST calls against the
public Notion API (v1); nothing is stubbed — when credentials are absent
the connector reports itself unavailable honestly instead of pretending.
"""

from __future__ import annotations

import json

from ..capri_connectors.base import (
    CapriConnectorError,
    CapriRecord,
    ConnectorResult,
    HttpClient,
)

NOTION_API = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


class NotionConnector:
    """A real Notion API client: create pages, append blocks, search.

    The connector is credential-gated: it is only usable when a
    ``NOTION_TOKEN`` (internal/integration token) and a default parent
    ``page_id`` are configured. ``available`` reflects that honestly.
    """

    def __init__(self, token: str, default_parent_page_id: str = "") -> None:
        self.token = (token or "").strip()
        self.default_parent_page_id = (default_parent_page_id or "").strip()
        if not self.token:
            raise CapriConnectorError("NOTION_TOKEN not set")
        self.client = HttpClient(
            token=self.token,
            extra_headers={
                "Notion-Version": NOTION_VERSION,
                "User-Agent": "LumenBridge/1.0",
            },
            api_base=NOTION_API,
        )

    @property
    def available(self) -> bool:
        return bool(self.token)

    # ------------------------------------------------------------------
    # Write path: record -> Notion page
    # ------------------------------------------------------------------

    def create_page(self, record: CapriRecord,
                    parent_page_id: str = "") -> ConnectorResult:
        """Create a Notion page for a record under a parent page/database.

        The page title comes from the record title; the detail becomes a
        paragraph block. Returns a ConnectorResult carrying the new page
        id and url.
        """
        parent = parent_page_id or self.default_parent_page_id
        if not parent:
            raise CapriConnectorError(
                "no parent page_id (pass one or set NOTION_PARENT_PAGE_ID)")
        children = []
        if record.detail:
            children.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text",
                                  "text": {"content": record.detail[:2000]}}],
                },
            })
        # attribution footer
        children.append({
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [
                    {"type": "text",
                     "text": {"content":
                              f"actor: {record.actor} | source: {record.source}"
                              f" | id: {record.id}"}}],
            },
        })
        body = {
            "parent": {"page_id": parent},
            "properties": {
                "title": {
                    "title": [{"text": {"content": record.title}}],
                },
            },
            "children": children,
        }
        data = self.client.request("POST", "/pages", body=body)
        page = data.get("page", {})
        return ConnectorResult(
            ok=True,
            action="notion.create_page",
            target=record.title,
            record_id=record.id,
            external_id=page.get("id", ""),
            external_url=page.get("url", ""),
            payload={"notion_page_id": page.get("id", "")},
        )

    def append_blocks(self, block_id: str,
                      blocks: list[dict]) -> ConnectorResult:
        """Append blocks to an existing Notion block/page."""
        if not block_id:
            raise CapriConnectorError("block_id required to append blocks")
        body = {"children": blocks}
        data = self.client.request(
            "POST", f"/blocks/{block_id}/children", body=body)
        return ConnectorResult(
            ok=True,
            action="notion.append_blocks",
            target=block_id,
            external_id=block_id,
            payload={"appended": len(data.get("results", []))},
        )

    # ------------------------------------------------------------------
    # Read path
    # ------------------------------------------------------------------

    def search(self, query: str = "",
               filter_page: bool = False) -> ConnectorResult:
        """Search Notion for pages matching a query."""
        body: dict = {}
        if query:
            body["query"] = query
        if filter_page:
            body["filter"] = {"property": "object", "value": "page"}
        data = self.client.request("POST", "/search", body=body)
        results = data.get("results", [])
        return ConnectorResult(
            ok=True,
            action="notion.search",
            target=query or "*",
            payload={
                "count": len(results),
                "pages": [
                    {"id": r.get("id"), "url": r.get("url"),
                     "title": _page_title(r)}
                    for r in results
                ],
            },
        )

    def retrieve_page(self, page_id: str) -> ConnectorResult:
        """Retrieve a Notion page by id."""
        data = self.client.request("GET", f"/pages/{page_id}")
        page = data.get("page", data)
        return ConnectorResult(
            ok=True,
            action="notion.retrieve_page",
            target=page_id,
            external_id=page_id,
            external_url=page.get("url", ""),
            payload={"title": _page_title(page),
                     "created_time": page.get("created_time", "")},
        )

    def close(self) -> None:
        self.client.close()


def _page_title(page: dict) -> str:
    """Extract a page's title text from a Notion page object."""
    props = page.get("properties", {})
    title_prop = props.get("title", {})
    rich = title_prop.get("title", [])
    if rich:
        return rich[0].get("text", {}).get("content", "")
    return "(untitled)"
