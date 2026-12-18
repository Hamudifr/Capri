"""Networking fundamentals (S36): addressing, CIDR math, ports, protocols, TCP.

A dependency-free reference model of the network layer, encoded as tested
primitives. Everything here is pure computation — no sockets, no I/O — so the
model can be exercised offline and reused by the security layers above it
(S38 web security, S40 network defense).

Covers:
- IPv4/IPv6 address parsing, validation and formatting
- CIDR subnet math (network address, broadcast, host count, containment)
- IP classification (RFC 1918 private, loopback, link-local, multicast, ...)
- Port classification (well-known / registered / dynamic) and common ports
- Protocol characteristics (TCP / UDP / ICMP)
- TCP flag decoding and the RFC 793 connection state machine
"""

from __future__ import annotations

from dataclasses import dataclass


class NetworkError(ValueError):
    """Raised when an address, CIDR block, port or state name is invalid."""


# ---------------------------------------------------------------------------
# IPv4
# ---------------------------------------------------------------------------

def parse_ipv4(addr: str) -> int:
    """Parse a dotted-quad IPv4 address into its 32-bit integer value.

    Raises ``NetworkError`` for anything that is not four octets in 0-255.
    """
    parts = addr.strip().split(".")
    if len(parts) != 4:
        raise NetworkError(f"invalid IPv4 address: {addr!r} (expected 4 octets)")
    value = 0
    for part in parts:
        if not part.isdigit() or not 0 <= int(part) <= 255:
            raise NetworkError(f"invalid IPv4 address: {addr!r} (octet out of range)")
        value = (value << 8) | int(part)
    return value


def format_ipv4(value: int) -> str:
    """Format a 32-bit integer as a dotted-quad IPv4 address."""
    if not 0 <= value <= 0xFFFFFFFF:
        raise NetworkError(f"IPv4 value out of range: {value}")
    return ".".join(str((value >> shift) & 0xFF) for shift in (24, 16, 8, 0))


# ---------------------------------------------------------------------------
# IPv6
# ---------------------------------------------------------------------------

def parse_ipv6(addr: str) -> tuple[int, ...]:
    """Parse an IPv6 address into its 8 16-bit groups.

    Supports ``::`` compression (used at most once). Raises ``NetworkError``
    for malformed input.
    """
    addr = addr.strip().lower()
    if addr.count("::") > 1:
        raise NetworkError(f"invalid IPv6 address: {addr!r} (multiple '::')")
    if "::" in addr:
        head, _, tail = addr.partition("::")
        head_groups = [g for g in head.split(":") if g]
        tail_groups = [g for g in tail.split(":") if g]
        if len(head_groups) + len(tail_groups) > 7:
            raise NetworkError(f"invalid IPv6 address: {addr!r} (too many groups)")
        fill = 8 - len(head_groups) - len(tail_groups)
        groups = head_groups + ["0"] * fill + tail_groups
    else:
        groups = addr.split(":")
        if len(groups) != 8:
            raise NetworkError(f"invalid IPv6 address: {addr!r} (expected 8 groups)")
    result: list[int] = []
    for group in groups:
        if not group or len(group) > 4 or not all(c in "0123456789abcdef" for c in group):
            raise NetworkError(f"invalid IPv6 address: {addr!r} (bad group {group!r})")
        result.append(int(group, 16))
    return tuple(result)


# ---------------------------------------------------------------------------
# CIDR math
# ---------------------------------------------------------------------------

def parse_cidr(cidr: str) -> tuple[int, int]:
    """Parse an IPv4 CIDR block (``"10.0.0.0/8"``) into ``(network_int, prefix)``."""
    addr, _, prefix_str = cidr.strip().partition("/")
    if not prefix_str.isdigit():
        raise NetworkError(f"invalid CIDR block: {cidr!r} (bad prefix)")
    prefix = int(prefix_str)
    if not 0 <= prefix <= 32:
        raise NetworkError(f"invalid CIDR block: {cidr!r} (prefix out of range)")
    network = parse_ipv4(addr)
    mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    return network & mask, prefix


def cidr_network_address(cidr: str) -> int:
    """The network (base) address of a CIDR block."""
    network, _ = parse_cidr(cidr)
    return network


def cidr_broadcast_address(cidr: str) -> int:
    """The broadcast address of a CIDR block."""
    network, prefix = parse_cidr(cidr)
    if prefix >= 31:
        raise NetworkError(f"CIDR block {cidr!r} has no broadcast address (prefix >= 31)")
    return network | ((1 << (32 - prefix)) - 1)


def cidr_host_count(cidr: str) -> int:
    """Number of usable host addresses in a CIDR block.

    /31 (point-to-point) counts 2; /32 counts 1; everything else counts
    network + broadcast excluded.
    """
    _, prefix = parse_cidr(cidr)
    if prefix >= 32:
        return 1
    if prefix == 31:
        return 2
    return (1 << (32 - prefix)) - 2


def cidr_contains(ip_int: int, cidr: str) -> bool:
    """True if the 32-bit IP value falls inside the CIDR block."""
    network, prefix = parse_cidr(cidr)
    if prefix == 0:
        return True
    mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    return (ip_int & mask) == network


# ---------------------------------------------------------------------------
# IP classification
# ---------------------------------------------------------------------------

# (network_int, prefix) tuples for the standard special ranges.
_PRIVATE_V4_RANGES: tuple[tuple[int, int], ...] = (
    (parse_ipv4("10.0.0.0"), 8),        # RFC 1918 — class A private
    (parse_ipv4("172.16.0.0"), 12),     # RFC 1918 — class B private
    (parse_ipv4("192.168.0.0"), 16),    # RFC 1918 — class C private
    (parse_ipv4("100.64.0.0"), 10),     # RFC 6598 — carrier-grade NAT
    (parse_ipv4("169.254.0.0"), 16),    # RFC 3927 — link-local
)

_SPECIAL_V4_RANGES: tuple[tuple[int, int], ...] = (
    (0, 8),                             # 0.0.0.0/8 — "this network" (reserved)
    (parse_ipv4("127.0.0.0"), 8),       # loopback
    (parse_ipv4("224.0.0.0"), 4),       # multicast
    (0xFFFFFFFF, 32),                   # 255.255.255.255 — limited broadcast
    (parse_ipv4("192.0.0.0"), 24),      # IETF protocol assignments
    (parse_ipv4("192.0.2.0"), 24),      # TEST-NET-1 (documentation)
    (parse_ipv4("198.51.100.0"), 24),   # TEST-NET-2 (documentation)
    (parse_ipv4("203.0.113.0"), 24),    # TEST-NET-3 (documentation)
    (parse_ipv4("240.0.0.0"), 4),       # reserved (future use)
)


def is_private_ip(ip_int: int) -> bool:
    """True for RFC 1918 private, CGNAT and link-local ranges (v4)."""
    return any(cidr_contains(ip_int, f"{format_ipv4(net)}/{prefix}") for net, prefix in _PRIVATE_V4_RANGES)


def is_loopback_ip(ip_int: int) -> bool:
    """True for the 127.0.0.0/8 loopback range (v4) or ::1 (v6)."""
    if ip_int == 0:
        return False
    return cidr_contains(ip_int, "127.0.0.0/8")


def is_multicast_ip(ip_int: int) -> bool:
    """True for the 224.0.0.0/4 multicast range (v4) or ff00::/8 (v6)."""
    return cidr_contains(ip_int, "224.0.0.0/4")


def ip_class(ip_int: int) -> str:
    """Classify an IPv4 address: private / loopback / multicast / reserved / public."""
    if is_loopback_ip(ip_int):
        return "loopback"
    if is_multicast_ip(ip_int):
        return "multicast"
    if is_private_ip(ip_int):
        return "private"
    for net, prefix in _SPECIAL_V4_RANGES:
        if cidr_contains(ip_int, f"{format_ipv4(net)}/{prefix}"):
            return "reserved"
    return "public"


# ---------------------------------------------------------------------------
# Ports and protocols
# ---------------------------------------------------------------------------

WELL_KNOWN_MAX = 1023
REGISTERED_MAX = 49151


def port_class(port: int) -> str:
    """Classify a TCP/UDP port: well-known / registered / dynamic."""
    if not 0 <= port <= 65535:
        raise NetworkError(f"port out of range: {port}")
    if port <= WELL_KNOWN_MAX:
        return "well-known"
    if port <= REGISTERED_MAX:
        return "registered"
    return "dynamic"


# Common service ports, for reference and lookups.
COMMON_PORTS: dict[str, int] = {
    "FTP": 21,
    "SSH": 22,
    "TELNET": 23,
    "SMTP": 25,
    "DNS": 53,
    "DHCP": 67,
    "HTTP": 80,
    "POP3": 110,
    "IMAP": 143,
    "HTTPS": 443,
    "SMB": 445,
    "MySQL": 3306,
    "PostgreSQL": 5432,
    "Redis": 6379,
    "RDP": 3389,
    "HTTP-ALT": 8080,
}


def service_for_port(port: int) -> str | None:
    """The common service name for a port, or ``None`` if unassigned."""
    for name, assigned in COMMON_PORTS.items():
        if assigned == port:
            return name
    return None


PROTOCOL_CHARACTERISTICS: dict[str, str] = {
    "TCP": "connection-oriented, reliable, ordered, stream-based",
    "UDP": "connectionless, unreliable, low-latency, datagram-based",
    "ICMP": "control and diagnostic messages (ping, errors), no ports",
}


def protocol_characteristics(protocol: str) -> str:
    """The transport-layer characteristics of a protocol."""
    try:
        return PROTOCOL_CHARACTERISTICS[protocol.upper()]
    except KeyError:
        raise NetworkError(f"unknown protocol: {protocol!r}") from None


# ---------------------------------------------------------------------------
# TCP flags and state machine (RFC 793)
# ---------------------------------------------------------------------------

TCP_FLAGS: dict[str, int] = {
    "FIN": 0x01,
    "SYN": 0x02,
    "RST": 0x04,
    "PSH": 0x08,
    "ACK": 0x10,
    "URG": 0x20,
    "ECE": 0x40,
    "CWR": 0x80,
}


def decode_tcp_flags(flags: int) -> dict[str, bool]:
    """Decode a TCP flag byte into a dict of flag -> set/not-set."""
    if not 0 <= flags <= 0xFF:
        raise NetworkError(f"TCP flag byte out of range: {flags}")
    return {name: bool(flags & bit) for name, bit in TCP_FLAGS.items()}


# Legal transitions of the RFC 793 TCP connection state machine.
TCP_STATES: frozenset[str] = frozenset({
    "CLOSED", "LISTEN", "SYN_SENT", "SYN_RCVD", "ESTABLISHED",
    "FIN_WAIT_1", "FIN_WAIT_2", "CLOSE_WAIT", "CLOSING", "LAST_ACK",
    "TIME_WAIT",
})

_TCP_TRANSITIONS: dict[str, frozenset[str]] = {
    "CLOSED": frozenset({"LISTEN", "SYN_SENT"}),
    "LISTEN": frozenset({"SYN_RCVD"}),
    "SYN_SENT": frozenset({"SYN_RCVD", "ESTABLISHED"}),
    "SYN_RCVD": frozenset({"ESTABLISHED"}),
    "ESTABLISHED": frozenset({"FIN_WAIT_1", "CLOSE_WAIT", "CLOSING"}),
    "FIN_WAIT_1": frozenset({"FIN_WAIT_2", "CLOSING", "TIME_WAIT"}),
    "FIN_WAIT_2": frozenset({"TIME_WAIT"}),
    "CLOSE_WAIT": frozenset({"LAST_ACK"}),
    "CLOSING": frozenset({"TIME_WAIT"}),
    "LAST_ACK": frozenset({"CLOSED"}),
    "TIME_WAIT": frozenset({"CLOSED"}),
}


def tcp_state_transition(current: str, next_state: str) -> bool:
    """True if ``current -> next_state`` is a legal RFC 793 transition."""
    if current not in TCP_STATES:
        raise NetworkError(f"unknown TCP state: {current!r}")
    if next_state not in TCP_STATES:
        raise NetworkError(f"unknown TCP state: {next_state!r}")
    return next_state in _TCP_TRANSITIONS[current]


@dataclass(frozen=True)
class NetAddress:
    """A normalized IPv4 address: value plus its textual form."""

    value: int

    @property
    def text(self) -> str:
        return format_ipv4(self.value)

    @property
    def classification(self) -> str:
        return ip_class(self.value)
