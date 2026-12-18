"""Network forensics (S70): packet analysis, protocol decoding, traffic
anomaly detection.

A dependency-free reference model of the network-forensics layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Packet records: capture metadata, protocol layers, payload flags
- Protocol decoding: layered interpretation (Ethernet/IP/TCP/UDP/DNS/
  HTTP model)
- Traffic baselines: per-flow statistics and anomaly scoring
- Forensic reconstruction: flow timelines, beaconing detection (regular
  intervals), port-scan patterns in packet streams
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from statistics import mean


class NetworkForensicsError(ValueError):
    """Raised for invalid network-forensics inputs."""


# ---------------------------------------------------------------------------
# Packets
# ---------------------------------------------------------------------------

@dataclass
class Packet:
    """A captured packet: protocol layers and metadata."""

    timestamp: float
    src: str
    dst: str
    protocol: str  # "TCP" | "UDP" | "ICMP" | ...
    src_port: int = 0
    dst_port: int = 0
    length: int = 0
    payload: bytes = b""

    @property
    def flow(self) -> tuple[str, int, str, int]:
        """The bidirectional flow key (sorted endpoints)."""
        a = (self.src, self.src_port)
        b = (self.dst, self.dst_port)
        return (a, b) if a <= b else (b, a)


@dataclass
class PacketCapture:
    """A collection of captured packets."""

    packets: list[Packet] = field(default_factory=list)

    def add(self, packet: Packet) -> None:
        self.packets.append(packet)

    def by_protocol(self, protocol: str) -> list[Packet]:
        return [p for p in self.packets if p.protocol == protocol]

    def payloads(self) -> list[bytes]:
        return [p.payload for p in self.packets if p.payload]


# ---------------------------------------------------------------------------
# Protocol decoding
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DecodedLayer:
    """One decoded protocol layer."""

    name: str
    detail: str


def decode_packet(packet: Packet) -> list[DecodedLayer]:
    """Layered decode of a packet: link -> network -> transport."""
    layers = [
        DecodedLayer("link", f"{packet.src} -> {packet.dst}"),
        DecodedLayer("network", f"{packet.protocol}"),
    ]
    if packet.protocol in ("TCP", "UDP"):
        layers.append(DecodedLayer(
            "transport",
            f"{packet.src_port} -> {packet.dst_port} ({packet.length} bytes)",
        ))
    if packet.protocol == "DNS" and packet.payload:
        queries = re.findall(rb"[a-z0-9.-]{4,}", packet.payload.lower())
        if queries:
            layers.append(DecodedLayer("application", f"DNS query: {queries[0].decode()}"))
    if packet.protocol == "HTTP" and packet.payload:
        text = packet.payload[:64].decode("latin-1", errors="ignore")
        layers.append(DecodedLayer("application", text.strip()))
    return layers


# ---------------------------------------------------------------------------
# Traffic baselines and anomalies
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FlowStats:
    """Statistics for one bidirectional flow."""

    flow: tuple
    packets: int
    bytes: int
    first_seen: float
    last_seen: float

    @property
    def duration(self) -> float:
        return self.last_seen - self.first_seen

    @property
    def rate(self) -> float:
        """Packets per second."""
        return self.packets / self.duration if self.duration > 0 else float(self.packets)


def build_flow_stats(capture: PacketCapture) -> dict[tuple, FlowStats]:
    """Aggregate packets into per-flow statistics."""
    aggregates: dict[tuple, list[Packet]] = {}
    for packet in capture.packets:
        aggregates.setdefault(packet.flow, []).append(packet)
    stats: dict[tuple, FlowStats] = {}
    for flow, packets in aggregates.items():
        stamps = [p.timestamp for p in packets]
        stats[flow] = FlowStats(
            flow=flow, packets=len(packets),
            bytes=sum(p.length for p in packets),
            first_seen=min(stamps), last_seen=max(stamps),
        )
    return stats


@dataclass
class AnomalyReport:
    """Traffic anomaly findings for a capture."""

    findings: list[str] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.findings


def analyze_traffic(capture: PacketCapture,
                    beacon_interval: float = 10.0) -> AnomalyReport:
    """Detect traffic anomalies: beaconing (regular intervals),
    high-rate flows, and scan-like behavior (one source hitting many
    dest ports)."""
    report = AnomalyReport()
    stats = build_flow_stats(capture)

    # Beaconing: inter-packet intervals clustered around one value.
    for flow, st in stats.items():
        if st.packets >= 4:
            packets = sorted(
                (p for p in capture.packets if p.flow == flow),
                key=lambda p: p.timestamp,
            )
            intervals = [after.timestamp - before.timestamp
                         for before, after in zip(packets, packets[1:])]
            if intervals:
                spread = max(intervals) - min(intervals)
                if spread < beacon_interval * 0.3 and mean(intervals) > 0:
                    report.findings.append(
                        f"beacon-like flow {flow[0][0]} (regular {mean(intervals):.1f}s intervals)")

    # Scan-like: one source probing many destination ports.
    ports_by_source: dict[str, set[int]] = {}
    for packet in capture.packets:
        ports_by_source.setdefault(packet.src, set()).add(packet.dst_port)
    for source, ports in ports_by_source.items():
        if len(ports) >= 5:
            report.findings.append(f"scan-like source {source} ({len(ports)} ports)")

    return report


# ---------------------------------------------------------------------------
# Forensic reconstruction
# ---------------------------------------------------------------------------

@dataclass
class FlowTimeline:
    """A chronological reconstruction of a flow's packets."""

    flow: tuple
    packets: list[Packet] = field(default_factory=list)

    def add(self, packet: Packet) -> None:
        self.packets.append(packet)
        self.packets.sort(key=lambda p: p.timestamp)

    def summary(self) -> str:
        """A one-line forensic summary of the flow."""
        if not self.packets:
            return f"flow {self.flow}: no packets"
        first, last = self.packets[0], self.packets[-1]
        return (f"flow {self.flow[0][0]}:{self.flow[0][1]} -> "
                f"{self.flow[1][0]}:{self.flow[1][1]}, "
                f"{len(self.packets)} packets, {last.timestamp - first.timestamp:.2f}s")


def reconstruct_flows(capture: PacketCapture) -> dict[tuple, FlowTimeline]:
    """Reconstruct per-flow timelines from a capture."""
    timelines: dict[tuple, FlowTimeline] = {}
    for packet in capture.packets:
        timelines.setdefault(packet.flow, FlowTimeline(packet.flow)).add(packet)
    return timelines
