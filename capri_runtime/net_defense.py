"""Network defense fundamentals (S40): firewall, SSRF guard, port-scan detection.

A dependency-free reference model of the network-defense layer, encoded as
tested primitives. Pure computation over IP/port values (stdlib only) so it
can be trained against offline and reused by the security layers above it.

Covers:
- Stateless firewall rule evaluation (ordered rules, implicit deny-all)
- SSRF guard: block requests to private/loopback/link-local/metadata ranges
- Port-scan detection via attempt thresholds per host
- Network segmentation: zones with explicit allowed-peer policies
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .net_core import (
    cidr_contains,
    ip_class,
    is_loopback_ip,
    is_multicast_ip,
    parse_ipv4,
)


class DefenseError(ValueError):
    """Raised for invalid defense configurations or inputs."""


# Cloud metadata endpoints — always blocked (SSRF -> cloud credentials).
_METADATA_ADDRESSES: frozenset[int] = frozenset({
    parse_ipv4("169.254.169.254"),   # AWS / Azure / GCP IMDS
    parse_ipv4("100.100.100.200"),   # Alibaba Cloud metadata
    parse_ipv4("169.254.170.2"),     # ECS task metadata
})


# ---------------------------------------------------------------------------
# Firewall
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FirewallRule:
    """A stateless firewall rule: action + match conditions.

    A condition of ``None`` matches anything. Rules are evaluated in order;
    the first match decides the verdict (default: deny).
    """

    action: str  # "allow" | "deny"
    source_cidr: str | None = None
    dest_cidr: str | None = None
    port: int | None = None
    description: str = ""

    def __post_init__(self) -> None:
        if self.action not in ("allow", "deny"):
            raise DefenseError(f"unknown firewall action: {self.action!r}")
        if self.port is not None and not 0 <= self.port <= 65535:
            raise DefenseError(f"port out of range: {self.port}")

    def matches(self, src_ip: int, dst_ip: int, port: int) -> bool:
        """True if the packet matches this rule's conditions."""
        if self.source_cidr is not None and not cidr_contains(src_ip, self.source_cidr):
            return False
        if self.dest_cidr is not None and not cidr_contains(dst_ip, self.dest_cidr):
            return False
        if self.port is not None and port != self.port:
            return False
        return True


@dataclass
class FirewallVerdict:
    """The outcome of a firewall evaluation."""

    allowed: bool
    rule_index: int  # index of the matched rule, or -1 for implicit deny
    rule_description: str


class StatelessFirewall:
    """An ordered stateless firewall with an implicit deny-all at the end."""

    def __init__(self, rules: list[FirewallRule] | None = None) -> None:
        self.rules: list[FirewallRule] = list(rules or [])

    def add_rule(self, rule: FirewallRule) -> None:
        self.rules.append(rule)

    def evaluate(self, src_ip: int, dst_ip: int, port: int) -> FirewallVerdict:
        """Evaluate a packet against the rule set (first match wins)."""
        for index, rule in enumerate(self.rules):
            if rule.matches(src_ip, dst_ip, port):
                return FirewallVerdict(
                    allowed=rule.action == "allow",
                    rule_index=index,
                    rule_description=rule.description or f"rule {index}",
                )
        return FirewallVerdict(
            allowed=False,
            rule_index=-1,
            rule_description="implicit deny-all",
        )


# ---------------------------------------------------------------------------
# SSRF guard
# ---------------------------------------------------------------------------

@dataclass
class SSRFReport:
    """Result of an SSRF safety check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_ssrf_target(ip_int: int) -> SSRFReport:
    """Check whether an IP target is safe to fetch server-side.

    Blocks: loopback, private/RFC1918, link-local, multicast, the special
    reserved ranges, and cloud metadata endpoints. Public IPs are allowed.
    """
    reasons: list[str] = []
    if ip_int in _METADATA_ADDRESSES:
        reasons.append("cloud metadata endpoint")
    if is_loopback_ip(ip_int):
        reasons.append("loopback range")
    if ip_class(ip_int) == "private":
        reasons.append("private/RFC1918 range")
    if is_multicast_ip(ip_int):
        reasons.append("multicast range")
    if ip_class(ip_int) == "reserved":
        reasons.append("reserved range")
    return SSRFReport(safe=not reasons, reasons=reasons)


def is_ssrf_safe(ip_int: int) -> bool:
    """True if the IP target is safe for server-side fetching."""
    return check_ssrf_target(ip_int).safe


# ---------------------------------------------------------------------------
# Port-scan detection
# ---------------------------------------------------------------------------

@dataclass
class PortScanAlert:
    """A port-scan alert for a host."""

    host: str
    attempts: int
    threshold: int


@dataclass
class PortScanDetector:
    """Detects port scans by counting connection attempts per host.

    When a host exceeds ``threshold`` distinct attempted ports, it is
    flagged as scanning. This is the classic detection signature for
    reconnaissance (TCP SYN scan, connect scan).
    """

    threshold: int = 10
    _attempts: dict[str, set[int]] = field(default_factory=dict)

    def record_attempt(self, host: str, port: int) -> None:
        """Record a connection attempt to ``host:port``."""
        if not 0 <= port <= 65535:
            raise DefenseError(f"port out of range: {port}")
        self._attempts.setdefault(host, set()).add(port)

    def is_scanning(self, host: str) -> bool:
        """True if the host has attempted more ports than the threshold."""
        return len(self._attempts.get(host, ())) > self.threshold

    def alerts(self) -> list[PortScanAlert]:
        """All hosts currently flagged as scanning."""
        return [
            PortScanAlert(host, len(ports), self.threshold)
            for host, ports in self._attempts.items()
            if len(ports) > self.threshold
        ]

    def reset(self) -> None:
        """Clear all recorded attempts."""
        self._attempts.clear()


# ---------------------------------------------------------------------------
# Network segmentation
# ---------------------------------------------------------------------------

@dataclass
class SegmentationZone:
    """A network zone with an explicit list of allowed peer zones.

    Default policy: deny all (least privilege). Communication is only
    possible with zones listed in ``allowed_peers``.
    """

    name: str
    allowed_peers: frozenset[str] = frozenset()


@dataclass
class SegmentationPolicy:
    """A segmentation policy: zones and the rules between them."""

    zones: dict[str, SegmentationZone] = field(default_factory=dict)

    def add_zone(self, zone: SegmentationZone) -> None:
        if zone.name in self.zones:
            raise DefenseError(f"zone already exists: {zone.name!r}")
        self.zones[zone.name] = zone

    def can_communicate(self, source: str, destination: str) -> bool:
        """True if the source zone is allowed to talk to the destination zone."""
        if source not in self.zones:
            raise DefenseError(f"unknown zone: {source!r}")
        if destination not in self.zones:
            raise DefenseError(f"unknown zone: {destination!r}")
        return destination in self.zones[source].allowed_peers

    def violations(self) -> list[tuple[str, str]]:
        """All zone pairs that cannot communicate (deny-by-default gaps).

        Returns ordered pairs of distinct zones where the source does not
        permit the destination — the expected deny set.
        """
        names = list(self.zones)
        out: list[tuple[str, str]] = []
        for source in names:
            for destination in names:
                if source != destination and not self.can_communicate(source, destination):
                    out.append((source, destination))
        return out
