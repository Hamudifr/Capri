"""Minimal Vercel status page for the Capri repository.

The Capri runtime itself is a CLI/agent (the ``capri`` console script
declared in ``pyproject.toml``). This WSGI entrypoint serves a small
status page and reads only the public, keyless Supabase keep-alive probe.
It never uses a database credential or exposes raw telemetry.
"""

from __future__ import annotations

import html
import json
import os
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

_PAGE = b"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Capri &mdash; status</title>
<meta name="description" content="Capri agent runtime: repository and infrastructure status.">
<script>
  window.si = window.si || function () { (window.siq = window.siq || []).push(arguments); };
</script>
<script defer src="/_vercel/speed-insights/script.js"></script>
<style>
  :root { color-scheme: dark; --ink:#0b0d10; --paper:#e8e6e1; --muted:#9a958c;
          --line:#2a2e35; --pink:#ff5c8a; --green:#3ddc97; --amber:#ffb454; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--ink); color:var(--paper);
         font:16px/1.6 ui-sans-serif, system-ui, sans-serif; }
  main { max-width:44rem; margin:0 auto; padding:4.5rem 1.5rem 3rem; }
  .kicker { font:12px/1 ui-monospace, monospace; letter-spacing:.22em;
            text-transform:uppercase; color:var(--pink); margin:0 0 1rem; }
  h1 { font-size:clamp(3rem,12vw,5.5rem); line-height:.95; margin:0;
       letter-spacing:-.03em; font-weight:800; }
  h1 .dot { color:var(--pink); }
  .lede { font-size:1.15rem; color:var(--paper); margin:1.5rem 0 .5rem; max-width:34rem; }
  .sub { color:var(--muted); margin:0; max-width:34rem; }
  .rule { border:0; border-top:1px solid var(--line); margin:2.5rem 0; }
  .status h2 { font:12px/1 ui-monospace, monospace; letter-spacing:.22em;
               text-transform:uppercase; color:var(--muted); margin:0 0 .5rem; }
  .status ul { list-style:none; margin:0; padding:0; }
  .status li { display:flex; justify-content:space-between; gap:1rem;
               padding:.8rem 0; border-bottom:1px solid var(--line); }
  .status strong { font:600 13px/1.6 ui-monospace, monospace; white-space:nowrap; }
  .ok { color:var(--green); } .warn { color:var(--amber); }
  .muted { color:var(--muted); font-size:.9rem; }
  footer { display:flex; flex-wrap:wrap; gap:.5rem 2rem; color:var(--muted);
           font:13px/1.6 ui-monospace, monospace; }
  footer code { color:var(--paper); }
  a { color:var(--paper); text-decoration-color:var(--pink); text-underline-offset:3px; }
  a:hover { color:var(--pink); }
</style>
</head>
<body>
<main>
<p class="kicker">Agent runtime &middot; status</p>
<h1>Capri<span class="dot">.</span></h1>
<p class="lede">Provider-neutral runtime for reliable, evidence-driven AI
workflows &mdash; durable state, permissioned execution, bounded orchestration,
project memory.</p>
<p class="sub">An agent's work should be provable, not just plausible.
The runtime ships as the <code>capri</code> CLI; this page only reports
repository and infrastructure status.</p>
<hr class="rule">
__INFRA_STATUS__
<hr class="rule">
<footer>
<span>Deployed commit <code>__COMMIT__</code></span>
<a href="https://github.com/Hamudifr/Capri">github.com/Hamudifr/Capri</a>
</footer>
</main>
</body>
</html>
"""


def _load_supabase_status() -> dict[str, bool | str] | None:
    """Read the safe keyless probe, failing closed on every bad response."""
    project_ref = os.environ.get("SUPABASE_PROJECT_REF", "").strip()
    base_url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    if not re.fullmatch(r"[a-z0-9]{20}", project_ref):
        return None

    parsed = urlsplit(base_url)
    expected_host = f"{project_ref}.supabase.co"
    if (
        parsed.scheme != "https"
        or parsed.netloc != expected_host
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        return None

    class _NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, new_url):
            # The health probe is a fixed host. Never follow a redirect to
            # an arbitrary destination from the remote response.
            return None

    try:
        opener = build_opener(_NoRedirect)
        with opener.open(
            f"{base_url}/functions/v1/capri-keepalive", timeout=2
        ) as response:
            if response.status != 200:
                return None
            raw = response.read(4097)
    except (OSError, ValueError):
        return None

    if len(raw) > 4096:
        return None
    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None

    keys = ("ok", "under_limit", "cron_active", "cron_stale")
    if any(type(payload.get(key)) is not bool for key in keys):
        return None

    checked_at = payload.get("time")
    if not isinstance(checked_at, str) or len(checked_at) > 64:
        checked_at = ""
    return {key: payload[key] for key in keys} | {"time": checked_at}


def _render_status(status: dict[str, bool | str] | None) -> str:
    """Render only fixed labels and strict boolean results from the probe."""
    if status is None:
        return (
            '<section class="status" aria-labelledby="infra-title">'
            '<h2 id="infra-title">Infrastructure status</h2>'
            '<p class="warn">Live Supabase check unavailable. Status is unverified.</p>'
            '<p class="muted">No credentials or database details are displayed.</p>'
            '</section>'
        )

    checks = (
        ("Supabase database probe", status["ok"], "Responding", "Unavailable"),
        ("Free-plan usage threshold", status["under_limit"], "Within threshold", "Attention required"),
        (
            "Daily keep-alive scheduler",
            status["cron_active"] and not status["cron_stale"],
            "Active and recent",
            "Inactive or stale",
        ),
    )
    rows = []
    for label, healthy, good, bad in checks:
        state = good if healthy else bad
        css = "ok" if healthy else "warn"
        rows.append(
            f'<li><span>{label}</span><strong class="{css}">{state}</strong></li>'
        )

    checked_at = html.escape(str(status["time"]) or "time unavailable")
    return (
        '<section class="status" aria-labelledby="infra-title">'
        '<h2 id="infra-title">Infrastructure status</h2>'
        f'<ul>{"".join(rows)}</ul>'
        f'<p class="muted">Last checked: {checked_at}. The page may be CDN-cached for up to five minutes.</p>'
        '<p class="muted">Only boolean health signals are shown; no credentials or raw database metrics are exposed.</p>'
        '</section>'
    )


def app(environ, start_response):
    """Serve the status page and a bounded, credential-free health check."""
    commit = os.environ.get("VERCEL_GIT_COMMIT_SHA", "unknown")
    if not re.fullmatch(r"[0-9a-f]{7,64}", commit):
        commit = "unknown"

    status_markup = _render_status(_load_supabase_status())
    body = (
        _PAGE.replace(b"__COMMIT__", commit.encode("ascii"))
        .replace(b"__INFRA_STATUS__", status_markup.encode("utf-8"))
    )
    start_response(
        "200 OK",
        [
            ("Content-Type", "text/html; charset=utf-8"),
            # Live checks run only on cache misses. Repeat visits are served
            # from Vercel's CDN; the health signal can be up to five minutes old.
            ("Cache-Control", "public, max-age=60, s-maxage=300"),
            ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            ("X-Frame-Options", "DENY"),
            ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
            ("Strict-Transport-Security", "max-age=63072000"),
            ("Content-Length", str(len(body))),
        ],
    )
    if environ.get("REQUEST_METHOD") == "HEAD":
        return [b""]
    return [body]
