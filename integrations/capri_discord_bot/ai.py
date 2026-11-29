"""Gemini (Google AI Studio) client for the Capri Discord bot.

Uses only the Python standard library (``urllib``) to call the Gemini
``generateContent`` endpoint, so the bot needs no extra pip dependency beyond
``discord.py``. The free tier (Google AI Studio) requires no credit card and
offers generous daily limits — ideal for a personal Discord assistant.

The bot runs on a host that can reach ``generativelanguage.googleapis.com``
(the Termux host — not the Capri sandbox, which is egress-blocked).

Get a free key at https://aistudio.google.com  ->  "Get API key".
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

# Primary model — Google retires old model IDs over time, so keep a fallback
# chain. complete() tries each in order; on a 404 (model unavailable) it
# automatically moves to the next, and reports a clear error if all fail.
# Overridable via GEMINI_MODEL.
DEFAULT_MODEL = "gemini-3.8-flash"
FALLBACK_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
]
API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiError(Exception):
    """Raised when a Gemini API call fails (message is user-friendly)."""


def build_payload(system: str, history: list[dict]) -> dict:
    """Build a Gemini ``generateContent`` request payload.

    ``history`` is a list of ``{"role": "user" | "model", "text": str}``
    messages. Pure function — fully testable without a network.
    """
    contents = []
    for msg in history:
        # Gemini expects the assistant role as "model".
        role = "model" if msg["role"] == "model" else "user"
        contents.append({"role": role, "parts": [{"text": msg["text"]}]})
    return {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024},
    }


def parse_response(data: dict) -> str:
    """Extract the assistant text from a Gemini ``generateContent`` response.

    Pure function — fully testable without a network.
    """
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts).strip()


class GeminiClient:
    """Minimal, dependency-free client for the Gemini generateContent API.

    A list of candidate models is tried in order; if a model is unavailable
    (HTTP 404 — Google retires model IDs), the next one is used automatically.
    """

    def __init__(self, api_key: str, model: str = DEFAULT_MODEL,
                 base: str = API_BASE):
        self.api_key = api_key
        self.model = model
        self.base = base

    def _models(self) -> list[str]:
        """The ordered list of models to try: the chosen one first, then fallbacks."""
        seen: list[str] = []
        for m in [self.model, *FALLBACK_MODELS]:
            if m and m not in seen:
                seen.append(m)
        return seen

    def _request(self, model: str, payload: dict) -> str:
        """Send one generateContent request for ``model``; return reply text.

        Raises :class:`GeminiError`. The ``model_unavailable`` flag is set on
        the raised error when the failure is a 404 (so the caller can fall back).
        """
        url = f"{self.base}/models/{model}:generateContent?key={self.api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise GeminiError(
                    "Gemini is rate-limited right now — wait a minute and try again."
                )
            body = ""
            if exc.fp is not None:
                try:
                    raw = exc.read()
                    body = raw.decode("utf-8", "replace") if isinstance(
                        raw, bytes
                    ) else str(raw)
                except Exception:
                    body = ""
            err = GeminiError(f"Gemini API error {exc.code}. {body[:200]}")
            err.model_unavailable = exc.code == 404
            raise err
        except (urllib.error.URLError, OSError) as exc:
            raise GeminiError(f"Can't reach the Gemini API: {exc}")

        text = parse_response(data)
        if not text:
            raise GeminiError("Gemini returned an empty reply — try again.")
        return text

    def complete(self, system: str, history: list[dict]) -> str:
        """Send a chat request and return the assistant's reply text.

        Tries each model in the fallback chain; if a model is unavailable
        (404) it transparently moves to the next. Raises :class:`GeminiError`
        on any unrecoverable failure (rate limit, network, all models gone).
        """
        payload = build_payload(system, history)
        last_error: GeminiError | None = None
        for model in self._models():
            try:
                return self._request(model, payload)
            except GeminiError as exc:
                if getattr(exc, "model_unavailable", False):
                    last_error = exc
                    continue  # try the next model
                raise  # non-404 error: don't fall back
        if last_error is not None:
            raise GeminiError(
                "None of the available Gemini models responded "
                f"({last_error})."
            )
        raise GeminiError("No Gemini models configured.")


def build_ai():
    """Build a :class:`GeminiClient` from the environment, or ``None``.

    Returns ``None`` when ``GEMINI_API_KEY`` is not set, so the bot can tell
    the user exactly what's missing instead of crashing.
    """
    key = (os.environ.get("GEMINI_API_KEY", "") or "").strip()
    if not key:
        return None
    model = (os.environ.get("GEMINI_MODEL", "") or "").strip() or DEFAULT_MODEL
    return GeminiClient(key, model=model)
