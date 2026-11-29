"""Notion -> Discord bridge: read a Notion page and post it to Discord.

The user wants to use Notion *inside* Discord. There is no Discord connector,
so this module builds the bridge directly: a small, stdlib-only HTTP service
that

1. reads a Notion page through the Notion API (token from ``NOTION_TOKEN``),
2. converts the page's blocks into Discord-friendly text, splitting it into
   Discord-sized messages (Discord caps a message at 2000 characters), and
3. posts the messages to a Discord channel through a webhook
   (``DISCORD_WEBHOOK_URL``).

The conversion is the part that fixes the real issues people hit when moving
Notion into Discord:

- **message length** — a Notion page is far longer than 2000 chars; the
  formatter splits it into numbered, clearly-labelled chunks.
- **block types** — headings, paragraphs, bullets, numbered lists, quotes,
  code and dividers are mapped to Discord markdown; unsupported blocks are
  skipped gracefully instead of crashing.
- **rich text** — bold/italic/code/links in Notion runs are translated to
  Discord markdown (``**``, ``*``, `` ` ``, ``[text](url)``).
- **nested blocks** — Notion allows nested children (lists, toggles); the
  formatter recurses so nested content is not lost.
- **auth** — clear, actionable errors when the Notion token or the webhook
  URL is missing, while still running in a credential-free demo mode so the
  service starts and is testable out of the box.

Run it as a live service, send a page, or preview the formatted text without
posting:

    python -m integrations.notion_discord.bridge --demo        # run service
    python -m integrations.notion_discord.bridge --page <id>  # send once
    python -m integrations.notion_discord.bridge --preview <id>

Only the Python standard library is used.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Discord hard-limits a message to 2000 characters; leave headroom for labels.
DISCORD_MAX = 1900
NOTION_API = "https://api.notion.com/v1"


# ---------------------------------------------------------------------------
# Notion -> text conversion
# ---------------------------------------------------------------------------

def _rich_text_to_markdown(runs: list[dict]) -> str:
    """Convert Notion rich-text runs to Discord markdown."""
    out: list[str] = []
    for run in runs or []:
        text = (run.get("text") or {}).get("content", "")
        if not text:
            continue
        ann = run.get("annotations") or {}
        if ann.get("bold"):
            text = f"**{text}**"
        if ann.get("italic"):
            text = f"*{text}*"
        if ann.get("strikethrough"):
            text = f"~~{text}~~"
        if ann.get("code"):
            text = f"`{text}`"
        link = (run.get("text") or {}).get("link")
        if link and link.get("url"):
            text = f"[{text}]({link['url']})"
        out.append(text)
    return "".join(out)


def _block_text(block: dict) -> str:
    """Return the markdown for one Notion block (without children)."""
    btype = block.get("type", "")
    content = block.get(btype, {}) or {}
    rich = content.get("rich_text", [])
    text = _rich_text_to_markdown(rich).strip()

    if btype == "heading_1":
        return f"**{text}**" if text else ""
    if btype == "heading_2":
        return f"**{text}**" if text else ""
    if btype == "heading_3":
        return f"**{text}**" if text else ""
    if btype in ("paragraph", "bookmark", "callout"):
        return text
    if btype == "bulleted_list_item":
        return f"- {text}" if text else "-"
    if btype == "numbered_list_item":
        return f"1. {text}" if text else "1."
    if btype == "quote":
        return f"> {text}" if text else ""
    if btype == "code":
        lang = content.get("language", "")
        body = text
        return f"```{lang}\n{body}\n```" if body else ""
    if btype == "divider":
        return "---"
    if btype == "toggle":
        return text
    # Unknown types: fall back to their text if any.
    return text


def _render_block(block: dict, depth: int = 0) -> list[str]:
    """Render a block and its nested children as markdown lines."""
    lines: list[str] = []
    own = _block_text(block)
    if own:
        # Nested list items indent under their parent for readability.
        if block.get("type") in ("bulleted_list_item", "numbered_list_item") \
                and depth > 0:
            own = "  " * depth + own
        lines.append(own)
    children = block.get("children", []) or []
    for child in children:
        lines.extend(_render_block(child, depth + 1))
    return lines


def format_notion_page(blocks: list[dict], title: str = "") -> str:
    """Render Notion blocks to a single Discord-markdown string."""
    parts: list[str] = []
    if title:
        parts.append(f"**{title}**")
    for block in blocks:
        for line in _render_block(block):
            if line:
                parts.append(line)
    return "\n".join(parts)


def split_discord_messages(text: str, max_len: int = DISCORD_MAX) -> list[str]:
    """Split text into Discord-sized messages, preserving line boundaries."""
    if not text:
        return []
    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for line in text.splitlines():
        line_len = len(line) + 1  # + newline
        # A single line longer than the limit must be hard-split.
        if line_len > max_len:
            if current:
                chunks.append("\n".join(current))
                current, current_len = [], 0
            for i in range(0, len(line), max_len):
                chunks.append(line[i:i + max_len])
            continue
        if current_len + line_len > max_len and current:
            chunks.append("\n".join(current))
            current, current_len = [], 0
        current.append(line)
        current_len += line_len
    if current:
        chunks.append("\n".join(current))
    return [c for c in chunks if c]


def label_messages(messages: list[str], total: int,
                   max_len: int = DISCORD_MAX) -> list[str]:
    """Prefix each chunk with a part label so multi-posts read in order.

    The label adds length, so the body is re-split to ``max_len`` minus a
    safe label-overhead reserve, guaranteeing every final message stays under
    the limit. The part total reflects the final (post-re-split) count.
    """
    if total <= 1:
        return messages
    # Safe upper bound on any label, independent of the final total, so the
    # re-split body always leaves room for the actual (shorter) label.
    reserve = len("**[Notion · part 99999/99999 cont.]**\n")
    body_limit = max(1, max_len - reserve)

    # Re-split first, tracking which original part each body belongs to, so
    # the label total matches the real number of messages sent.
    parts: list[list[str]] = []
    for msg in messages:
        parts.append(split_discord_messages(msg, max_len=body_limit) or [""])

    final_total = sum(len(p) for p in parts)
    labeled: list[str] = []
    for i, body_chunks in enumerate(parts, start=1):
        for j, body in enumerate(body_chunks):
            if j == 0:
                prefix = f"**[Notion · part {i}/{final_total}]**\n"
            else:
                prefix = f"**[Notion · part {i}/{final_total} cont.]**\n"
            labeled.append(prefix + body)
    return labeled


# ---------------------------------------------------------------------------
# Notion + Discord transport (stdlib urllib)
# ---------------------------------------------------------------------------

@dataclass
class BridgeConfig:
    notion_token: str = ""
    discord_webhook: str = ""
    log_path: str = ""

    @classmethod
    def from_env(cls) -> "BridgeConfig":
        return cls(
            notion_token=os.environ.get("NOTION_TOKEN", "").strip(),
            discord_webhook=os.environ.get("DISCORD_WEBHOOK_URL", "").strip(),
            log_path=os.environ.get(
                "NOTION_DISCORD_LOG", "notion_discord_sends.jsonl"),
        )

    @property
    def ready(self) -> bool:
        return bool(self.notion_token and self.discord_webhook)


class NotionClient:
    """Minimal Notion API client (read page children)."""

    def __init__(self, token: str) -> None:
        self.token = token

    def _get(self, path: str) -> dict:
        req = urllib.request.Request(
            f"{NOTION_API}{path}",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Notion-Version": "2022-06-28",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def page_title(self, page_id: str) -> str:
        data = self._get(f"/pages/{page_id}")
        props = data.get("properties", {})
        title_prop = props.get("title", {})
        rich = title_prop.get("title", [])
        return "".join((r.get("text") or {}).get("content", "")
                       for r in rich).strip()

    def page_blocks(self, page_id: str) -> list[dict]:
        """Fetch all child blocks of a page, following pagination."""
        blocks: list[dict] = []
        cursor = None
        while True:
            path = f"/blocks/{page_id}/children?page_size=100"
            if cursor:
                path += f"&start_cursor={cursor}"
            data = self._get(path)
            results = data.get("results", [])
            blocks.extend(results)
            if not data.get("has_more"):
                break
            cursor = data.get("next_cursor")
            if not cursor:
                break
        return blocks


class DiscordWebhook:
    """Post messages to a Discord channel through a webhook."""

    def __init__(self, webhook_url: str) -> None:
        self.webhook_url = webhook_url

    def send(self, content: str, username: str | None = None) -> dict:
        payload: dict = {"content": content, "allowed_mentions": {"parse": []}}
        if username:
            payload["username"] = username
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.webhook_url, data=data, method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}


# ---------------------------------------------------------------------------
# The bridge
# ---------------------------------------------------------------------------

@dataclass
class SendResult:
    page_id: str
    title: str
    message_count: int
    characters: int
    posted: bool
    error: str = ""
    preview: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "page_id": self.page_id, "title": self.title,
            "message_count": self.message_count, "characters": self.characters,
            "posted": self.posted, "error": self.error,
        }


class NotionDiscordBridge:
    """Read a Notion page and post it to Discord, with an audit log."""

    def __init__(self, config: BridgeConfig) -> None:
        self.config = config
        self._log_lock = __import__("threading").Lock()

    def _log(self, record: dict) -> None:
        if not self.config.log_path:
            return
        path = Path(self.config.log_path)
        with self._log_lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def build_messages(self, blocks: list[dict],
                       title: str = "") -> list[str]:
        text = format_notion_page(blocks, title=title)
        messages = split_discord_messages(text)
        return label_messages(messages, len(messages))

    def send(self, page_id: str, *, username: str | None = None,
             preview_only: bool = False) -> SendResult:
        """Fetch, format and (optionally) post a Notion page to Discord."""
        if not self.config.notion_token:
            return SendResult(page_id, "", 0, 0, False,
                              "NOTION_TOKEN not set")
        notion = NotionClient(self.config.notion_token)
        try:
            title = notion.page_title(page_id)
            blocks = notion.page_blocks(page_id)
        except (urllib.error.URLError, urllib.error.HTTPError,
                OSError, ValueError) as exc:
            return SendResult(page_id, "", 0, 0, False, f"Notion read failed: {exc}")

        messages = self.build_messages(blocks, title=title)
        total_chars = sum(len(m) for m in messages)

        if preview_only:
            return SendResult(page_id, title, len(messages), total_chars,
                              False, "", list(messages))

        if not self.config.discord_webhook:
            return SendResult(page_id, title, len(messages), total_chars,
                              False, "DISCORD_WEBHOOK_URL not set",
                              list(messages))

        webhook = DiscordWebhook(self.config.discord_webhook)
        posted = 0
        last_error = ""
        for msg in messages:
            try:
                webhook.send(msg, username=username)
                posted += 1
            except (urllib.error.URLError, urllib.error.HTTPError,
                    OSError, ValueError) as exc:
                last_error = f"Discord post failed: {exc}"
                break

        record = {"page_id": page_id, "title": title,
                  "messages": len(messages), "posted": posted,
                  "error": last_error}
        self._log(record)
        return SendResult(page_id, title, len(messages), total_chars,
                          posted == len(messages), last_error, list(messages))


# ---------------------------------------------------------------------------
# Demo data (credential-free) so the service runs out of the box
# ---------------------------------------------------------------------------

def _demo_blocks() -> list[dict]:
    def para(text):
        return {"type": "paragraph", "paragraph": {
            "rich_text": [{"type": "text", "text": {"content": text}}]}}

    def bullet(text):
        return {"type": "bulleted_list_item", "bulleted_list_item": {
            "rich_text": [{"type": "text", "text": {"content": text}}]}}

    def heading(text, level):
        return {"type": f"heading_{level}", f"heading_{level}": {
            "rich_text": [{"type": "text", "text": {"content": text}}]}}

    return [
        heading("Capri Intelligence — round summary", 2),
        para("This is a **demo** rendered from sample Notion blocks. "
             "The bridge converts Notion to Discord-friendly markdown and "
             "splits it into Discord-sized messages."),
        bullet("Skills forged from knowledge"),
        bullet("Memory consolidated into lessons"),
        bullet("Every action attributed to a named contributor"),
        para("A `code` span, a [link](https://example.com), and a quote:"),
        {"type": "quote", "quote": {"rich_text": [
            {"type": "text", "text": {"content": "Nobody reliably predicts markets."}}]}},
        {"type": "divider", "divider": {}},
        para("Long content is split into numbered parts so it fits Discord's "
             "2000-character message limit. " + "filler " * 400),
    ]


# ---------------------------------------------------------------------------
# HTTP service
# ---------------------------------------------------------------------------

class _Handler(BaseHTTPRequestHandler):
    bridge: NotionDiscordBridge
    server_version = "NotionDiscordBridge/1.0"

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/" or self.path == "/health":
            self._send_json(200, {
                "service": "notion-discord-bridge",
                "ready": self.bridge.config.ready,
                "has_notion_token": bool(self.bridge.config.notion_token),
                "has_discord_webhook": bool(self.bridge.config.discord_webhook),
            })
            return
        if self.path.startswith("/preview/"):
            page_id = self.path.split("/preview/", 1)[1].split("?")[0]
            result = self.bridge.send(page_id, preview_only=True)
            self._send_json(200 if not result.error else 400,
                            {"ok": not result.error, "result": result.to_dict(),
                             "messages": result.preview})
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/send":
            self._send_json(404, {"error": "not found"})
            return
        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError):
            self._send_json(400, {"error": "invalid JSON body"})
            return
        page_id = (body.get("page_id") or "").strip()
        if not page_id:
            self._send_json(400, {"error": "page_id is required"})
            return
        result = self.bridge.send(
            page_id, username=body.get("username"),
            preview_only=bool(body.get("preview_only")))
        self._send_json(200 if not result.error else 400,
                        {"ok": not result.error, "result": result.to_dict()})

    def log_message(self, fmt, *args):  # keep the preview log clean
        pass


def make_server(host: str, port: int,
                bridge: NotionDiscordBridge) -> ThreadingHTTPServer:
    class _Server(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    handler = type("BoundHandler", (_Handler,), {"bridge": bridge})
    return _Server((host, port), handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Notion -> Discord bridge")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--page", help="send a Notion page id once and exit")
    parser.add_argument("--preview", metavar="PAGE_ID",
                        help="preview formatted messages without posting")
    parser.add_argument("--demo", action="store_true",
                        help="run a credential-free demo of the formatting")
    parser.add_argument("--username", default=None,
                        help="Discord webhook display name")
    args = parser.parse_args(argv)

    config = BridgeConfig.from_env()
    bridge = NotionDiscordBridge(config)

    if args.demo:
        messages = bridge.build_messages(_demo_blocks(),
                                         title="Capri — demo")
        print(f"Demo: {len(messages)} message(s), "
              f"{sum(len(m) for m in messages)} chars total")
        for i, msg in enumerate(messages, 1):
            print(f"\n--- message {i} ({len(msg)} chars) ---")
            print(msg[:400] + (" …" if len(msg) > 400 else ""))
        return 0

    if args.page:
        result = bridge.send(args.page, username=args.username)
        print(json.dumps(result.to_dict(), indent=2))
        return 0 if not result.error else 1

    if args.preview:
        result = bridge.send(args.preview, preview_only=True)
        if result.error:
            print(result.error)
            return 1
        for i, msg in enumerate(result.preview, 1):
            print(f"\n--- message {i} ({len(msg)} chars) ---")
            print(msg)
        return 0

    server = make_server(args.host, args.port, bridge)
    print(f"Notion->Discord bridge listening on http://{args.host}:{args.port}")
    print(f"  ready={config.ready} "
          f"(NOTION_TOKEN={'yes' if config.notion_token else 'no'}, "
          f"DISCORD_WEBHOOK_URL={'yes' if config.discord_webhook else 'no'})")
    print("  POST /send {\"page_id\": \"...\"}  |  GET /preview/<id>  |  GET /")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
