"""Tests for the Capri Discord bot runner's offline guard paths (S30).

``integrations.capri_discord_bot.bot`` is the only module that imports
``discord.py`` and needs a live gateway connection, so the existing discord test
skipped it entirely. The runner's ``main()`` has guard paths that run *before*
any network/gateway work and are fully testable offline: missing ``discord.py``
and missing ``DISCORD_BOT_TOKEN`` both return ``1`` with a stderr message.
"""
from __future__ import annotations

import io
import sys
import types
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from integrations.capri_discord_bot.bot import (
    MAX_HISTORY,
    SYSTEM_PROMPT,
    main,
)


class BotRunnerGuardTests(unittest.TestCase):
    def test_missing_discord_returns_one(self) -> None:
        # Force ``import discord`` to raise ImportError.
        with patch.dict(sys.modules, {"discord": None}):
            with redirect_stderr(io.StringIO()) as err:
                code = main([])
        self.assertEqual(code, 1)
        self.assertIn("discord.py is required", err.getvalue())

    def test_missing_token_returns_one(self) -> None:
        # Provide a minimal fake ``discord`` so the import succeeds, then the
        # missing-token guard must return 1 before any gateway work.
        fake = types.ModuleType("discord")
        fake.Intents = types.SimpleNamespace(default=lambda: None)
        with patch.dict(sys.modules, {"discord": fake}):
            with patch.dict("os.environ", {"DISCORD_BOT_TOKEN": ""}, clear=False):
                with redirect_stderr(io.StringIO()) as err:
                    code = main([])
        self.assertEqual(code, 1)
        self.assertIn("DISCORD_BOT_TOKEN not set", err.getvalue())

    def test_missing_token_with_whitespace_returns_one(self) -> None:
        fake = types.ModuleType("discord")
        fake.Intents = types.SimpleNamespace(default=lambda: None)
        with patch.dict(sys.modules, {"discord": fake}):
            with patch.dict("os.environ", {"DISCORD_BOT_TOKEN": "  "}, clear=False):
                with redirect_stderr(io.StringIO()) as err:
                    code = main([])
        self.assertEqual(code, 1)
        self.assertIn("DISCORD_BOT_TOKEN not set", err.getvalue())


class BotRunnerConstantsTests(unittest.TestCase):
    def test_system_prompt_is_non_empty(self) -> None:
        self.assertIsInstance(SYSTEM_PROMPT, str)
        self.assertTrue(SYSTEM_PROMPT.strip())
        self.assertIn("Capri", SYSTEM_PROMPT)

    def test_max_history_is_positive(self) -> None:
        self.assertEqual(MAX_HISTORY, 12)


if __name__ == "__main__":
    unittest.main()
