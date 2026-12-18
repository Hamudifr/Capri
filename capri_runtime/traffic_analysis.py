"""Network traffic analysis (S114): flow records, beaconing
detection, volume anomalies, and protocol anomaly detection.

A dependency-free reference model of the NTA/NDR layer, encoded as
tested primitives (stdlib only) so it can be trained against offline.

Covers:
- Flows: bidirectional flow records (endpoints, packets, bytes,
  duration, protocol)
- Flow aggregation: per-endpoint and per-service flow statistics
- Beaconing detection: regular-interval connections (C2 signaling)
- Volume anomalies: outbound/inbound volume spikes
- Protocol anomalies: unexpected protocol/port combinations
- Flow risk scoring and anomaly reporting
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

__all__ = [
    "TrafficAnalysisError",
    "Flow",
    "FlowLog",
    "BeaconingVerdict",
    "detect_beaconing",
    "VolumeAnomaly",
    "detect_volume_anomalies",
    "ProtocolAnomaly",
    "detect_protocol_anomalies",
    "FlowRiskAssessment",
    "score_flow_risk",
]


class TrafficAnalysisError(Exception):
    """Raised on invalid traffic-analysis inputs."""


@dataclass
class Flow:
    """A bidirectional network flow record."""

    src: str
    dst: str
    protocol: str = "tcp"
    src_port: int = 0
    dst_port: int = 0
    packets: int = 1
    bytes: int = 0
    start: float = 0.0
    duration: float = 1.0

    def __post_init__(self) -> None:
        if self.protocol not in ("tcp", "udp", "icmp"):
            raise TrafficAnalysisError(
                f"unknown protocol: {self.protocol}")


@dataclass
class FlowLog:
    """A log of flows."""

    flows: list[Flow] = field(default_factory=list)

    def add(self, flow: Flow) -> None:
        self.flows.append(flow)

    def flows_between(self, endpoint_a: str, endpoint_b: str
                      ) -> list[Flow]:
        return [f for f in self.flows
                if {f.src, f.dst} == {endpoint_a, endpoint_b}]


@dataclass
class BeaconingVerdict:
    """Result of beaconing detection."""

    beaconing: bool
    reason: str
    interval: float = 0.0


def detect_beaconing(flows: list[Flow], min_interval: float = 60.0,
                     max_jitter: float = 10.0) -> BeaconingVerdict:
    """Detect beaconing: repeated connections at regular intervals.

    A flow to the same destination with start times at regular
    intervals (low jitter) indicates C2-style beaconing.
    """
    if len(flows) < 3:
        return BeaconingVerdict(False, "insufficient-flows")
    by_dest: dict[str, list[float]] = {}
    for flow in flows:
        by_dest.setdefault(flow.dst, []).append(flow.start)
    for dest, starts in by_dest.items():
        starts = sorted(starts)
        intervals = [starts[i + 1] - starts[i]
                     for i in range(len(starts) - 1)]
        if not intervals:
            continue
        mean_interval = statistics.mean(intervals)
        if mean_interval < min_interval:
            continue
        jitter = statistics.pstdev(intervals) if len(intervals) > 1 else 0.0
        if jitter <= max_jitter and len(starts) >= 3:
            return BeaconingVerdict(
                True, f"regular-intervals-to-{dest}", mean_interval)
    return BeaconingVerdict(False, "no-beaconing")


@dataclass
class VolumeAnomaly:
    """A volume anomaly finding."""

    endpoint: str
    direction: str        # outbound, inbound
    volume: int
    ratio: float          # volume / baseline


def detect_volume_anomalies(flows: list[Flow],
                            baseline: int = 1_000_000,
                            ratio_threshold: float = 3.0
                            ) -> list[VolumeAnomaly]:
    """Detect volume anomalies: endpoints with volume far above the
    baseline."""
    outbound: dict[str, int] = {}
    inbound: dict[str, int] = {}
    for flow in flows:
        outbound[flow.src] = outbound.get(flow.src, 0) + flow.bytes
        inbound[flow.dst] = inbound.get(flow.dst, 0) + flow.bytes
    anomalies: list[VolumeAnomaly] = []
    for endpoint, volume in outbound.items():
        if volume > baseline * ratio_threshold:
            anomalies.append(VolumeAnomaly(
                endpoint, "outbound", volume, volume / baseline))
    for endpoint, volume in inbound.items():
        if volume > baseline * ratio_threshold:
            anomalies.append(VolumeAnomaly(
                endpoint, "inbound", volume, volume / baseline))
    return anomalies


@dataclass
class ProtocolAnomaly:
    """A protocol anomaly finding."""

    endpoint: str
    protocol: str
    port: int
    detail: str


# Ports that are unusual for their protocol.
_UNUSUAL_PORTS = {
    ("tcp", 22): "ssh-on-unexpected-port",
    ("tcp", 3389): "rdp-exposure",
    ("udp", 53): "dns-over-udp-volume",
}


def detect_protocol_anomalies(flows: list[Flow]) -> list[ProtocolAnomaly]:
    """Detect protocol anomalies: unusual protocol/port combinations
    and unexpected protocol usage."""
    anomalies: list[ProtocolAnomaly] = []
    for flow in flows:
        key = (flow.protocol, flow.dst_port)
        if key in _UNUSUAL_PORTS:
            anomalies.append(ProtocolAnomaly(
                flow.dst, flow.protocol, flow.dst_port,
                _UNUSUAL_PORTS[key]))
        if flow.protocol == "icmp" and flow.bytes > 100_000:
            anomalies.append(ProtocolAnomaly(
                flow.dst, "icmp", 0, "large-icmp-volume"))
    return anomalies


@dataclass
class FlowRiskAssessment:
    """A flow-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_flow_risk(flow: Flow, beaconing: BeaconingVerdict,
                    volume_anomalies: list[VolumeAnomaly],
                    protocol_anomalies: list[ProtocolAnomaly]
                    ) -> FlowRiskAssessment:
    """Score a flow's risk from beaconing, volume, and protocol
    signals."""
    score = 0.0
    factors: list[str] = []
    if beaconing.beaconing and flow.dst == beaconing.reason.split("-")[-1]:
        score += 40.0
        factors.append("beaconing")
    for anomaly in volume_anomalies:
        if anomaly.endpoint in (flow.src, flow.dst):
            score += min(anomaly.ratio * 5.0, 40.0)
            factors.append(f"volume:{anomaly.direction}")
            break
    for anomaly in protocol_anomalies:
        if anomaly.endpoint in (flow.src, flow.dst):
            score += 20.0
            factors.append(f"protocol:{anomaly.detail}")
            break
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return FlowRiskAssessment(score, level, factors)
