#!/usr/bin/env python3
"""Read-only HTTP response-header auditor for explicitly local web apps.

The target and every redirect must resolve syntactically to a loopback literal
or localhost. Proxies are disabled, TLS certificate validation stays enabled,
and the request uses HEAD so no response body is downloaded.
"""
from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
MAX_REDIRECTS = 3
DEFAULT_TIMEOUT = 3.0


class AuditError(ValueError):
    """The target or request falls outside the auditor's safe contract."""


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    message: str


@dataclass(frozen=True)
class AuditReport:
    requested_url: str
    final_url: str
    status_code: int
    headers: tuple[tuple[str, str], ...]
    findings: tuple[Finding, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "requested_url": self.requested_url,
            "final_url": self.final_url,
            "status_code": self.status_code,
            "headers": [list(item) for item in self.headers],
            "findings": [asdict(item) for item in self.findings],
        }


def validate_local_url(url: str) -> str:
    """Return URL unchanged or reject anything not explicitly loopback."""
    if not isinstance(url, str) or not url or len(url) > 2048:
        raise AuditError("URL must be a non-empty string of at most 2048 characters")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in url):
        raise AuditError("URL must not contain ASCII control characters")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise AuditError(f"Invalid URL: {exc}") from exc
    if parts.scheme.lower() not in {"http", "https"}:
        raise AuditError("Only http:// and https:// URLs are supported")
    if not parts.hostname or parts.hostname.lower() not in ALLOWED_HOSTS:
        raise AuditError("Target must use localhost, 127.0.0.1, or [::1]")
    if parts.username is not None or parts.password is not None:
        raise AuditError("URLs containing user information are not allowed")
    # urlsplit().port is None both when no port is supplied and when the
    # authority ends with an empty port delimiter (for example localhost:).
    # Reject the latter explicitly instead of silently using the scheme default.
    if parts.netloc.endswith(":"):
        raise AuditError("URL must not contain an empty port")
    if parts.fragment:
        raise AuditError("URL fragments are not accepted")
    if port is not None and not 1 <= port <= 65535:
        raise AuditError("Port must be between 1 and 65535")
    return url


def _create_loopback_connection(address, timeout=None, source_address=None):
    """Resolve and connect only to loopback IPs, pinning the checked addresses."""
    host, port = address
    try:
        resolved = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError:
        raise
    if not resolved:
        raise OSError("Target did not resolve to an address")

    # Reject the entire answer if any candidate is non-loopback. Connecting to
    # a numeric sockaddr below avoids a second hostname lookup at connect time.
    for _family, _socktype, _proto, _canonname, sockaddr in resolved:
        try:
            resolved_ip = ipaddress.ip_address(sockaddr[0].split("%", 1)[0])
        except ValueError as exc:
            raise AuditError("Target resolved to an invalid IP address") from exc
        if not resolved_ip.is_loopback:
            raise AuditError("Target hostname resolved outside loopback")

    errors = []
    for family, socktype, proto, _canonname, sockaddr in resolved:
        connection = socket.socket(family, socktype, proto)
        try:
            if isinstance(timeout, (int, float)) or timeout is None:
                connection.settimeout(timeout)
            if source_address is not None:
                connection.bind(source_address)
            connection.connect(sockaddr)
            peer = connection.getpeername()
            peer_ip = ipaddress.ip_address(peer[0].split("%", 1)[0])
            if not peer_ip.is_loopback:
                raise AuditError("Connected peer is outside loopback")
            return connection
        except AuditError:
            connection.close()
            raise
        except OSError as exc:
            connection.close()
            errors.append(exc)
    if errors:
        raise errors[-1]
    raise OSError("No loopback connection could be established")


class _LoopbackHTTPConnection(http.client.HTTPConnection):
    """HTTP connection that pins name resolution to verified loopback IPs."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _create_loopback_connection


class _LoopbackHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection with loopback pinning and normal TLS verification."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _create_loopback_connection


class _LoopbackHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_LoopbackHTTPConnection, req)


class _LoopbackHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_LoopbackHTTPSConnection, req, context=self._context)


class _LoopbackRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Allow at most MAX_REDIRECTS total redirects, all within loopback."""

    max_redirections = MAX_REDIRECTS
    max_repeats = MAX_REDIRECTS

    def __init__(self):
        self._redirect_count = 0
        super().__init__()

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # urllib's max_repeats is per destination URL, not a total chain cap.
        # A two-node loop can therefore exceed the intended request budget.
        # Enforce the total before accepting any redirect, including repeats.
        self._redirect_count += 1
        if self._redirect_count > MAX_REDIRECTS:
            raise urllib.error.HTTPError(
                newurl,
                code,
                f"Redirect limit exceeded ({MAX_REDIRECTS})",
                headers,
                fp,
            )
        try:
            validate_local_url(newurl)
        except AuditError as exc:
            raise urllib.error.HTTPError(
                newurl, code, f"Redirect blocked: {exc}", headers, fp
            ) from exc
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _build_opener() -> urllib.request.OpenerDirector:
    # Do not inherit HTTP(S)_PROXY environment variables for a localhost audit.
    # Default SSL context preserves normal certificate and hostname validation.
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        _LoopbackRedirectHandler(),
        _LoopbackHTTPHandler(),
        _LoopbackHTTPSHandler(context=ssl.create_default_context()),
    )


def _header_values(headers, name: str) -> list[str]:
    getter = getattr(headers, "get_all", None)
    if getter is not None:
        return list(getter(name, []))
    value = headers.get(name)
    return [] if value is None else [value]


def _cookie_findings(set_cookie_values: Iterable[str], scheme: str) -> list[Finding]:
    findings: list[Finding] = []
    for index, cookie in enumerate(set_cookie_values, start=1):
        attributes = {}
        for part in cookie.split(";")[1:]:
            key, separator, value = part.strip().partition("=")
            if key:
                attributes[key.lower()] = value.strip() if separator else None
        if scheme == "https" and "secure" not in attributes:
            findings.append(Finding("WARN", f"cookie_{index}_secure", f"Set-Cookie #{index} lacks Secure on HTTPS"))
        if "httponly" not in attributes:
            findings.append(Finding("WARN", f"cookie_{index}_httponly", f"Set-Cookie #{index} lacks HttpOnly; verify whether JavaScript access is required"))
        if "samesite" not in attributes:
            findings.append(Finding("WARN", f"cookie_{index}_samesite", f"Set-Cookie #{index} does not declare SameSite"))
        elif str(attributes["samesite"]).lower() == "none" and "secure" not in attributes:
            findings.append(Finding("WARN", f"cookie_{index}_samesite_secure", f"Set-Cookie #{index} uses SameSite=None without Secure"))
    return findings


def evaluate_headers(headers, scheme: str) -> tuple[Finding, ...]:
    """Evaluate common browser-facing headers; findings are prompts, not verdicts."""
    normalized = {key.lower(): value.strip() for key, value in headers.items()}
    findings: list[Finding] = []

    if "x-content-type-options" not in normalized or normalized["x-content-type-options"].lower() != "nosniff":
        findings.append(Finding("WARN", "content_type_nosniff", "Set X-Content-Type-Options: nosniff"))

    csp = normalized.get("content-security-policy", "")
    if not csp:
        findings.append(Finding("WARN", "content_security_policy", "No Content-Security-Policy header was observed; assess whether a browser-facing policy is appropriate"))
    else:
        directives = {part.strip().split(None, 1)[0].lower() for part in csp.split(";") if part.strip()}
        xfo = normalized.get("x-frame-options", "").lower()
        if "frame-ancestors" not in directives and xfo not in {"deny", "sameorigin"}:
            findings.append(Finding("WARN", "framing_protection", "Neither CSP frame-ancestors nor a recognized X-Frame-Options value was observed"))
    if not csp and normalized.get("x-frame-options", "").lower() not in {"deny", "sameorigin"}:
        findings.append(Finding("WARN", "framing_protection", "No CSP frame-ancestors or recognized X-Frame-Options value was observed"))

    if "referrer-policy" not in normalized:
        findings.append(Finding("INFO", "referrer_policy", "Consider setting an explicit Referrer-Policy"))
    if "permissions-policy" not in normalized:
        findings.append(Finding("INFO", "permissions_policy", "Consider an explicit Permissions-Policy appropriate to the app"))
    if scheme == "https":
        hsts = normalized.get("strict-transport-security", "")
        directives = {}
        for part in hsts.split(";"):
            key, separator, value = part.strip().partition("=")
            if key:
                directives[key.lower()] = value.strip() if separator else None
        try:
            max_age = int(directives.get("max-age", "0") or "0")
        except ValueError:
            max_age = 0
        if max_age <= 0:
            findings.append(Finding("WARN", "hsts", "HTTPS response lacks an effective HSTS max-age greater than zero"))

    findings.extend(_cookie_findings(_header_values(headers, "Set-Cookie"), scheme))
    if "server" in normalized:
        findings.append(Finding("INFO", "server_banner", "Server header is present; check whether it unnecessarily discloses product/version details"))
    if "x-powered-by" in normalized:
        findings.append(Finding("INFO", "powered_by", "X-Powered-By header is present; consider removing framework/version disclosure"))
    if not findings:
        findings.append(Finding("INFO", "baseline", "No issues were identified by this limited header checklist"))
    return tuple(findings)



def _redact_url_query(url: str) -> str:
    """Remove URL query values, fragments, and user information from reports."""
    try:
        parts = urlsplit(url)
        if not parts.query and not parts.fragment and "@" not in parts.netloc:
            return url
        # Drop user information as well as query/fragment data. Keep only the
        # host, path, and a neutral marker that a query was present.
        host = parts.netloc.rsplit("@", 1)[-1]
        query = "[REDACTED]" if parts.query else ""
        return urlunsplit((parts.scheme, host, parts.path, query, ""))
    except ValueError:
        # Report output must fail closed if a Location value is malformed.
        return "[REDACTED URL]"


def _redact_header_value(name: str, value: str) -> str:
    """Remove secrets from cookie and URL-bearing headers before reporting."""
    normalized_name = name.lower()
    if normalized_name == "set-cookie":
        cookie_pair, separator, attributes = value.partition(";")
        cookie_name, equals, _cookie_value = cookie_pair.strip().partition("=")
        if equals and cookie_name:
            redacted = f"{cookie_name}=[REDACTED]"
        else:
            redacted = "[REDACTED]"
        return redacted + (f";{attributes}" if separator else "")
    if normalized_name in {"location", "content-location"}:
        return _redact_url_query(value.strip())
    if normalized_name == "refresh":
        # Refresh syntax is delay; url=URI, optionally quoted. Sanitize only
        # the URI reference so the delay and surrounding syntax survive.
        pattern = re.compile(r"""(?i)(\burl\s*=\s*)(?:"([^"]*)"|'([^']*)'|([^;\s]*))""")
        def redact_refresh(match):
            if match.group(2) is not None:
                quote, uri = '"', match.group(2)
            elif match.group(3) is not None:
                quote, uri = "'", match.group(3)
            else:
                quote, uri = "", match.group(4)
            return match.group(1) + quote + _redact_url_query(uri.strip()) + quote
        return pattern.sub(redact_refresh, value)
    if normalized_name == "link":
        # RFC 8288 link-values carry URI references in angle brackets.
        # Sanitize each target while preserving relation/parameter syntax.
        if value.count("<") != value.count(">"):
            return "[REDACTED URL]"
        return re.sub(
            r"<([^<>]*)>",
            lambda match: "<" + _redact_url_query(match.group(1).strip()) + ">",
            value,
        )
    return value


def audit_url(url: str, timeout: float = DEFAULT_TIMEOUT) -> AuditReport:
    """Issue one bounded HEAD request and return observed headers plus findings."""
    validate_local_url(url)
    if not 0 < timeout <= 10:
        raise AuditError("Timeout must be greater than 0 and no more than 10 seconds")

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Capri-Local-Web-Audit/0.1", "Accept": "*/*"},
        method="HEAD",
    )
    opener = _build_opener()
    try:
        response = opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        # HTTP error statuses still carry useful response headers.
        response = exc
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError) as exc:
        raise AuditError(f"Request failed: {exc}") from exc

    try:
        status = int(response.status)
        final_url = response.geturl()
        validate_local_url(final_url)
        raw_headers = tuple(
            (str(k), _redact_header_value(str(k), str(v)))
            for k, v in response.headers.items()
        )
        scheme = urlsplit(final_url).scheme.lower()
        findings = evaluate_headers(response.headers, scheme)
    finally:
        response.close()

    return AuditReport(
        _redact_url_query(url),
        _redact_url_query(final_url),
        status,
        raw_headers,
        findings,
    )


def _format_text(report: AuditReport) -> str:
    lines = [f"CAPRI LOCAL WEB AUDIT | HTTP {report.status_code}", f"URL: {report.final_url}", "", "Findings:"]
    for item in report.findings:
        lines.append(f"[{item.severity}] {item.code}: {item.message}")
    lines.append("\nScope: loopback only; HEAD request; no response body downloaded; redirects remain loopback-only.")
    lines.append("This is a limited configuration check, not a vulnerability scan or security certification.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="local URL, e.g. http://127.0.0.1:8000/")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)
    try:
        report = audit_url(args.url, timeout=args.timeout)
    except AuditError as exc:
        print(f"Audit refused/failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), indent=2) if args.json else _format_text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
