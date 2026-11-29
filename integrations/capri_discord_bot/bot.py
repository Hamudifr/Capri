"""Discord gateway runner for the Capri bot.

A thin wrapper: it connects to Discord's gateway via ``discord.py`` and routes
every ``!capri`` message to the pure, testable :func:`commands.handle`, which
drives the Capri connector hub. This file is the only part that imports
``discord.py`` (the community-standard, well-tested gateway client), so the
Capri behavior stays verifiable without a live Discord connection.

Run on a host that can reach ``discord.com`` (not the Capri sandbox, which is
egress-blocked):

    pip install discord.py
    export DISCORD_BOT_TOKEN=...        # from the Discord Developer Portal
    # plus any connector tokens you want active (LINEAR_API_KEY, etc.)
    python -m integrations.capri_discord_bot.bot

Requires the **Message Content Intent** enabled on the bot.
"""

from __future__ import annotations

import os
import sys

from .commands import PREFIX, build_hub, handle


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

    intents = discord.Intents.default()
    intents.message_content = True  # privileged: required to read messages

    client = discord.Client(intents=intents)

    @client.event
    async def on_ready() -> None:
        print(f"Capri Discord bot ready as {client.user}")
        print(f"  connector targets: {', '.join(available)}")
        print(f"  type {PREFIX} help to see commands")

    @client.event
    async def on_message(message: discord.Message) -> None:
        if message.author == client.user:
            return
        # Diagnostic: log every received message so we can see whether the
        # gateway delivers message content at all (Message Content Intent).
        print(f"[recv] {message.author}: {message.content!r}", flush=True)
        if not message.content.startswith(PREFIX):
            return
        reply = handle(hub, message.content[len(PREFIX):].strip())
        await message.channel.send(reply)
        print(f"[sent] -> {reply!r}", flush=True)

    try:
        client.run(token)
    finally:
        hub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
