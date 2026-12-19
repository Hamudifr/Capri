"""Interactive live Vercel status page for the Capri repository.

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

_PAGE = rb"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Capri</title>
<meta name="description" content="Capri agent runtime: live repository status, remaining work, latest commits.">
<script>
  window.si = window.si || function () { (window.siq = window.siq || []).push(arguments); };
</script>
<script defer src="/_vercel/speed-insights/script.js"></script>
<style>
  :root{color-scheme:dark;--ink:#0b0d10;--paper:#e8e6e1;--muted:#9a958c;--line:#2a2e35;--pink:#ff5c8a;--green:#3ddc97;--amber:#ffb454;--panel:#11141a}
  :root[data-theme=light]{color-scheme:light;--ink:#f4f1ea;--paper:#17181c;--muted:#5d594f;--line:#d8d2c4;--panel:#fffdf7}
  *{box-sizing:border-box} body{margin:0;background:var(--ink);color:var(--paper);font:16px/1.6 ui-sans-serif,system-ui,sans-serif;transition:background .25s,color .25s}
  main{max-width:56rem;margin:0 auto;padding:3.5rem 1.5rem 3rem}
  .top{display:flex;justify-content:space-between;align-items:center;gap:1rem}
  .kicker{font:12px/1 ui-monospace,monospace;letter-spacing:.22em;text-transform:uppercase;color:var(--pink);margin:0}
  button{font:13px ui-monospace,monospace;background:var(--panel);color:var(--paper);border:1px solid var(--line);border-radius:999px;padding:.45rem .9rem;cursor:pointer}
  button:hover,button[aria-pressed=true]{border-color:var(--pink);color:var(--pink)}
  h1{font-size:clamp(3rem,12vw,5.5rem);line-height:.95;margin:.8rem 0 0;letter-spacing:-.03em;font-weight:800}
  h1 .dot{color:var(--pink)} .lede{font-size:1.15rem;margin:1.2rem 0 .5rem;max-width:36rem}
  .sub{color:var(--muted);margin:0;max-width:36rem}
  .live{display:flex;flex-wrap:wrap;gap:.5rem 2.5rem;margin:2rem 0 0;padding:1rem 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-family:ui-monospace,monospace}
  .live b{display:block;font-size:1.9rem;line-height:1.1} .live span{color:var(--muted);font-size:.78rem;text-transform:uppercase;letter-spacing:.14em}
  .pulse{display:inline-block;width:.55rem;height:.55rem;border-radius:50%;background:var(--amber);margin-right:.45rem}
  .pulse.on{background:var(--green);animation:p 2s infinite} @keyframes p{50%{opacity:.35}}
  @media(prefers-reduced-motion:reduce){.pulse.on{animation:none}}
  h2{font:12px/1 ui-monospace,monospace;letter-spacing:.22em;text-transform:uppercase;color:var(--muted);margin:2.5rem 0 .8rem}
  .controls{display:flex;flex-wrap:wrap;gap:.5rem;margin-bottom:.5rem}
  input{flex:1;min-width:10rem;background:var(--panel);color:var(--paper);border:1px solid var(--line);border-radius:999px;padding:.45rem 1rem;font:14px ui-sans-serif,system-ui}
  ul.rows{list-style:none;margin:0;padding:0}
  ul.rows li{display:flex;justify-content:space-between;gap:1rem;padding:.75rem 0;border-bottom:1px solid var(--line);align-items:baseline}
  .tag{font:11px ui-monospace,monospace;color:var(--pink);white-space:nowrap}
  .when{color:var(--muted);font:12px ui-monospace,monospace;white-space:nowrap}
  .status ul{list-style:none;margin:0;padding:0}.status li{display:flex;justify-content:space-between;gap:1rem;padding:.8rem 0;border-bottom:1px solid var(--line)}
  .status strong{font:600 13px/1.6 ui-monospace,monospace;white-space:nowrap}
  .ok{color:var(--green)}.warn{color:var(--amber)}.muted{color:var(--muted);font-size:.9rem}
  .quick{display:flex;flex-wrap:wrap;gap:.8rem;align-items:center;background:var(--panel);border:1px solid var(--line);border-radius:.8rem;padding:1rem}
  .quick code{font:14px ui-monospace,monospace;flex:1;min-width:14rem}
  footer{display:flex;flex-wrap:wrap;gap:.5rem 2rem;color:var(--muted);font:13px/1.6 ui-monospace,monospace;margin-top:2.5rem}
  a{color:var(--paper);text-decoration-color:var(--pink);text-underline-offset:3px}a:hover{color:var(--pink)}
</style>
</head>
<body>
<main>
<div class="top"><p class="kicker">Agent runtime &middot; live status</p>
<button id="theme" type="button" aria-label="Toggle theme">theme</button></div>
<h1>Capri<span class="dot">.</span></h1>
<p class="lede">Provider-neutral runtime for reliable, evidence-driven AI workflows.</p>
<p class="sub">An agent's work should be provable, not just plausible. This page proves it live: remaining work and latest commits straight from GitHub, fetched in your browser &mdash; no server cost.</p>

<section class="live" aria-label="Live counters">
<div><b id="c-prs">&ndash;</b><span>open PRs</span></div>
<div><b id="c-issues">&ndash;</b><span>open issues</span></div>
<div><b id="c-stars">&ndash;</b><span>stars</span></div>
<div><b id="c-main">&ndash;</b><span>main</span></div>
</section>
<p class="muted"><span class="pulse" id="pulse"></span><span id="live-note">Loading live GitHub data&hellip;</span>
<button id="refresh" type="button">refresh</button></p>

<h2>Not done yet &mdash; remaining work</h2>
<div class="controls" role="group" aria-label="Filter remaining work">
<button type="button" data-filter="all" aria-pressed="true">all</button>
<button type="button" data-filter="pr" aria-pressed="false">pull requests</button>
<button type="button" data-filter="issue" aria-pressed="false">issues</button>
<input id="search" type="search" placeholder="filter by title&hellip;" aria-label="Filter by title">
</div>
<ul class="rows" id="board"><li class="muted">Loading&hellip;</li></ul>

<h2>Latest commits</h2>
<ul class="rows" id="commits"><li class="muted">Loading&hellip;</li></ul>

<h2>Quick start</h2>
<div class="quick"><code id="qs">git clone https://github.com/Hamudifr/Capri &amp;&amp; cd Capri &amp;&amp; python -m pip install . &amp;&amp; capri doctor</code>
<button id="copy" type="button">copy</button></div>

__INFRA_STATUS__

<footer>
<span>Deployed commit <code>__COMMIT__</code></span>
<a href="https://github.com/Hamudifr/Capri">github.com/Hamudifr/Capri</a>
<a href="https://github.com/Hamudifr/Capri/blob/main/docs/GOLDEN_RULES.md">golden rules</a>
</footer>
</main>
<script>
"use strict";
const API="https://api.github.com/repos/Hamudifr/Capri";
const FALLBACK={prs:[{number:332,title:"Arena distill tracker",html_url:"https://github.com/Hamudifr/Capri/pull/332",updated_at:""},{number:342,title:"Divergence tracker",html_url:"https://github.com/Hamudifr/Capri/pull/342",updated_at:""}],
issues:[{number:19,title:"Memory / replication",html_url:"https://github.com/Hamudifr/Capri/issues/19",updated_at:""},{number:246,title:"Nexus checkpoint gates",html_url:"https://github.com/Hamudifr/Capri/issues/246",updated_at:""}],
commits:[],stars:null,main:"8a085bd7"};
let board=[];
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function ago(iso){if(!iso)return"";const s=(Date.now()-Date.parse(iso))/1e3;
 if(s<3600)return Math.max(1,Math.round(s/60))+"m ago";if(s<86400)return Math.round(s/3600)+"h ago";return Math.round(s/86400)+"d ago";}
function count(el,to){if(to==null){el.textContent="\u2013";return;}
 const t0=performance.now();(function step(t){const p=Math.min(1,(t-t0)/600);
 el.textContent=Math.round(to*p);if(p<1)requestAnimationFrame(step);})(t0);}
function renderBoard(){
 const f=document.querySelector("[data-filter][aria-pressed=true]").dataset.filter;
 const q=$("search").value.toLowerCase();
 const rows=board.filter(x=>(f==="all"||x.kind===f)&&x.title.toLowerCase().includes(q));
 $("board").innerHTML=rows.length?rows.map(x=>
  `<li><span><span class="tag">${x.kind==="pr"?"PR":"ISSUE"} #${x.number}</span> <a href="${esc(x.html_url)}">${esc(x.title)}</a></span><span class="when">${ago(x.updated_at)}</span></li>`).join("")
  :'<li class="muted">Nothing matches. Either done, or filtered out.</li>';
}
function render(d,live){
 board=[...d.prs.map(x=>({...x,kind:"pr"})),...d.issues.map(x=>({...x,kind:"issue"}))]
   .sort((a,b)=>String(b.updated_at).localeCompare(String(a.updated_at)));
 count($("c-prs"),d.prs.length);count($("c-issues"),d.issues.length);count($("c-stars"),d.stars);
 $("c-main").textContent=d.main?d.main.slice(0,7):"\u2013";
 $("commits").innerHTML=d.commits.length?d.commits.map(c=>
  `<li><span><span class="tag">${esc(c.sha.slice(0,7))}</span> <a href="${esc(c.html_url)}">${esc(c.commit.message.split("\n")[0])}</a></span><span class="when">${ago(c.commit.author.date)}</span></li>`).join("")
  :'<li class="muted">Commit feed unavailable right now.</li>';
 renderBoard();
 $("pulse").className="pulse"+(live?" on":"");
 $("live-note").textContent=live?"Live from GitHub API \u00b7 cached 10 min in your browser \u00b7 "+new Date().toLocaleTimeString()
  :"GitHub API unreachable or rate-limited \u2014 showing last known snapshot, labeled as such.";
}
async function get(path){
 const key="capri:"+path,hit=localStorage.getItem(key);
 if(hit){const c=JSON.parse(hit);if(Date.now()-c.t<600000)return c.v;}
 const r=await fetch(API+path,{headers:{Accept:"application/vnd.github+json"}});
 if(!r.ok)throw new Error(r.status);
 const v=await r.json();
 try{localStorage.setItem(key,JSON.stringify({t:Date.now(),v}));}catch(e){}
 return v;
}
async function load(force){
 if(force)Object.keys(localStorage).filter(k=>k.startsWith("capri:")).forEach(k=>localStorage.removeItem(k));
 try{
  const [repo,prs,issues,commits]=await Promise.all([
   get(""),get("/pulls?state=open&per_page=50"),get("/issues?state=open&per_page=50"),get("/commits?per_page=5")]);
  render({prs,issues:issues.filter(i=>!i.pull_request),commits,stars:repo.stargazers_count,
          main:commits[0]?commits[0].sha:""},true);
 }catch(e){render(FALLBACK,false);}
}
document.querySelectorAll("[data-filter]").forEach(b=>b.onclick=()=>{
 document.querySelectorAll("[data-filter]").forEach(x=>x.setAttribute("aria-pressed","false"));
 b.setAttribute("aria-pressed","true");renderBoard();});
$("search").oninput=renderBoard;
$("refresh").onclick=()=>load(true);
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("qs").textContent);
 $("copy").textContent="copied";setTimeout(()=>$("copy").textContent="copy",1500);}catch(e){$("copy").textContent="select + copy";}};
const saved=localStorage.getItem("capri-theme");
if(saved)document.documentElement.dataset.theme=saved;
$("theme").onclick=()=>{const t=document.documentElement.dataset.theme==="light"?"dark":"light";
 document.documentElement.dataset.theme=t;localStorage.setItem("capri-theme",t);};
load(false);
</script>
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
