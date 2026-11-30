"""Secure web gateway (S121): URL categorization, policy-based
filtering, content inspection, and malicious-URL detection.

A dependency-free reference model of the SWG/URL-filtering layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- URL model: URLs with domain and path
- URL categorization: category assignment from domain patterns
- Category policy: allow/deny/block rules per category
- URL filtering: policy enforcement against categorized URLs
- Malicious-URL detection: pattern-based detection (phishing,
  malware, typosquatting)
- Content inspection: response-content checks (signature-based)
- Gateway verdicts: final allow/deny decisions with reasons
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = [
    "WebGatewayError",
    "URL",
    "URLCategory",
    "UrlCategorizer",
    "CategoryPolicy",
    "UrlFilter",
    "FilterVerdict",
    "MaliciousUrlVerdict",
    "detect_malicious_url",
    "ContentInspector",
    "InspectionVerdict",
    "Gateway",
]


class WebGatewayError(Exception):
    """Raised on invalid web-gateway inputs."""


@dataclass
class URL:
    """A URL to filter."""

    raw: str

    def __post_init__(self) -> None:
        if not re.match(r"^https?://", self.raw):
            raise WebGatewayError(f"not an http(s) URL: {self.raw}")

    @property
    def domain(self) -> str:
        rest = self.raw.split("://", 1)[1]
        return rest.split("/", 1)[0].split("?", 1)[0]

    @property
    def path(self) -> str:
        rest = self.raw.split("://", 1)[1]
        if "/" in rest:
            return rest.split("/", 1)[1]
        return ""


@dataclass
class URLCategory:
    """A URL category."""

    name: str
    domains: frozenset[str] = frozenset()
    patterns: list[str] = field(default_factory=list)


@dataclass
class UrlCategorizer:
    """Categorizes URLs against category definitions."""

    categories: dict[str, URLCategory] = field(
        default_factory=dict)

    def add_category(self, category: URLCategory) -> None:
        self.categories[category.name] = category

    def categorize(self, url: URL) -> str:
        domain = url.domain
        for name, category in self.categories.items():
            if domain in category.domains:
                return name
            for pattern in category.patterns:
                if re.search(pattern, domain, re.I):
                    return name
        return "uncategorized"


@dataclass
class CategoryPolicy:
    """A per-category filter policy."""

    name: str
    action: str = "allow"      # allow, deny, block
    block_message: str = ""

    def __post_init__(self) -> None:
        if self.action not in ("allow", "deny", "block"):
            raise WebGatewayError(f"unknown action: {self.action}")


@dataclass
class FilterVerdict:
    """Result of a URL-filter decision."""

    allowed: bool
    category: str
    reason: str


@dataclass
class UrlFilter:
    """A URL filter applying category policies."""

    policies: dict[str, CategoryPolicy] = field(default_factory=dict)
    categorizer: UrlCategorizer | None = None

    def add_policy(self, policy: CategoryPolicy) -> None:
        self.policies[policy.name] = policy

    def check(self, url: URL) -> FilterVerdict:
        if self.categorizer is None:
            return FilterVerdict(True, "uncategorized", "no-categorizer")
        category = self.categorizer.categorize(url)
        policy = self.policies.get(category)
        if policy is None:
            return FilterVerdict(True, category, "no-policy-allow")
        if policy.action == "allow":
            return FilterVerdict(True, category, "policy-allow")
        return FilterVerdict(False, category,
                             policy.block_message or f"policy-{policy.action}")


_MALICIOUS_PATTERNS = [
    (re.compile(r"phishing|login-verify|secure-update", re.I),
     "phishing-keywords"),
    (re.compile(r"malware|trojan|exploit", re.I), "malware-keywords"),
    (re.compile(r"[a-z0-9-]+\.(top|xyz|tk|ml|ga)\b", re.I),
     "risky-tld"),
    (re.compile(r"(?:^|[-./])(paypal|apple|google|microsoft)[-.]",
                re.I), "typosquatting"),
    (re.compile(r"@"), "url-userinfo"),
]


@dataclass
class MaliciousUrlVerdict:
    """Result of malicious-URL detection."""

    malicious: bool
    reasons: list[str] = field(default_factory=list)


def detect_malicious_url(url: URL) -> MaliciousUrlVerdict:
    """Detect malicious-URL characteristics by pattern."""
    reasons: list[str] = []
    for pattern, label in _MALICIOUS_PATTERNS:
        if pattern.search(url.raw):
            reasons.append(label)
    return MaliciousUrlVerdict(bool(reasons), reasons)


@dataclass
class InspectionVerdict:
    """Result of content inspection."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class ContentInspector:
    """Inspects response content against signatures."""

    signatures: dict[str, str] = field(default_factory=dict)

    def add_signature(self, name: str, signature: str) -> None:
        self.signatures[name] = signature

    def inspect(self, content: str) -> InspectionVerdict:
        reasons: list[str] = []
        for name, signature in self.signatures.items():
            if signature in content:
                reasons.append(name)
        return InspectionVerdict(not reasons, reasons)


@dataclass
class Gateway:
    """A secure web gateway combining filter and inspection."""

    filter: UrlFilter = field(default_factory=UrlFilter)
    inspector: ContentInspector = field(default_factory=ContentInspector)

    def check(self, url: URL, content: str = "") -> FilterVerdict:
        """Full gateway check: filter + malicious detection +
        content inspection."""
        verdict = self.filter.check(url)
        if not verdict.allowed:
            return verdict
        malicious = detect_malicious_url(url)
        if malicious.malicious:
            return FilterVerdict(False, verdict.category,
                                 "malicious:" + ",".join(
                                     malicious.reasons))
        if content:
            inspection = self.inspector.inspect(content)
            if not inspection.safe:
                return FilterVerdict(False, verdict.category,
                                     "content:" + ",".join(
                                         inspection.reasons))
        return verdict
