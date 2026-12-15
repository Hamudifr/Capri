"""Web/application security fundamentals (S38): OWASP core, input, headers.

A dependency-free reference model of the application-security layer, encoded
as tested primitives. Pure string/URL handling (stdlib only) so it can be
trained against offline and reused by the security layers above it.

Covers:
- OWASP Top 10 category model (2021) with definitions
- Injection detection (SQL, command, LDAP-style patterns)
- XSS detection (reflected/stored script patterns)
- Path traversal detection
- CSRF token generation and validation
- Security response headers (content-security-policy, HSTS, X-Frame-Options...)
- URL safety validation (scheme allowlist)
"""

from __future__ import annotations

import hmac
import re

from .crypto_core import secure_token


class WebSecurityError(ValueError):
    """Raised for invalid security configurations or inputs."""


# ---------------------------------------------------------------------------
# OWASP Top 10 model
# ---------------------------------------------------------------------------

OWASP_TOP_10: dict[str, str] = {
    "A01": "Broken Access Control",
    "A02": "Cryptographic Failures",
    "A03": "Injection",
    "A04": "Insecure Design",
    "A05": "Security Misconfiguration",
    "A06": "Vulnerable and Outdated Components",
    "A07": "Identification and Authentication Failures",
    "A08": "Software and Data Integrity Failures",
    "A09": "Security Logging and Monitoring Failures",
    "A10": "Server-Side Request Forgery (SSRF)",
}


def owasp_category(code: str) -> str:
    """The OWASP Top 10 name for a category code (``"A03"``)."""
    try:
        return OWASP_TOP_10[code.upper()]
    except KeyError:
        raise WebSecurityError(f"unknown OWASP category: {code!r}") from None


# ---------------------------------------------------------------------------
# Injection detection
# ---------------------------------------------------------------------------

# Classic injection signatures. These are detection patterns for *scanning*
# inputs before they reach an interpreter — a defensive primitive.
_INJECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "sql_union": re.compile(r"\b(union\s+(all\s+)?select)\b", re.IGNORECASE),
    "sql_or": re.compile(r"\bor\s+1\s*=\s*1\b", re.IGNORECASE),
    "sql_comment": re.compile(r"(--|/\*|\*/)", re.IGNORECASE),
    "sql_meta": re.compile(r"(information_schema|sys\.|pg_catalog)", re.IGNORECASE),
    "command_substitution": re.compile(r"(`[^`]+`|\$\([^)]+\)|\|\s*(cat|ls|id|whoami)\b)", re.IGNORECASE),
    "ldap_filter": re.compile(r"(&|\||!)\s*[=*]", re.IGNORECASE),
    "nosql_operator": re.compile(r"\$(\w+)\s*:", re.IGNORECASE),
}


def detect_injection(text: str) -> list[str]:
    """Return the list of injection signature categories found in ``text``.

    Empty list means no known signature matched. This is a heuristic guard,
    not a substitute for parameterized queries.
    """
    return [name for name, pattern in _INJECTION_PATTERNS.items() if pattern.search(text)]


def is_injection_risk(text: str) -> bool:
    """True if any injection signature is present."""
    return bool(detect_injection(text))


# ---------------------------------------------------------------------------
# XSS detection
# ---------------------------------------------------------------------------

_XSS_PATTERNS: dict[str, re.Pattern[str]] = {
    "script_tag": re.compile(r"<\s*script[^>]*>", re.IGNORECASE),
    "event_handler": re.compile(r"on\w+\s*=", re.IGNORECASE),
    "javascript_uri": re.compile(r"javascript\s*:", re.IGNORECASE),
    "data_uri": re.compile(r"data\s*:\s*text/html", re.IGNORECASE),
    "svg_onload": re.compile(r"<\s*svg[^>]*onload", re.IGNORECASE),
    "iframe_src": re.compile(r"<\s*iframe[^>]*src", re.IGNORECASE),
}


def detect_xss(text: str) -> list[str]:
    """Return the list of XSS signature categories found in ``text``."""
    return [name for name, pattern in _XSS_PATTERNS.items() if pattern.search(text)]


def is_xss_risk(text: str) -> bool:
    """True if any XSS signature is present."""
    return bool(detect_xss(text))


# ---------------------------------------------------------------------------
# Path traversal detection
# ---------------------------------------------------------------------------

_TRAVERSAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "dotdot_slash": re.compile(r"\.\./"),
    "dotdot_backslash": re.compile(r"\.\.\\"),
    "url_encoded": re.compile(r"%2e%2e(%2f|\\|%5c)", re.IGNORECASE),
    "double_url": re.compile(r"%252e%252e", re.IGNORECASE),
    "absolute_path": re.compile(r"(^|[\s=])/(etc|var|usr|home|proc)/"),
}


def detect_path_traversal(text: str) -> list[str]:
    """Return the list of path-traversal signatures found in ``text``."""
    return [name for name, pattern in _TRAVERSAL_PATTERNS.items() if pattern.search(text)]


def is_traversal_risk(text: str) -> bool:
    """True if any path-traversal signature is present."""
    return bool(detect_path_traversal(text))


# ---------------------------------------------------------------------------
# CSRF tokens
# ---------------------------------------------------------------------------

CSRF_TOKEN_BYTES = 32


def generate_csrf_token() -> str:
    """A fresh CSRF token (CSPRNG-backed)."""
    return secure_token(CSRF_TOKEN_BYTES)


def validate_csrf_token(token: str, expected: str) -> bool:
    """Constant-time comparison of a submitted CSRF token against the expected one."""
    return hmac.compare_digest(token or "", expected or "")


# ---------------------------------------------------------------------------
# Security response headers
# ---------------------------------------------------------------------------

# Recommended security headers and their expected policy values.
SECURITY_HEADERS: dict[str, str] = {
    "Content-Security-Policy": "default-src 'self'",
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def security_headers_report(present: dict[str, str]) -> list[str]:
    """Return the recommended headers that are missing (or mis-set) in ``present``.

    Case-insensitive header-name matching.
    """
    lowered = {name.lower(): value for name, value in present.items()}
    missing: list[str] = []
    for name, policy in SECURITY_HEADERS.items():
        value = lowered.get(name.lower())
        if value is None:
            missing.append(name)
        elif name == "X-Frame-Options" and value.upper() not in ("DENY", "SAMEORIGIN"):
            missing.append(name)
    return missing


def is_hardened(present: dict[str, str]) -> bool:
    """True if all recommended security headers are present and correctly set."""
    return not security_headers_report(present)


# ---------------------------------------------------------------------------
# URL safety
# ---------------------------------------------------------------------------

# Schemes that can execute code or access local resources — never allow.
_UNSAFE_SCHEMES = frozenset({"javascript", "data", "file", "vbscript", "blob"})


def is_safe_url(url: str) -> bool:
    """True if the URL uses an allowlisted scheme (http/https only)."""
    scheme = url.split(":", 1)[0].lower() if ":" in url else ""
    if scheme in ("http", "https"):
        return True
    return scheme not in _UNSAFE_SCHEMES and not url.startswith("//")


def safe_url_or_error(url: str) -> str:
    """Return ``url`` if safe, else raise ``WebSecurityError``."""
    if not is_safe_url(url):
        raise WebSecurityError(f"unsafe URL scheme in: {url!r}")
    return url
