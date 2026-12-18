"""Discord gateway runner for the Capri bot.

A thin wrapper: it connects to Discord's gateway via ``discord.py`` and routes
every message to the right handler:

* Messages starting with ``!capri`` run the pure, testable
  :func:`commands.handle` (record / audit / delivery / targets / help).
* Any other message is treated as conversation and answered by the **Capri AI**
  (Gemini, free tier) via :mod:`.ai`, with per-channel memory so she remembers
  context across turns.

This file is the only part that imports ``discord.py`` (the community-standard,
well-tested gateway client), so the Capri behavior stays verifiable without a
live Discord connection.

Run on a host that can reach ``discord.com`` and
``generativelanguage.googleapis.com`` (not the Capri sandbox, which is
egress-blocked):

    pip install discord.py
    export DISCORD_BOT_TOKEN=...        # from the Discord Developer Portal
    export GEMINI_API_KEY=...           # free, from https://aistudio.google.com
    python -m integrations.capri_discord_bot.bot

Requires the **Message Content Intent** enabled on the bot.
"""

from __future__ import annotations

import asyncio
import os
import sys

from .ai import GeminiError, build_ai
from .commands import PREFIX, build_hub, handle

# Capri's personality + context. Kept as one block so it's easy to tune.
SYSTEM_PROMPT = (
    "You are Capri, a warm, sharp, genuinely helpful AI assistant living in "
    "the user's Discord. You are tied to their \"Capri\" work-tracking project. "
    "Reply conversationally and naturally, like a smart friend who also keeps "
    "them organized. Be concise but substantive — never pad replies.\n\n"
    "If the user wants to act on their tools (record a task, check their "
    "ledger, see delivery status), explain they can use Capri commands with "
    "the prefix !capri — for example !capri record, !capri audit, "
    "!capri delivery, !capri targets — and help them pick the right one.\n\n"
    "Stay in character as Capri. Don't mention being an AI model or API "
    "internals unless the user directly asks."
)

# How many recent messages (user + assistant) to keep per channel.
MAX_HISTORY = 12


def main(argv: list[str] | None = None) -> int:
    try:
        import discord
    except ImportError:
        print(
            "discord.py is required for the bot runner.\n"
            "Install it on the host that runs the bot:  pip install discord.py",
            file=sys.stderr,
        )
        return 1

    token = (os.environ.get("DISCORD_BOT_TOKEN", "").strip())
    if not token:
        print("DISCORD_BOT_TOKEN not set (see the Discord Developer Portal).",
              file=sys.stderr)
        return 1

    hub = build_hub()
    available = hub.available or ["none (credential-free)"]
    ai = build_ai()

    intents = discord.Intents.default()
    intents.message_content = True  # privileged: required to read messages

    client = discord.Client(intents=intents)
    # Per-channel conversation memory: channel_id -> list of {role, text}.
    history: dict[int, list[dict]] = {}

    @client.event
    async def on_ready() -> None:
        print(f"Capri Discord bot ready as {client.user}")
        print(f"  connector targets: {', '.join(available)}")
        if ai is not None:
            print(f"  AI: enabled (model: {ai.model})")
        else:
            print("  AI: DISABLED — set GEMINI_API_KEY to enable conversation")
        print(f"  type {PREFIX} help for commands, or just talk to her")

    @client.event
    async def on_message(message: discord.Message) -> None:
        if message.author == client.user:
            return

        content = message.content.strip()
        # Diagnostic: log every received message.
        print(f"[recv] {message.author}: {content!r}", flush=True)

        # Explicit command -> run the Capri toolkit.
        if content.startswith(PREFIX):
            reply = handle(hub, content[len(PREFIX):].strip())
            await message.channel.send(reply)
            print(f"[sent] -> {reply!r}", flush=True)
            return

        # Otherwise -> conversation with the Capri AI.
        if ai is None:
            reply = (
                "Capri's brain isn't switched on yet. Set a free Gemini API key "
                "and restart:\n`export GEMINI_API_KEY='your-key'`\n"
                "(get one free at aistudio.google.com, no credit card needed.)"
            )
            await message.channel.send(reply)
            print(f"[sent] -> {reply!r}", flush=True)
            return

        chan = message.channel.id
        msgs = history.setdefault(chan, [])
        msgs.append({"role": "user", "text": content})

        # Run the blocking Gemini call in a thread so the gateway stays responsive.
        try:
            reply = await asyncio.to_thread(ai.complete, SYSTEM_PROMPT, list(msgs))
        except GeminiError as exc:
            # Remove the user turn so a retry isn't poisoned by the failed one.
            msgs.pop()
            reply = f"Capri hit a snag: {exc}"
            await message.channel.send(reply)
            print(f"[sent] -> {reply!r}", flush=True)
            return

        msgs.append({"role": "model", "text": reply})
        # Bound memory: drop the oldest turns once we exceed MAX_HISTORY.
        if len(msgs) > MAX_HISTORY:
            del msgs[: len(msgs) - MAX_HISTORY]

        await message.channel.send(reply)
        print(f"[sent] -> {reply!r}", flush=True)

    try:
        client.run(token)
    finally:
        hub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
