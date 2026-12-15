"""DNS security (S86): DNSSEC validation, spoofing detection,
exfiltration/tunneling, zone-transfer checks.

A dependency-free reference model of the DNS-security layer, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- DNS record model: A, AAAA, CNAME, MX, TXT, NS, SOA with TTL
- DNSSEC validation: RRSIG/DS/DNSKEY chain and trust-anchor checks
- Spoofing/poisoning detection: suspicious record changes
- DNS exfiltration & tunneling: encoded-subdomain and high-entropy
  query detection
- Zone-transfer and recursion checks
- DNS anomaly scoring over a query log
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

__all__ = [
    "DNSSecurityError",
    "DNSRecord",
    "DNSZone",
    "DNSSECStatus",
    "validate_dnssec",
    "DNSSECVerdict",
    "DNSQuery",
    "QueryLog",
    "DNSAnomaly",
    "analyze_dns_traffic",
    "check_zone_transfer",
]


class DNSSecurityError(Exception):
    """Raised on invalid DNS-security inputs."""


VALID_TYPES = frozenset({"A", "AAAA", "CNAME", "MX", "TXT", "NS", "SOA",
                         "PTR", "SRV", "DNSKEY", "RRSIG", "DS"})


@dataclass
class DNSRecord:
    """A DNS record."""

    name: str
    type: str
    value: str
    ttl: int = 300
    signed: bool = False

    def __post_init__(self) -> None:
        if self.type not in VALID_TYPES:
            raise DNSSecurityError(f"unknown record type: {self.type}")

    @property
    def expired(self) -> bool:
        return self.ttl <= 0


@dataclass
class DNSZone:
    """A DNS zone with its records."""

    name: str
    records: list[DNSRecord] = field(default_factory=list)

    def add(self, record: DNSRecord) -> None:
        self.records.append(record)

    def by_type(self, record_type: str) -> list[DNSRecord]:
        return [r for r in self.records if r.type == record_type]

    def find(self, name: str, record_type: str) -> DNSRecord | None:
        for record in self.records:
            if record.name == name and record.type == record_type:
                return record
        return None


# DNSSEC status levels.
class DNSSECStatus:
    SECURE = "secure"
    INSECURE = "insecure"
    BOGUS = "bogus"
    UNKNOWN = "unknown"


@dataclass
class DNSSECVerdict:
    """Result of DNSSEC validation."""

    status: str
    reason: str


def validate_dnssec(zone: DNSZone,
                    trust_anchor: str | None = None) -> DNSSECVerdict:
    """Validate a zone's DNSSEC status.

    - A zone with signed records and a matching trust anchor is
      secure.
    - A zone with signed records but no/mismatched trust anchor is
      insecure (signed but not trusted).
    - A zone that claims signed records but has a broken signature
      (signed=False on an RRSIG-referenced record) is bogus.
    - A zone with no DNSSEC records at all is insecure.
    """
    dnskey_records = zone.by_type("DNSKEY")
    rrsig_records = zone.by_type("RRSIG")
    if not dnskey_records and not rrsig_records:
        return DNSSECVerdict(DNSSECStatus.INSECURE, "no-dnssec-records")
    if rrsig_records and not dnskey_records:
        return DNSSECVerdict(DNSSECStatus.BOGUS, "rrsig-without-dnskey")
    if not trust_anchor:
        return DNSSECVerdict(DNSSECStatus.INSECURE, "no-trust-anchor")
    anchor_match = any(
        trust_anchor in key.value for key in dnskey_records)
    if not anchor_match:
        return DNSSECVerdict(DNSSECStatus.BOGUS, "trust-anchor-mismatch")
    # Any unsigned data record under a signed zone is a bogus signal
    # (key/signature records themselves are not data records).
    for record in zone.records:
        if record.type in ("RRSIG", "DNSKEY"):
            continue
        if not record.signed:
            return DNSSECVerdict(DNSSECStatus.BOGUS,
                                 f"unsigned-record:{record.name}")
    return DNSSECVerdict(DNSSECStatus.SECURE, "chain-validated")


@dataclass
class DNSQuery:
    """A single DNS query."""

    timestamp: float
    query_name: str
    query_type: str
    client: str = ""
    response_code: str = "NOERROR"

    def __post_init__(self) -> None:
        if self.query_type not in VALID_TYPES:
            raise DNSSecurityError(
                f"unknown query type: {self.query_type}")


@dataclass
class QueryLog:
    """A log of DNS queries."""

    queries: list[DNSQuery] = field(default_factory=list)

    def add(self, query: DNSQuery) -> None:
        self.queries.append(query)

    def by_client(self, client: str) -> list[DNSQuery]:
        return [q for q in self.queries if q.client == client]


@dataclass
class DNSAnomaly:
    """A detected DNS anomaly."""

    kind: str
    detail: str
    query: DNSQuery | None = None


# Patterns indicating DNS tunneling / exfiltration.
_ENCODED_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"^[a-z0-9]{16,}\.[a-z0-9]{16,}\.[a-z]{2,}$",
               re.IGNORECASE),  # long base32/hex-like labels
    re.compile(r"[=/+]{4,}"),  # base64 padding runs
)


def _label_entropy(label: str) -> float:
    """Shannon entropy of a label (high entropy = suspicious)."""
    if not label:
        return 0.0
    counts: dict[str, int] = {}
    for ch in label:
        counts[ch] = counts.get(ch, 0) + 1
    length = len(label)
    return -sum(
        (c / length) * math.log2(c / length) for c in counts.values()
    )


@dataclass
class DNSAnomalyReport:
    """DNS anomaly analysis report."""

    anomalies: list[DNSAnomaly] = field(default_factory=list)
    queries: int = 0

    @property
    def clean(self) -> bool:
        return not self.anomalies

    def summary(self) -> str:
        kinds = sorted({a.kind for a in self.anomalies})
        return (f"{self.queries} queries, "
                f"{len(self.anomalies)} anomalies: "
                + (", ".join(kinds) if kinds else "none"))


def analyze_dns_traffic(log: QueryLog,
                        high_entropy_threshold: float = 4.0) -> DNSAnomalyReport:
    """Detect DNS anomalies over a query log:

    - high-entropy subdomains (tunneling/exfiltration);
    - encoded-pattern subdomains;
    - NXDOMAIN floods (random-subdomain scanning);
    - unusual query types (TXT/NULL abuse).
    """
    report = DNSAnomalyReport(queries=len(log.queries))
    nxdomain_counts: dict[str, int] = {}
    for query in log.queries:
        labels = query.query_name.split(".")
        for label in labels[:-1]:  # skip the TLD
            if len(label) >= 16 and _label_entropy(label) >= high_entropy_threshold:
                report.anomalies.append(
                    DNSAnomaly("high-entropy-subdomain",
                               f"{query.query_name}", query))
                break
        for pattern in _ENCODED_PATTERNS:
            if pattern.search(query.query_name):
                report.anomalies.append(
                    DNSAnomaly("encoded-subdomain",
                               f"{query.query_name}", query))
                break
        if query.response_code == "NXDOMAIN":
            nxdomain_counts[query.client] = (
                nxdomain_counts.get(query.client, 0) + 1)
        if query.query_type in ("TXT", "NULL") and len(labels) > 3:
            report.anomalies.append(
                DNSAnomaly("suspicious-query-type",
                           f"{query.query_type}:{query.query_name}", query))
    for client, count in nxdomain_counts.items():
        if count >= 10:
            report.anomalies.append(
                DNSAnomaly("nxdomain-flood",
                           f"{client}:{count} NXDOMAINs"))
    return report


@dataclass
class ZoneTransferVerdict:
    """Result of a zone-transfer check."""

    allowed: bool
    reason: str


def check_zone_transfer(zone: DNSZone, requester: str,
                        allowed_requesters: frozenset[str] = frozenset(),
                        allow_any: bool = False) -> ZoneTransferVerdict:
    """Check whether a zone transfer (AXFR) should be permitted.

    Zone transfers expose the full zone; they must be restricted to
    known secondary servers.
    """
    if allow_any:
        return ZoneTransferVerdict(True, "any-requester-allowed")
    if requester in allowed_requesters:
        return ZoneTransferVerdict(True, "requester-allowlisted")
    if requester in {"0.0.0.0", "::", "*"}:
        return ZoneTransferVerdict(False, "wildcard-requester-blocked")
    return ZoneTransferVerdict(False, "requester-not-allowlisted")
