"""Command logic for the Capri Discord bot.

Pure, dependency-free, and testable in isolation: ``handle()`` takes a
``CapriConnectorHub`` and the raw text after ``!capri`` and returns the reply
string. The Discord gateway wiring (in ``bot.py``) is a thin wrapper around this,
so the actual Capri behavior is verifiable without a live Discord connection.

Commands
--------
    !capri record <title>            Record a work item, fan out to all targets.
    !capri record <title> | <detail> Same, with detail.
    !capri audit                     Read back the Sheets ledger + Supabase.
    !capri delivery                  Vercel delivery status.
    !capri targets                   List configured connector targets.
    !capri help                      Show usage.
"""

from __future__ import annotations

from ..capri_connectors.base import CapriConnectorError, ConnectorConfig
from ..capri_connectors.hub import CapriConnectorHub

PREFIX = "!capri"

HELP = (
    "**Capri Discord bot**\n"
    f"Prefix: `{PREFIX}`\n"
    "`{p} record <title> | <detail>` — record a work item to all targets\n"
    "`{p} audit` — read back the Sheets ledger + Supabase records\n"
    "`{p} delivery` — Vercel delivery status\n"
    "`{p} targets` — list configured connectors\n"
    "`{p} help` — this message".format(p=PREFIX)
)


def _fmt_outcome(outcome) -> str:
    """Format a RecordOutcome as a compact Discord reply."""
    rec = outcome.record
    lines = [f"**{rec.kind}** — {rec.title}"]
    if rec.detail:
        lines.append(rec.detail)
    if outcome.delivered:
        lines.append("✅ delivered: " + ", ".join(outcome.delivered))
    if outcome.failed:
        lines.append("⚠️ failed: " + ", ".join(outcome.failed))
    return "\n".join(lines)


def handle(hub: CapriConnectorHub, text: str) -> str:
    """Process a command (text after the ``!capri`` prefix) and return a reply."""
    text = (text or "").strip()
    if not text:
        return HELP

    parts = text.split(None, 1)
    cmd = parts[0].lower()
    rest = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("help", "?"):
        return HELP

    if cmd == "targets":
        avail = hub.available or ["none (credential-free)"]
        return "**Connector targets:** " + ", ".join(f"`{t}`" for t in avail)

    if cmd == "audit":
        audit = hub.audit()
        sheets = audit.get("sheets", [])
        supabase = audit.get("supabase", [])
        lines = ["**Audit**"]
        lines.append(f"- Sheets rows: `{len(sheets)}`")
        lines.append(f"- Supabase records: `{len(supabase)}`")
        if "sheets_error" in audit:
            lines.append(f"- Sheets error: `{audit['sheets_error']}`")
        if "supabase_error" in audit:
            lines.append(f"- Supabase error: `{audit['supabase_error']}`")
        return "\n".join(lines)

    if cmd == "delivery":
        res = hub.delivery_report()
        if not res.ok:
            return f"**Delivery** — `{res.error or 'not available'}`"
        payload = res.payload
        projs = payload.get("projects", [])
        lines = [f"**Delivery** — {payload.get('count', len(projs))} project(s)"]
        for p in projs:
            lines.append(
                f"- `{p.get('project', '?')}`: {p.get('latest_state', 'none')}"
                + (f" ({p['url']})" if p.get("url") else ""))
        return "\n".join(lines)

    if cmd == "record":
        if not rest:
            return "**Usage:** `!capri record <title> | <detail>`"
        if "|" in rest:
            title, detail = rest.split("|", 1)
            title, detail = title.strip(), detail.strip()
        else:
            title, detail = rest.strip(), ""
        if not title:
            return "**Usage:** `!capri record <title> | <detail>`"
        try:
            outcome = hub.record_work_item(title, detail=detail)
        except CapriConnectorError as exc:
            return f"**Record failed:** `{exc}`"
        return _fmt_outcome(outcome)

    return f"Unknown command `{cmd}`. {HELP.splitlines()[0]} — try `{PREFIX} help`."


def build_hub() -> CapriConnectorHub:
    """Build a hub from the environment (reused by the bot runner)."""
    return CapriConnectorHub(ConnectorConfig.from_env())
