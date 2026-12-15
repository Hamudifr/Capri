"""Web perimeter security audit core (S365).

Deterministic, stdlib-only model of ECC's web-perimeter-owasp-2025-audit
skill: a non-destructive, deterministic perimeter security audit against web
applications, APIs, and CDN edges, mapping observable edge findings to
**OWASP Top 10:2025** categories as perimeter leads.

The skill runs live ``curl`` probes; the adoptable deterministic core is the
**signature matching, cache-isolation validation, and finding classification**
machinery, which operates on captured HTTP responses (status, headers, body):

* ``validate_cache_buster`` - the ``^[0-9a-f]{16}$`` entropy gate;
* ``cache_isolation_proven`` - HIT-then-MISS query-key isolation proof;
* per-artifact signature checks (``/.git/HEAD``, ``/.git/config``,
  ``/docker-compose.yml``, env artifacts, lockfiles, ``.npmrc``);
* ``check_cors_reflection`` and ``check_cache_poisoning`` - reflection and
  replay severity escalation;
* transport/policy checks (HSTS, CSP, session cookies, error surface);
* ``audit_perimeter`` / ``format_audit`` - the findings + summary report,
  mapping each lead to its OWASP Top 10:2025 category.

The LLM-free checks are fully deterministic and testable from captured
responses. Application-layer areas (auth, authz, injection, logging) are
reported as *unverified by perimeter probing*.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

__all__ = [
    "SEVERITY_LOW", "SEVERITY_MEDIUM", "SEVERITY_HIGH", "SEVERITY_CRITICAL",
    "SEVERITIES",
    "UNVERIFIED_AREAS",
    "PERIMETER_LEAD_MAP",
    "Finding",
    "validate_cache_buster",
    "cache_isolation_proven",
    "check_git_head",
    "check_git_config",
    "check_docker_compose",
    "check_env_artifact",
    "check_cors_reflection",
    "check_cache_poisoning",
    "check_lockfile",
    "check_npmrc",
    "check_hsts",
    "check_csp",
    "check_session_cookie",
    "check_error_surface",
    "audit_perimeter",
    "format_audit",
]

SEVERITY_LOW = "LOW"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_HIGH = "HIGH"
SEVERITY_CRITICAL = "CRITICAL"
SEVERITIES = (SEVERITY_LOW, SEVERITY_MEDIUM, SEVERITY_HIGH, SEVERITY_CRITICAL)

# Application-layer areas the perimeter cannot verify (reported as unverified).
UNVERIFIED_AREAS = (
    ("Authorization & Object-Level Access Control", "A01:2025"),
    ("Authentication & Session Lifecycle", "A07:2025"),
    ("Injection & Business Logic Processing", "A05 / A06:2025"),
    ("Internal Security Logging & Alerting", "A09:2025"),
)

# Lead area -> OWASP Top 10:2025 category (perimeter leads only).
PERIMETER_LEAD_MAP = {
    "exposed_artifacts": "A01 / A02:2025",
    "cors": "A01 / A02:2025",
    "web_cache_poisoning": "A01 / A02:2025",
    "supply_chain": "A03 / A08:2025",
    "transport": "A04 / A05:2025",
    "crawler_boundary": "A06 / A07:2025",
    "session_cookie": "A06 / A07:2025",
    "error_surface": "A09 / A10:2025",
}

_CACHE_BUSTER_RE = re.compile(r"^[0-9a-f]{16}$")
_HIT_RE = re.compile(r"^(cf-cache-status:\s*HIT|x-cache:\s*Hit|age:\s*[1-9])", re.IGNORECASE)
_MISS_RE = re.compile(
    r"^(cf-cache-status:\s*MISS(\s|$)|x-cache:\s*Miss(\s|$))", re.IGNORECASE
)
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_REF_RE = re.compile(r"^ref: refs/")
_ENV_LINE_RE = re.compile(r"^[A-Z][A-Z0-9_]+=")
_NPMRC_RE = re.compile(
    r"^(registry|@[a-z0-9_-]+:registry|//[^:]+:_authToken|npmScopes:|"
    r"npmRegistries:|npmAuthToken:|nodeLinker:)"
)
_STACK_TRACE_PATTERNS = (
    "java.sql.SQLException",
    "PrismaClientKnownRequestError",
    "Traceback",
    "at Object.<anonymous>",
    "/var/task/",
    "node_modules/",
)


@dataclass(frozen=True)
class Finding:
    """One perimeter audit finding."""

    check: str
    severity: str
    lead: str
    detail: str
    evidence: str = ""

    @property
    def owasp(self) -> str:
        """The OWASP Top 10:2025 category for this lead."""
        return PERIMETER_LEAD_MAP.get(self.lead, "—")


def validate_cache_buster(value: str) -> bool:
    """Validate a cache-buster entropy string: 16 lowercase hex chars."""
    return bool(value) and bool(_CACHE_BUSTER_RE.match(value))


def cache_isolation_proven(
    hit_headers: Sequence[str],
    miss_headers: Sequence[str],
) -> bool:
    """Prove query-key cache isolation: a HIT on the A key and a MISS on B.

    Returns True only when the A-key headers show a cache HIT and the B-key
    headers show a MISS (and no HIT), matching the skill's fail-closed gate.
    """
    hit_seen = any(_HIT_RE.match(h) for h in hit_headers)
    miss_seen = any(_MISS_RE.match(h) for h in miss_headers)
    miss_has_hit = any(_HIT_RE.match(h) for h in miss_headers)
    return hit_seen and miss_seen and not miss_has_hit


def check_git_head(status: int, body: str) -> bool:
    """``/.git/HEAD`` exposure: 200 and first line is a ref or 40-hex SHA."""
    if status != 200:
        return False
    first = body.splitlines()[0] if body.splitlines() else ""
    return bool(_REF_RE.match(first) or _SHA_RE.match(first))


def check_git_config(status: int, body: str) -> bool:
    """``/.git/config`` exposure: 200 and body has ``[core]`` or ``[remote "``."""
    if status != 200:
        return False
    return "[core]" in body or '[remote "' in body


def check_docker_compose(status: int, body: str) -> bool:
    """``/docker-compose.yml`` exposure: 200 and a top-level ``services:`` block."""
    if status != 200:
        return False
    return "services:" in body


def check_env_artifact(status: int, body: str) -> bool:
    """Env-artifact exposure: 200, env-style lines, not an HTML document."""
    if status != 200:
        return False
    if "<!DOCTYPE" in body or "<html" in body.lower():
        return False
    lines = [ln for ln in body.splitlines() if ln.strip()]
    if not lines:
        return False
    return any(_ENV_LINE_RE.match(ln) for ln in lines)


def check_cors_reflection(
    allow_origin: str,
    allow_credentials: bool,
    probe_origin: str,
) -> str:
    """Classify CORS arbitrary-origin reflection.

    Returns ``"CRITICAL"`` when the arbitrary origin is reflected with
    credentials, ``"HIGH"`` when reflected without credentials, else
    ``"OK"``.
    """
    if allow_origin == probe_origin:
        return SEVERITY_CRITICAL if allow_credentials else SEVERITY_HIGH
    return "OK"


def check_cache_poisoning(
    probe_headers: Sequence[str],
    probe_body: str,
    clean_headers: Sequence[str],
    clean_body: str,
    injected_host: str,
) -> str:
    """Classify unkeyed header web-cache poisoning.

    MEDIUM on first-request reflection alone; escalate to HIGH only when the
    clean follow-up is served from cache (HIT/Age>0) and replays the injected
    host reflection.
    """
    reflected_probe = injected_host in probe_body or any(
        injected_host in h for h in probe_headers
    )
    if not reflected_probe:
        return "OK"
    clean_served_from_cache = any(_HIT_RE.match(h) for h in clean_headers)
    clean_reflects = injected_host in clean_body or any(
        injected_host in h for h in clean_headers
    )
    if clean_served_from_cache and clean_reflects:
        return SEVERITY_HIGH
    return SEVERITY_MEDIUM


def check_lockfile(status: int) -> bool:
    """Lockfile exposure: anything other than 404/403 is exposed."""
    return status not in (403, 404)


def check_npmrc(status: int, body: str) -> bool:
    """``/.npmrc`` exposure: 200, registry/token lines, not HTML."""
    if status != 200:
        return False
    if "<!DOCTYPE" in body or "<html" in body.lower():
        return False
    return any(_NPMRC_RE.match(ln) for ln in body.splitlines())


def check_hsts(headers: Mapping[str, str]) -> Tuple[bool, str]:
    """HSTS posture: ``Strict-Transport-Security`` present with a ``max-age``.

    Returns ``(ok, detail)``.
    """
    value = headers.get("Strict-Transport-Security", "") or headers.get(
        "strict-transport-security", ""
    )
    if not value:
        return False, "missing Strict-Transport-Security"
    if "max-age" not in value.lower():
        return False, "Strict-Transport-Security without max-age"
    return True, "HSTS present with max-age"


def check_csp(csp: str) -> Tuple[bool, List[str]]:
    """CSP evaluation: required directives present; flag unsafe-eval/unsafe-inline.

    Returns ``(ok, issues)`` where ``issues`` lists the flagged problems.
    """
    issues: List[str] = []
    if not csp:
        return False, ["missing Content-Security-Policy"]
    lowered = csp.lower()
    for directive in ("default-src", "script-src", "object-src", "base-uri", "frame-ancestors"):
        if directive not in lowered:
            issues.append(f"missing {directive}")
    if "'unsafe-eval'" in lowered:
        issues.append("script-src 'unsafe-eval' present")
    if "'unsafe-inline'" in lowered and "'strict-dynamic'" not in lowered:
        issues.append("script-src 'unsafe-inline' without 'strict-dynamic'")
    if "object-src 'none'" not in lowered:
        issues.append("object-src is not 'none'")
    return (not issues), issues


def check_session_cookie(set_cookie: str) -> Tuple[bool, List[str]]:
    """Session cookie hardening: ``HttpOnly`` and ``Secure`` on session cookies.

    Returns ``(ok, issues)``.
    """
    issues: List[str] = []
    if not set_cookie:
        return False, ["empty Set-Cookie"]
    lowered = set_cookie.lower()
    if "httponly" not in lowered:
        issues.append("missing HttpOnly")
    if "secure" not in lowered:
        issues.append("missing Secure")
    return (not issues), issues


def check_error_surface(status: int, body: str) -> bool:
    """Error-surface leak: a 4xx/5xx body containing a stack-trace pattern."""
    if not (400 <= status < 600):
        return False
    return any(pat in body for pat in _STACK_TRACE_PATTERNS)


def audit_perimeter(
    responses: Mapping[str, Mapping],
) -> List[Finding]:
    """Run the deterministic perimeter checks over captured responses.

    ``responses`` maps a probe key to a mapping with ``status``, optional
    ``headers`` (dict), and ``body``. Returns a list of findings (empty when a
    check passes).
    """
    findings: List[Finding] = []

    def add(check, severity, lead, detail, evidence=""):
        findings.append(Finding(check, severity, lead, detail, evidence))

    # Exposed artifacts.
    for path, key in (
        ("/.git/HEAD", "git_head"),
        ("/.git/config", "git_config"),
        ("/docker-compose.yml", "docker_compose"),
    ):
        resp = responses.get(key)
        if resp and _artifact_exposed(key, resp):
            add(
                f"exposed artifact {path}",
                SEVERITY_HIGH,
                "exposed_artifacts",
                f"{path} is readable (HTTP {resp['status']})",
            )
    for key, resp in responses.items():
        if key == "env" and check_env_artifact(resp.get("status", 0), resp.get("body", "")):
            add(
                "exposed env artifact",
                SEVERITY_HIGH,
                "exposed_artifacts",
                "environment configuration path is readable",
            )

    # CORS.
    cors = responses.get("cors")
    if cors:
        sev = check_cors_reflection(
            cors.get("allow_origin", ""),
            bool(cors.get("allow_credentials")),
            cors.get("probe_origin", ""),
        )
        if sev != "OK":
            add("CORS arbitrary-origin reflection", sev, "cors",
                "Access-Control-Allow-Origin reflects the probe origin")

    # Web cache poisoning.
    poison = responses.get("cache_poisoning")
    if poison:
        sev = check_cache_poisoning(
            poison.get("probe_headers", []),
            poison.get("probe_body", ""),
            poison.get("clean_headers", []),
            poison.get("clean_body", ""),
            poison.get("injected_host", ""),
        )
        if sev != "OK":
            add("unkeyed header web-cache poisoning", sev, "web_cache_poisoning",
                f"injected host reflected; cache replay={sev == SEVERITY_HIGH}")

    # Supply chain.
    for key, resp in responses.items():
        if key == "lockfile" and check_lockfile(resp.get("status", 200)):
            add("lockfile exposure", SEVERITY_MEDIUM, "supply_chain",
                "lockfile is publicly readable (not 404/403)")
        if key == "npmrc" and check_npmrc(resp.get("status", 0), resp.get("body", "")):
            add("registry config exposure", SEVERITY_HIGH, "supply_chain",
                ".npmrc / .yarnrc.yml exposes registry/token lines")

    # Transport & policy.
    hsts_resp = responses.get("hsts")
    if hsts_resp:
        ok, detail = check_hsts(hsts_resp.get("headers", {}))
        if not ok:
            add("HSTS posture", SEVERITY_MEDIUM, "transport", detail)
    csp_resp = responses.get("csp")
    if csp_resp:
        ok, issues = check_csp(csp_resp.get("csp", ""))
        if not ok:
            add("CSP evaluation", SEVERITY_MEDIUM, "transport",
                "; ".join(issues) if issues else "CSP missing/incomplete")

    # Session cookies.
    for key, resp in responses.items():
        if key == "session_cookie":
            ok, issues = check_session_cookie(resp.get("set_cookie", ""))
            if not ok:
                add("session cookie hardening", SEVERITY_HIGH, "session_cookie",
                    "; ".join(issues))

    # Error surface.
    for key, resp in responses.items():
        if key == "error_surface" and check_error_surface(
            resp.get("status", 0), resp.get("body", "")
        ):
            add("stack-trace leak on error", SEVERITY_MEDIUM, "error_surface",
                "error response leaks a stack trace")

    return findings


def _artifact_exposed(key: str, resp: Mapping) -> bool:
    status = resp.get("status", 0)
    body = resp.get("body", "")
    if key == "git_head":
        return check_git_head(status, body)
    if key == "git_config":
        return check_git_config(status, body)
    if key == "docker_compose":
        return check_docker_compose(status, body)
    return False


def format_audit(findings: Sequence[Finding]) -> str:
    """Render the perimeter audit report."""
    order = {SEVERITY_CRITICAL: 0, SEVERITY_HIGH: 1, SEVERITY_MEDIUM: 2, SEVERITY_LOW: 3}
    ranked = sorted(
        findings, key=lambda f: (order.get(f.severity, 9), f.check)
    )
    lines = ["# Web Perimeter Security Audit", ""]
    counts: Dict[str, int] = {}
    for f in ranked:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    if counts:
        summary = " | ".join(f"{s}: {counts[s]}" for s in SEVERITIES if s in counts)
        lines.append(f"## Summary\n{summary}\n")
    else:
        lines.append("## Summary\nNo perimeter findings.\n")
    lines.append("## Findings")
    if ranked:
        lines.append("")
        for f in ranked:
            lines.append(
                f"- [{f.severity}] {f.check} ({f.owasp}) — {f.detail}"
            )
    else:
        lines.append("\n(none)")
    lines.append("\n## Unverified by Perimeter Probing")
    lines.append(
        "Passing this checklist does not establish full OWASP Top 10:2025 "
        "compliance. These application-layer areas require separate code review "
        "and authenticated testing:"
    )
    for area, owasp in UNVERIFIED_AREAS:
        lines.append(f"- {area} ({owasp})")
    return "\n".join(lines)
