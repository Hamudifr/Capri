"""Threat intelligence and indicators of compromise (S48).

A dependency-free reference model of the threat-intelligence layer, encoded
as tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Indicator of Compromise (IOC) model: hash, IP, domain, URL, email, mutex
- IOC matching against values (exact, CIDR, suffix, substring)
- Threat feeds: add, merge, dedupe
- Malware classification (family, behaviors, severity)
- CVSS-style base score from a vector (simplified, real math)
- YARA-like pattern rules over content
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field

from .net_core import cidr_contains, parse_ipv4


class ThreatIntelError(ValueError):
    """Raised for invalid threat-intel inputs."""


# ---------------------------------------------------------------------------
# Indicators of Compromise
# ---------------------------------------------------------------------------

IOC_TYPES: frozenset[str] = frozenset({
    "sha256", "md5", "ip", "domain", "url", "email", "mutex", "file_name",
})


@dataclass(frozen=True)
class Indicator:
    """An indicator of compromise with a confidence and source."""

    type: str
    value: str
    confidence: str = "medium"  # low | medium | high
    source: str = ""

    def __post_init__(self) -> None:
        if self.type not in IOC_TYPES:
            raise ThreatIntelError(f"unknown IOC type: {self.type!r}")
        if not self.value:
            raise ThreatIntelError("IOC value must not be empty")


def _matches(indicator: Indicator, value: str) -> bool:
    """True if the indicator matches the given value by type."""
    if indicator.type == "sha256":
        return value.lower() == indicator.value.lower()
    if indicator.type == "md5":
        return value.lower() == indicator.value.lower()
    if indicator.type == "ip":
        try:
            return cidr_contains(parse_ipv4(value), f"{indicator.value}/32")
        except Exception:
            return False
    if indicator.type == "domain":
        return value.lower() == indicator.value.lower() or value.lower().endswith(
            "." + indicator.value.lower()
        )
    if indicator.type == "url":
        return indicator.value.lower() in value.lower()
    if indicator.type == "email":
        return value.lower() == indicator.value.lower()
    if indicator.type == "mutex":
        return value == indicator.value
    if indicator.type == "file_name":
        return indicator.value.lower() in value.lower()
    return False


def matches_indicators(indicators: list[Indicator], value: str) -> list[Indicator]:
    """All indicators that match the given value."""
    return [ind for ind in indicators if _matches(ind, value)]


# ---------------------------------------------------------------------------
# Threat feeds
# ---------------------------------------------------------------------------

@dataclass
class ThreatFeed:
    """A deduped set of indicators."""

    name: str
    indicators: dict[tuple[str, str], Indicator] = field(default_factory=dict)

    def add(self, indicator: Indicator) -> bool:
        """Add an indicator; returns True if it was new."""
        key = (indicator.type, indicator.value.lower())
        if key in self.indicators:
            return False
        self.indicators[key] = indicator
        return True

    def merge(self, other: ThreatFeed) -> int:
        """Merge another feed into this one; returns the count newly added."""
        added = 0
        for indicator in other.indicators.values():
            if self.add(indicator):
                added += 1
        return added

    def check(self, value: str) -> list[Indicator]:
        """All indicators in the feed matching a value."""
        return matches_indicators(list(self.indicators.values()), value)

    def count(self) -> int:
        return len(self.indicators)


# ---------------------------------------------------------------------------
# Malware classification
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MalwareProfile:
    """A malware classification: family, behaviors, severity."""

    family: str
    behaviors: frozenset[str]
    severity: str = "medium"  # low | medium | high | critical


MALWARE_BEHAVIORS: frozenset[str] = frozenset({
    "ransomware", "stealer", "botnet", "backdoor", "trojan", "worm",
    "spyware", "rootkit", "cryptominer", "dropper", "loader",
})


def classify_malware(family: str, behaviors: list[str], severity: str = "medium") -> MalwareProfile:
    """Build a malware profile, validating behavior names."""
    unknown = [b for b in behaviors if b not in MALWARE_BEHAVIORS]
    if unknown:
        raise ThreatIntelError(f"unknown malware behaviors: {unknown}")
    if severity not in ("low", "medium", "high", "critical"):
        raise ThreatIntelError(f"unknown severity: {severity!r}")
    return MalwareProfile(family, frozenset(behaviors), severity)


# ---------------------------------------------------------------------------
# CVSS-style base scoring
# ---------------------------------------------------------------------------

# Simplified CVSS 3.1 base metrics (real math, rounded to 1 decimal).
_CVSS_WEIGHTS: dict[str, float] = {
    "attack_vector_network": 0.85, "attack_vector_adjacent": 0.62,
    "attack_vector_local": 0.55, "attack_vector_physical": 0.20,
    "attack_complexity_low": 0.77, "attack_complexity_high": 0.44,
    "privs_required_none": 0.85, "privs_required_low": 0.62,
    "privs_required_high": 0.27,
    "user_interaction_none": 0.85, "user_interaction_required": 0.62,
    "scope_unchanged": 1.0, "scope_changed": 1.08,
    "conf_high": 1.0, "conf_low": 0.56, "conf_none": 0.0,
    "integ_high": 1.0, "integ_low": 0.56, "integ_none": 0.0,
    "avail_high": 1.0, "avail_low": 0.56, "avail_none": 0.0,
}


def cvss_base_score(vector: dict[str, str]) -> float:
    """Compute a CVSS 3.1-style base score from a metric vector.

    ``vector`` maps metric names to values (e.g.
    ``{"attack_vector": "network", "confidentiality": "high", ...}``).
    Uses the standard CVSS 3.1 formula: impact sub-score (6.42 for
    unchanged scope), exploitability, and scope-modified impact.
    """
    keys = {
        "attack_vector": "attack_vector_", "attack_complexity": "attack_complexity_",
        "privileges_required": "privs_required_", "user_interaction": "user_interaction_",
        "scope": "scope_", "confidentiality": "conf_",
        "integrity": "integ_", "availability": "avail_",
    }
    values: dict[str, float] = {}
    for metric, value in vector.items():
        if metric not in keys:
            raise ThreatIntelError(f"unknown CVSS metric: {metric!r}")
        prefix = keys[metric]
        full_key = prefix + value
        if full_key not in _CVSS_WEIGHTS:
            raise ThreatIntelError(f"invalid CVSS value: {metric}={value!r}")
        values[metric] = _CVSS_WEIGHTS[full_key]
    required = set(keys)
    if set(values) != required:
        raise ThreatIntelError(f"CVSS vector must contain: {sorted(required)}")

    # Impact sub-score (ISC)
    isc = 1.0 - (
        (1.0 - values["confidentiality"])
        * (1.0 - values["integrity"])
        * (1.0 - values["availability"])
    )
    if isc <= 0:
        return 0.0
    scope_changed = values["scope"] > 1.0
    if scope_changed:
        impact = 7.52 * (isc - 0.029) - 3.25 * (isc - 0.02) ** 15
    else:
        impact = 6.42 * isc
    # Exploitability
    exploitability = (
        8.22 * values["attack_vector"] * values["attack_complexity"]
        * values["privileges_required"] * values["user_interaction"]
    )
    if scope_changed:
        score = min(1.08 * (impact + exploitability), 10.0)
    else:
        score = min(impact + exploitability, 10.0)
    # CVSS roundup: round to nearest 0.1, always rounding up at the second
    # decimal (ceil to 1 decimal).
    return math.ceil(score * 10 - 1e-9) / 10


def cvss_rating(score: float) -> str:
    """The qualitative rating for a CVSS score."""
    if score == 0.0:
        return "none"
    if score < 4.0:
        return "low"
    if score < 7.0:
        return "medium"
    if score < 9.0:
        return "high"
    return "critical"


# ---------------------------------------------------------------------------
# YARA-like pattern rules
# ---------------------------------------------------------------------------

@dataclass
class PatternRule:
    """A YARA-like rule: name + a list of (regex, description) patterns."""

    name: str
    patterns: list[tuple[re.Pattern[str], str]] = field(default_factory=list)

    def add_pattern(self, pattern: str, description: str = "") -> None:
        self.patterns.append((re.compile(pattern, re.IGNORECASE), description))

    def match(self, content: bytes | str) -> list[str]:
        """Return descriptions of all patterns that match the content."""
        if isinstance(content, bytes):
            content = content.decode("utf-8", errors="replace")
        return [desc for regex, desc in self.patterns if regex.search(content)]


def scan_with_rules(rules: list[PatternRule], content: bytes | str) -> dict[str, list[str]]:
    """Scan content with multiple rules; returns rule -> matched descriptions."""
    results: dict[str, list[str]] = {}
    for rule in rules:
        hits = rule.match(content)
        if hits:
            results[rule.name] = hits
    return results


def file_hash(path: str) -> str:
    """SHA-256 of a file's contents (for IOC hash matching)."""
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
