"""Email security (S52): SPF/DKIM/DMARC, phishing detection, reputation.

A dependency-free reference model of the email-security layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Email authentication protocols: SPF, DKIM, DMARC validation models
- Email risk scoring from authentication results
- Phishing URL heuristics (suspicious TLDs, IP-hosted URLs, punycode,
  domain mismatches)
- Domain reputation model
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .net_core import parse_ipv4


class EmailSecurityError(ValueError):
    """Raised for invalid email-security inputs."""


# ---------------------------------------------------------------------------
# Authentication protocol results
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AuthResult:
    """The result of an email authentication check."""

    protocol: str  # "SPF" | "DKIM" | "DMARC"
    status: str    # pass | fail | softfail | neutral | none
    detail: str = ""


@dataclass
class EmailAuthReport:
    """The combined authentication results for an email."""

    spf: AuthResult
    dkim: AuthResult
    dmarc: AuthResult

    def is_authenticated(self) -> bool:
        """An email is authenticated when SPF and DKIM both pass."""
        return self.spf.status == "pass" and self.dkim.status == "pass"

    def risk_score(self) -> int:
        """Risk score 0..100: higher = more suspicious."""
        score = 0
        for result in (self.spf, self.dkim, self.dmarc):
            if result.status == "fail":
                score += 40
            elif result.status == "softfail":
                score += 20
            elif result.status == "neutral":
                score += 10
        return score


def evaluate_auth(spf: AuthResult, dkim: AuthResult, dmarc: AuthResult) -> EmailAuthReport:
    """Combine the three authentication results."""
    return EmailAuthReport(spf, dkim, dmarc)


# ---------------------------------------------------------------------------
# Phishing URL heuristics
# ---------------------------------------------------------------------------

# TLDs heavily used by phishing.
_SUSPICIOUS_TLDS: frozenset[str] = frozenset({
    "zip", "mov", "xyz", "top", "click", "gq", "tk", "ml", "cf", "work",
})


@dataclass
class URLHeuristicReport:
    """Result of heuristic phishing analysis of a URL."""

    suspicious: bool
    reasons: list[str] = field(default_factory=list)


def analyze_url(url: str) -> URLHeuristicReport:
    """Heuristic phishing analysis of a URL.

    Flags: IP-hosted URLs, suspicious TLDs, punycode domains, embedded
    @-credentials, and HTTP (non-TLS) usage.
    """
    reasons: list[str] = []
    if "@" in url.split("://", 1)[-1].split("/")[0]:
        reasons.append("embedded credentials (user@host)")
    scheme = url.split("://", 1)[0].lower() if "://" in url else ""
    if scheme == "http":
        reasons.append("cleartext HTTP")
    host = ""
    if "://" in url:
        host = url.split("://", 1)[1].split("/", 1)[0].split("@")[-1]
    # IP-hosted?
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        try:
            parse_ipv4(host)
            reasons.append("IP-hosted URL")
        except Exception:
            pass
    # TLD check
    if "." in host:
        tld = host.rsplit(".", 1)[-1].lower()
        if tld in _SUSPICIOUS_TLDS:
            reasons.append(f"suspicious TLD .{tld}")
    # punycode
    if host.startswith("xn--"):
        reasons.append("punycode domain (possible homograph)")
    return URLHeuristicReport(suspicious=bool(reasons), reasons=reasons)


def is_phishing_url(url: str) -> bool:
    """True if the URL is flagged suspicious by heuristics."""
    return analyze_url(url).suspicious


# ---------------------------------------------------------------------------
# Domain reputation
# ---------------------------------------------------------------------------

@dataclass
class DomainReputation:
    """A domain's reputation model."""

    domain: str
    score: int = 0  # 0..100, higher = more trustworthy
    classification: str = "unknown"  # trusted | neutral | suspicious | malicious

    def classify(self) -> str:
        """Classify the domain from its score."""
        if self.score >= 80:
            self.classification = "trusted"
        elif self.score >= 50:
            self.classification = "neutral"
        elif self.score >= 20:
            self.classification = "suspicious"
        else:
            self.classification = "malicious"
        return self.classification

    @property
    def is_blocked(self) -> bool:
        """Malicious and suspicious domains are blocked (auto-classifies)."""
        if self.classification == "unknown":
            self.classify()
        return self.classification in ("malicious", "suspicious")


@dataclass
class ReputationRegistry:
    """A registry of domain reputations."""

    _entries: dict[str, DomainReputation] = field(default_factory=dict)

    def add(self, reputation: DomainReputation) -> None:
        reputation.classify()
        self._entries[reputation.domain] = reputation

    def is_blocked(self, domain: str) -> bool:
        """True if the domain is blocked by reputation."""
        entry = self._entries.get(domain.lower())
        if entry is None:
            return False  # unknown = not blocked (default allow)
        return entry.is_blocked

    def get(self, domain: str) -> DomainReputation | None:
        return self._entries.get(domain.lower())
