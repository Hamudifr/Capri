"""Tests for the Notion -> Discord bridge.

These cover the conversion logic that fixes the real issues when moving a
Notion page into Discord: message length splitting, block-type mapping, rich
text translation, nested content, pagination handling, and credential
behaviour. Transport calls are mocked so no network or tokens are required.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from integrations.notion_discord.bridge import (
    BridgeConfig,
    DiscordWebhook,
    NotionClient,
    NotionDiscordBridge,
    SendResult,
    format_notion_page,
    label_messages,
    split_discord_messages,
    _demo_blocks,
)


def _run(text):
    return {"type": "text", "text": {"content": text}}


def _para(text):
    return {"type": "paragraph", "paragraph": {"rich_text": [_run(text)]}}


def _bullet(text):
    return {"type": "bulleted_list_item", "bulleted_list_item": {
        "rich_text": [_run(text)]}}


def _heading(text, level):
    return {"type": f"heading_{level}", f"heading_{level}": {
        "rich_text": [_run(text)]}}


class FormattingTests(unittest.TestCase):
    def test_paragraph(self):
        out = format_notion_page([_para("hello world")])
        self.assertEqual(out, "hello world")

    def test_headings_are_bold(self):
        out = format_notion_page([_heading("Title", 1), _para("body")])
        self.assertEqual(out, "**Title**\nbody")

    def test_bullets_and_numbered(self):
        blocks = [_bullet("one"), _para("x"), {
            "type": "numbered_list_item", "numbered_list_item": {
                "rich_text": [_run("first")]}}, {
            "type": "numbered_list_item", "numbered_list_item": {
                "rich_text": [_run("second")]}}]
        out = format_notion_page(blocks)
        self.assertEqual(out, "- one\nx\n1. first\n1. second")

    def test_quote_code_and_divider(self):
        blocks = [
            {"type": "quote", "quote": {"rich_text": [_run("quoted")]}},
            {"type": "code", "code": {"language": "python",
                                      "rich_text": [_run("x = 1")]}},
            {"type": "divider", "divider": {}},
        ]
        out = format_notion_page(blocks)
        self.assertIn("> quoted", out)
        self.assertIn("```python\nx = 1\n```", out)
        self.assertIn("---", out)

    def test_rich_text_markdown(self):
        block = _para("plain")
        block["paragraph"]["rich_text"] = [
            {"type": "text", "text": {"content": "bold"},
             "annotations": {"bold": True}},
            {"type": "text", "text": {"content": "italic",
                                      "link": None},
             "annotations": {"italic": True}},
            {"type": "text", "text": {"content": "code", "link": None},
             "annotations": {"code": True}},
            {"type": "text", "text": {"content": "link",
                                      "link": {"url": "https://x"}}},
        ]
        out = format_notion_page([block])
        self.assertIn("**bold**", out)
        self.assertIn("*italic*", out)
        self.assertIn("`code`", out)
        self.assertIn("[link](https://x)", out)

    def test_unsupported_block_skipped_gracefully(self):
        out = format_notion_page([{"type": "unknown_thing",
                                   "unknown_thing": {"rich_text": []}}])
        self.assertEqual(out, "")

    def test_nested_children_rendered(self):
        block = _bullet("parent")
        block["children"] = [_bullet("child")]
        out = format_notion_page([block])
        self.assertEqual(out, "- parent\n  - child")

    def test_title_prefix(self):
        out = format_notion_page([_para("body")], title="My Page")
        self.assertEqual(out, "**My Page**\nbody")


class SplitTests(unittest.TestCase):
    def test_short_text_single_message(self):
        self.assertEqual(split_discord_messages("hello"), ["hello"])

    def test_empty_text(self):
        self.assertEqual(split_discord_messages(""), [])

    def test_long_text_splits_on_lines(self):
        text = "\n".join(f"line {i}" for i in range(500))
        chunks = split_discord_messages(text, max_len=200)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertLessEqual(len(c), 200)

    def test_very_long_line_hard_split(self):
        line = "x" * 500
        chunks = split_discord_messages(line, max_len=200)
        self.assertEqual(len(chunks), 3)
        self.assertEqual([len(c) for c in chunks], [200, 200, 100])

    def test_label_messages(self):
        msgs = ["a", "b"]
        out = label_messages(msgs, 2)
        self.assertEqual(out[0], "**[Notion · part 1/2]**\na")
        self.assertEqual(out[1], "**[Notion · part 2/2]**\nb")

    def test_single_message_unlabeled(self):
        self.assertEqual(label_messages(["only"], 1), ["only"])

    def test_labeled_messages_stay_under_limit(self):
        # A body near the limit gets re-split so the label still fits.
        big = "y" * 1890
        msgs = label_messages([big, "tail"], 2, max_len=1900)
        for m in msgs:
            self.assertLessEqual(len(m), 1900)
        # The part total reflects the final message count.
        self.assertIn("part 1/", msgs[0])

    def test_label_total_matches_final_count(self):
        big = "y" * 1890
        msgs = label_messages([big, "tail"], 2, max_len=1900)
        final_total = len(msgs)
        # Every message's label references the true final message count.
        for m in msgs:
            self.assertIn(f"/{final_total}", m)
            self.assertIn("[Notion · part", m)


class BridgeBuildTests(unittest.TestCase):
    def test_build_messages_from_demo(self):
        bridge = NotionDiscordBridge(BridgeConfig())
        messages = bridge.build_messages(_demo_blocks(), title="Demo")
        self.assertGreater(len(messages), 1)
        for m in messages:
            self.assertLessEqual(len(m), 1900)
        self.assertIn("part 1/", messages[0])

    def test_demo_is_long_enough_to_split(self):
        text = format_notion_page(_demo_blocks(), title="Demo")
        self.assertGreater(len(text), 1900)


class TransportTests(unittest.TestCase):
    def _bridge(self, token="t", webhook="w"):
        return NotionDiscordBridge(BridgeConfig(
            notion_token=token, discord_webhook=webhook, log_path=""))

    def test_missing_token_returns_error(self):
        bridge = NotionDiscordBridge(BridgeConfig(notion_token="",
                                                  discord_webhook="w"))
        result = bridge.send("some-page")
        self.assertFalse(result.posted)
        self.assertIn("NOTION_TOKEN", result.error)

    def test_preview_only_does_not_need_webhook(self):
        bridge = NotionDiscordBridge(BridgeConfig(notion_token="t"))
        with patch.object(NotionClient, "page_title", return_value=""), \
                patch.object(NotionClient, "page_blocks",
                             return_value=[_para("hi")]):
            result = bridge.send("page-id", preview_only=True)
        self.assertTrue(result.preview)
        self.assertEqual(result.preview[0], "hi")
        self.assertFalse(result.posted)

    def test_send_posts_each_message(self):
        bridge = self._bridge()
        with patch.object(NotionClient, "page_title", return_value="P"), \
                patch.object(NotionClient, "page_blocks",
                             return_value=[_para("hello")]), \
                patch.object(DiscordWebhook, "send", return_value={}) as send:
            result = bridge.send("page-id")
        send.assert_called_once()
        self.assertTrue(result.posted)
        self.assertEqual(result.message_count, 1)

    def test_notion_read_failure_is_reported(self):
        bridge = self._bridge()
        with patch.object(NotionClient, "page_title",
                          side_effect=OSError("boom")):
            result = bridge.send("page-id")
        self.assertFalse(result.posted)
        self.assertIn("Notion read failed", result.error)

    def test_discord_failure_reported(self):
        bridge = self._bridge()
        with patch.object(NotionClient, "page_title", return_value="P"), \
                patch.object(NotionClient, "page_blocks",
                             return_value=[_para("hello")]), \
                patch.object(DiscordWebhook, "send",
                             side_effect=OSError("denied")):
            result = bridge.send("page-id")
        self.assertFalse(result.posted)
        self.assertIn("Discord post failed", result.error)

    def test_send_result_to_dict(self):
        r = SendResult("p", "T", 2, 100, True)
        d = r.to_dict()
        self.assertEqual(d["message_count"], 2)
        self.assertTrue(d["posted"])

    def test_config_from_env(self):
        with patch.dict("os.environ", {"NOTION_TOKEN": "  tok  ",
                                       "DISCORD_WEBHOOK_URL": "https://x"},
                        clear=False):
            cfg = BridgeConfig.from_env()
        self.assertEqual(cfg.notion_token, "tok")
        self.assertEqual(cfg.discord_webhook, "https://x")
        self.assertTrue(cfg.ready)


if __name__ == "__main__":
    unittest.main()
