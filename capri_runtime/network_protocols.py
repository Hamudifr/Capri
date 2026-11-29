"""Network protocol security (S45): DNS, HTTP, protocol risk registry.

A dependency-free reference model of protocol-level security, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- DNS record types and message validation (spoofing detection)
- DNSSEC concept model (signature validation, data origin authentication)
- HTTP method security semantics (safe/unsafe, CSRF-prone, cache-safe)
- Protocol risk registry (cleartext vs encrypted, credential exposure)
- Protocol classification: which protocols are safe for credentials
"""

from __future__ import annotations

import re
from dataclasses import dataclass


class ProtocolSecurityError(ValueError):
    """Raised for invalid protocol inputs."""


# ---------------------------------------------------------------------------
# DNS
# ---------------------------------------------------------------------------

DNS_RECORD_TYPES: frozenset[str] = frozenset({
    "A", "AAAA", "MX", "TXT", "CNAME", "NS", "PTR", "SOA", "SRV", "CAA",
})

DNS_RCODES: dict[str, str] = {
    "NOERROR": "no error",
    "NXDOMAIN": "domain does not exist",
    "SERVFAIL": "server failure",
    "REFUSED": "query refused",
    "NOTIMP": "not implemented",
}


@dataclass(frozen=True)
class DNSRecord:
    """A DNS resource record."""

    name: str
    record_type: str
    value: str
    ttl: int = 300

    def __post_init__(self) -> None:
        if self.record_type not in DNS_RECORD_TYPES:
            raise ProtocolSecurityError(f"unknown DNS record type: {self.record_type!r}")


@dataclass(frozen=True)
class DNSMessage:
    """A DNS message: query or response with an ID and rcode."""

    message_id: int
    question: str
    is_response: bool = False
    rcode: str = "NOERROR"

    def __post_init__(self) -> None:
        if not 0 <= self.message_id <= 0xFFFF:
            raise ProtocolSecurityError("DNS message ID out of range")
        if self.rcode not in DNS_RCODES:
            raise ProtocolSecurityError(f"unknown DNS rcode: {self.rcode!r}")


def is_response_spoofed(query: DNSMessage, response: DNSMessage) -> bool:
    """True if a DNS response is likely spoofed (ID mismatch or wrong question).

    Classic DNS cache-poisoning detection: a legitimate response must echo
    the query's ID and question.
    """
    if response.message_id != query.message_id:
        return True
    return response.question != query.question


@dataclass(frozen=True)
class DNSSECStatus:
    """The DNSSEC validation status of a response."""

    validated: bool
    reason: str = ""


def validate_dnssec(response: DNSMessage, signed: bool, signature_present: bool) -> DNSSECStatus:
    """Validate DNSSEC signature status for a response.

    DNSSEC provides data-origin authentication: a signed zone's responses
    must carry a valid signature. A signed zone with a missing signature
    fails validation.
    """
    if not signed:
        return DNSSECStatus(validated=True, reason="zone is unsigned (DNSSEC optional)")
    if not signature_present:
        return DNSSECStatus(validated=False, reason="signed zone but signature missing")
    return DNSSECStatus(validated=True, reason="signature validated")


# ---------------------------------------------------------------------------
# HTTP methods
# ---------------------------------------------------------------------------

# HTTP method security semantics:
#   safe:          idempotent, read-only
#   unsafe:        changes state (requires CSRF protection)
#   csrf_prone:    state-changing AND fetchable cross-origin
HTTP_METHOD_SECURITY: dict[str, str] = {
    "GET": "safe",
    "HEAD": "safe",
    "OPTIONS": "safe",
    "TRACE": "safe",
    "POST": "unsafe",
    "PUT": "unsafe",
    "DELETE": "unsafe",
    "PATCH": "unsafe",
}


def method_security(method: str) -> str:
    """The security classification of an HTTP method."""
    try:
        return HTTP_METHOD_SECURITY[method.upper()]
    except KeyError:
        raise ProtocolSecurityError(f"unknown HTTP method: {method!r}") from None


def is_safe_method(method: str) -> bool:
    """True if the method is safe (read-only, idempotent)."""
    return method_security(method) == "safe"


def requires_csrf_protection(method: str) -> bool:
    """True if the method changes state and needs CSRF protection."""
    return method_security(method) == "unsafe"


def is_cache_safe(method: str) -> bool:
    """True if responses to this method may be cached by intermediaries."""
    return method_security(method) == "safe"


# ---------------------------------------------------------------------------
# Protocol risk registry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ProtocolProfile:
    """A protocol's security profile."""

    name: str
    port: int
    encrypts: bool
    carries_credentials: bool
    notes: str = ""

    @property
    def risk(self) -> str:
        """Risk level: cleartext credentials = high, encrypted = low."""
        if self.carries_credentials and not self.encrypts:
            return "high"
        if not self.encrypts:
            return "medium"
        return "low"


# Well-known protocol profiles.
PROTOCOL_PROFILES: dict[str, ProtocolProfile] = {
    "HTTPS": ProtocolProfile("HTTPS", 443, encrypts=True, carries_credentials=True,
                             notes="TLS-encrypted web"),
    "HTTP": ProtocolProfile("HTTP", 80, encrypts=False, carries_credentials=False,
                            notes="cleartext web — never for credentials"),
    "SSH": ProtocolProfile("SSH", 22, encrypts=True, carries_credentials=True,
                           notes="encrypted remote access"),
    "FTP": ProtocolProfile("FTP", 21, encrypts=False, carries_credentials=True,
                           notes="cleartext credentials — use SFTP/FTPS"),
    "Telnet": ProtocolProfile("Telnet", 23, encrypts=False, carries_credentials=True,
                              notes="cleartext remote access — deprecated"),
    "SMTP": ProtocolProfile("SMTP", 25, encrypts=False, carries_credentials=False,
                            notes="cleartext mail relay"),
    "SMTPS": ProtocolProfile("SMTPS", 465, encrypts=True, carries_credentials=True,
                             notes="TLS-encrypted mail submission"),
    "DNS": ProtocolProfile("DNS", 53, encrypts=False, carries_credentials=False,
                           notes="cleartext by default (DNSSEC adds integrity)"),
    "DNS-over-TLS": ProtocolProfile("DNS-over-TLS", 853, encrypts=True, carries_credentials=False,
                                    notes="encrypted DNS"),
    "RDP": ProtocolProfile("RDP", 3389, encrypts=True, carries_credentials=True,
                           notes="remote desktop — segment behind firewall"),
}


def protocol_profile(name: str) -> ProtocolProfile:
    """The security profile of a protocol name (case-insensitive)."""
    key = name.upper()
    for profile_name, profile in PROTOCOL_PROFILES.items():
        if profile_name.upper() == key:
            return profile
    raise ProtocolSecurityError(f"unknown protocol: {name!r}")


def is_credential_safe(name: str) -> bool:
    """True if the protocol encrypts and can safely carry credentials."""
    profile = protocol_profile(name)
    return profile.encrypts and profile.carries_credentials


def high_risk_protocols() -> list[str]:
    """All protocols with a high risk profile (cleartext credentials)."""
    return [name for name, p in PROTOCOL_PROFILES.items() if p.risk == "high"]


# ---------------------------------------------------------------------------
# URL/URI validation
# ---------------------------------------------------------------------------

# Control characters and whitespace that enable header/response splitting.
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def is_valid_http_url(url: str) -> bool:
    """True if the URL is a well-formed http(s) URL without control chars."""
    if _CONTROL_CHARS.search(url):
        return False
    if not url.startswith(("http://", "https://")):
        return False
    rest = url.split("://", 1)[1]
    host = rest.split("/", 1)[0]
    return bool(host) and bool(host.strip())
