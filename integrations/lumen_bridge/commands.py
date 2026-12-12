"""Lumen — Discord command logic for the bridge.

Pure, dependency-free, testable in isolation: :func:`handle` takes a
:class:`LumenBridge` and the raw text after the ``!lumen`` prefix and
returns the reply string. The Discord gateway wiring is a thin wrapper
around this, so Lumen's behavior is verifiable without a live connection.

Commands
--------
    !lumen relay <title>            Record to Notion, relay to Discord.
    !lumen relay <title> | <detail> Same, with detail.
    !lumen sync <page_id>           Fetch a Notion page, announce in Discord.
    !lumen targets                  List configured bridge targets.
    !lumen help                     Show usage.
"""

from __future__ import annotations

from .bridge import LumenBridge

PREFIX = "!lumen"

HELP = (
    "**Lumen — Notion↔Discord bridge**\n"
    f"Prefix: `{PREFIX}`\n"
    f"`{PREFIX} relay <title> | <detail>` — write to Notion, relay to Discord\n"
    f"`{PREFIX} sync <page_id>` — fetch a Notion page, announce it\n"
    f"`{PREFIX} targets` — list configured targets\n"
    f"`{PREFIX} help` — this message"
).format()


def _fmt_outcome(outcome) -> str:
    """Format a BridgeOutcome as a compact Discord reply."""
    rec = outcome.record
    lines = [f"**{rec.kind}** — {rec.title}"]
    if rec.detail:
        lines.append(rec.detail)
    if outcome.delivered:
        lines.append("✅ delivered: " + ", ".join(outcome.delivered))
    if outcome.failed:
        lines.append("⚠️ failed: " + ", ".join(outcome.failed))
    return "\n".join(lines)


def handle(bridge: LumenBridge, text: str) -> str:
    """Process a Lumen command (text after the ``!lumen`` prefix)."""
    text = (text or "").strip()
    if not text:
        return HELP

    parts = text.split(None, 1)
    cmd = parts[0].lower()
    rest = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("help", "?"):
        return HELP

    if cmd == "targets":
        avail = bridge.available or ["none (credential-free)"]
        return "**Lumen targets:** " + ", ".join(f"`{t}`" for t in avail)

    if cmd == "sync":
        if not rest:
            return "**Usage:** `!lumen sync <page_id>`"
        outcome = bridge.sync_notion_page(rest.strip())
        return _fmt_outcome(outcome)

    if cmd == "relay":
        if not rest:
            return "**Usage:** `!lumen relay <title> | <detail>`"
        if "|" in rest:
            title, detail = rest.split("|", 1)
            title, detail = title.strip(), detail.strip()
        else:
            title, detail = rest.strip(), ""
        if not title:
            return "**Usage:** `!lumen relay <title> | <detail>`"
        outcome = bridge.relay(title, detail=detail)
        return _fmt_outcome(outcome)

    return f"Unknown command `{cmd}`. {HELP.splitlines()[0]} — try `{PREFIX} help`."
