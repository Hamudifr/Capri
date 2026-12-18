"""Tests for the Capri Discord bot's Gemini AI layer.

The HTTP layer is tested by mocking ``urllib.request.urlopen`` so no network
is needed. The pure helpers (``build_payload``, ``parse_response``) are tested
directly.
"""

import json
import unittest
from unittest import mock

from integrations.capri_discord_bot.ai import (
    GeminiClient,
    GeminiError,
    build_ai,
    build_payload,
    parse_response,
)


def _fake_response(body: dict):
    """Build a mock object that mimics urlopen's context manager return."""
    data = json.dumps(body).encode("utf-8")
    resp = mock.MagicMock()
    resp.read.return_value = data
    resp.__enter__ = mock.MagicMock(return_value=resp)
    resp.__exit__ = mock.MagicMock(return_value=False)
    return resp


class PayloadTests(unittest.TestCase):
    def test_builds_contents_with_correct_roles(self):
        history = [
            {"role": "user", "text": "hi"},
            {"role": "model", "text": "hey there"},
        ]
        payload = build_payload("SYS", history)
        self.assertEqual(payload["systemInstruction"]["parts"][0]["text"], "SYS")
        roles = [c["role"] for c in payload["contents"]]
        self.assertEqual(roles, ["user", "model"])
        self.assertEqual(payload["contents"][1]["parts"][0]["text"], "hey there")

    def test_empty_history_still_has_system(self):
        payload = build_payload("SYS", [])
        self.assertEqual(payload["contents"], [])
        self.assertEqual(payload["systemInstruction"]["parts"][0]["text"], "SYS")


class ParseResponseTests(unittest.TestCase):
    def test_extracts_text(self):
        data = {
            "candidates": [
                {"content": {"parts": [{"text": "Hello "}], "role": "model"},
                 "finishReason": "STOP"}
            ]
        }
        # Note: text parts concatenate, including any leading space.
        self.assertEqual(parse_response(data), "Hello")

    def test_empty_candidates(self):
        self.assertEqual(parse_response({"candidates": []}), "")
        self.assertEqual(parse_response({}), "")

    def test_multiple_parts_concatenate(self):
        data = {
            "candidates": [
                {"content": {"parts": [{"text": "hi"}, {"text": " there"}]}}
            ]
        }
        self.assertEqual(parse_response(data), "hi there")


class CompleteTests(unittest.TestCase):
    def test_success(self):
        client = GeminiClient("AIza-test")
        body = {
            "candidates": [
                {"content": {"parts": [{"text": "How can I help?"}]}}
            ]
        }
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            return_value=_fake_response(body),
        ):
            out = client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertEqual(out, "How can I help?")

    def test_rate_limit_raises_gemini_error(self):
        import urllib.error

        client = GeminiClient("AIza-test")
        err = urllib.error.HTTPError(
            "http://x", 429, "Too Many Requests", {}, None
        )
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=err,
        ):
            with self.assertRaises(GeminiError) as ctx:
                client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertIn("rate-limited", str(ctx.exception))

    def test_network_error_raises_gemini_error(self):
        import urllib.error

        client = GeminiClient("AIza-test")
        err = urllib.error.URLError("no route")
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=err,
        ):
            with self.assertRaises(GeminiError) as ctx:
                client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertIn("Can't reach", str(ctx.exception))

    def test_empty_reply_raises(self):
        client = GeminiClient("AIza-test")
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            return_value=_fake_response({"candidates": []}),
        ):
            with self.assertRaises(GeminiError):
                client.complete("SYS", [{"role": "user", "text": "hi"}])


class BuildAiTests(unittest.TestCase):
    def test_none_when_key_missing(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(build_ai())

    def test_client_built_from_env(self):
        with mock.patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "AIza-xyz", "GEMINI_MODEL": "gemini-x"},
            clear=True,
        ):
            ai = build_ai()
        self.assertIsNotNone(ai)
        self.assertEqual(ai.api_key, "AIza-xyz")
        self.assertEqual(ai.model, "gemini-x")

    def test_default_model_when_unset(self):
        with mock.patch.dict(
            "os.environ", {"GEMINI_API_KEY": "AIza-xyz"}, clear=True
        ):
            ai = build_ai()
        self.assertEqual(ai.model, "gemini-3.8-flash")


class FallbackTests(unittest.TestCase):
    def test_falls_back_on_404(self):
        import urllib.error

        client = GeminiClient("AIza-test", model="gemini-retired")

        def make_404(*args, **kwargs):
            return urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)

        # First model (retired) -> 404, second model succeeds.
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=[
                make_404(),
                _fake_response(
                    {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
                ),
            ],
        ):
            out = client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertEqual(out, "ok")

    def test_raises_when_all_models_fail(self):
        import urllib.error

        client = GeminiClient("AIza-test", model="gemini-retired")

        def raise_404(*args, **kwargs):
            raise urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)

        # Every model returns 404.
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=raise_404,
        ):
            with self.assertRaises(GeminiError) as ctx:
                client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertIn("temporarily unavailable", str(ctx.exception))

    def test_non_recoverable_error_does_not_fall_back(self):
        # 401 is neither 404 (gone) nor 5xx (transient) -> surface immediately.
        import urllib.error

        client = GeminiClient("AIza-test", model="gemini-primary")
        err = urllib.error.HTTPError("http://x", 401, "Unauthorized", {}, None)
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=err,
        ):
            with self.assertRaises(GeminiError) as ctx:
                client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertIn("401", str(ctx.exception))


class RetryTests(unittest.TestCase):
    """Transient 5xx overload: retry with backoff, then fall back to next model."""

    def setUp(self):
        # Avoid real sleeps during retry backoff.
        self._sleep = mock.patch(
            "integrations.capri_discord_bot.ai.time.sleep", return_value=None
        )
        self._sleep.start()

    def tearDown(self):
        self._sleep.stop()

    def test_retries_transient_then_succeeds(self):
        import urllib.error

        client = GeminiClient("AIza-test", model="gemini-3.8-flash")
        ok_body = {"candidates": [{"content": {"parts": [{"text": "recovered"}]}}]}

        def make_503():
            return urllib.error.HTTPError("http://x", 503, "Unavailable", {}, None)

        # 503, then success on retry of the same model.
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=[make_503(), _fake_response(ok_body)],
        ):
            out = client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertEqual(out, "recovered")

    def test_falls_back_when_model_stays_overloaded(self):
        import urllib.error

        client = GeminiClient("AIza-test", model="gemini-3.8-flash")
        ok_body = {"candidates": [{"content": {"parts": [{"text": "alt ok"}]}}]}

        def make_503():
            return urllib.error.HTTPError("http://x", 503, "Unavailable", {}, None)

        # First model: 503 every retry (initial + 3 retries = 4 calls), then the
        # next model (3.5-flash) succeeds.
        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=[make_503() for _ in range(4)] + [_fake_response(ok_body)],
        ):
            out = client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertEqual(out, "alt ok")

    def test_all_models_overloaded_raises(self):
        import urllib.error

        client = GeminiClient("AIza-test", model="gemini-3.8-flash")

        def overloaded(*args, **kwargs):
            raise urllib.error.HTTPError("http://x", 503, "Unavailable", {}, None)

        with mock.patch(
            "integrations.capri_discord_bot.ai.urllib.request.urlopen",
            side_effect=overloaded,
        ):
            with self.assertRaises(GeminiError) as ctx:
                client.complete("SYS", [{"role": "user", "text": "hi"}])
        self.assertIn("temporarily unavailable", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
