"""GNSS & time-security (S131): position and time-source integrity,
spoofing and jamming detection, and time-sync posture.

A dependency-free reference model of the GNSS/time layer, encoded
as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Time sources: NTP/PTP-style sources with stratum and authenticity
- Time-sync checks: source trust, stratum limits, consistency
- GNSS signals: observed position and timing with signal quality
- Spoofing detection: position-jump and timing-anomaly detection
- Jamming detection: signal-quality anomaly detection
- GNSS/time risk scoring: source, signal, and anomaly factors
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

__all__ = [
    "GNSSSecurityError",
    "TimeSource",
    "TimeSyncVerdict",
    "check_time_sync",
    "GnssSignal",
    "SpoofingVerdict",
    "detect_spoofing",
    "JammingVerdict",
    "detect_jamming",
    "GnssRisk",
    "score_gnss_risk",
]


class GNSSSecurityError(Exception):
    """Raised on invalid GNSS-security inputs."""


@dataclass
class TimeSource:
    """A time source (NTP/PTP-style)."""

    name: str
    stratum: int = 3
    authenticated: bool = False
    offset_ms: float = 0.0

    def __post_init__(self) -> None:
        if self.stratum < 0 or self.stratum > 15:
            raise GNSSSecurityError(f"invalid stratum: {self.stratum}")


@dataclass
class TimeSyncVerdict:
    """Result of a time-sync check."""

    synced: bool
    reasons: list[str] = field(default_factory=list)


def check_time_sync(source: TimeSource, max_offset_ms: float = 10.0,
                    max_stratum: int = 4) -> TimeSyncVerdict:
    """Check a time source for sync quality and trust."""
    reasons: list[str] = []
    if not source.authenticated:
        reasons.append("unauthenticated-source")
    if source.stratum > max_stratum:
        reasons.append("stratum-too-deep")
    if abs(source.offset_ms) > max_offset_ms:
        reasons.append("offset-too-large")
    return TimeSyncVerdict(not reasons, reasons)


@dataclass
class GnssSignal:
    """An observed GNSS signal."""

    timestamp: float
    position: tuple[float, float]      # lon, lat
    altitude_m: float = 0.0
    signal_quality: float = 1.0        # 0.0 (bad) to 1.0 (good)
    satellites: int = 8


@dataclass
class SpoofingVerdict:
    """Result of spoofing detection."""

    spoofing: bool
    reasons: list[str] = field(default_factory=list)


def detect_spoofing(signals: list[GnssSignal],
                    max_jump_m: float = 1000.0) -> SpoofingVerdict:
    """Detect GNSS spoofing from position jumps and timing
    anomalies."""
    if len(signals) < 2:
        return SpoofingVerdict(False, ["insufficient-signals"])
    reasons: list[str] = []
    km_per_deg = 111.0
    for index in range(1, len(signals)):
        prev, curr = signals[index - 1], signals[index]
        distance_km = ((curr.position[0] - prev.position[0]) ** 2
                       + (curr.position[1] - prev.position[1]) ** 2) ** 0.5 \
            * km_per_deg
        if distance_km * 1000.0 > max_jump_m:
            reasons.append("position-jump")
            break
        if curr.timestamp < prev.timestamp:
            reasons.append("time-reversal")
            break
    return SpoofingVerdict(bool(reasons), reasons)


@dataclass
class JammingVerdict:
    """Result of jamming detection."""

    jamming: bool
    reasons: list[str] = field(default_factory=list)


def detect_jamming(signals: list[GnssSignal],
                   quality_threshold: float = 0.3) -> JammingVerdict:
    """Detect GNSS jamming from signal-quality drops."""
    if not signals:
        return JammingVerdict(False, ["no-signals"])
    qualities = [s.signal_quality for s in signals]
    mean_quality = statistics.mean(qualities)
    if mean_quality < quality_threshold:
        return JammingVerdict(True, ["low-signal-quality"])
    sudden_drop = any(
        signals[i].signal_quality < quality_threshold
        and signals[i - 1].signal_quality >= quality_threshold
        for i in range(1, len(signals)))
    if sudden_drop:
        return JammingVerdict(True, ["sudden-quality-drop"])
    return JammingVerdict(False, ["signal-healthy"])


@dataclass
class GnssRisk:
    """A GNSS/time-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_gnss_risk(source: TimeSource,
                    spoofing: SpoofingVerdict,
                    jamming: JammingVerdict) -> GnssRisk:
    """Score GNSS/time risk from source posture and signal anomalies."""
    score = 0.0
    factors: list[str] = []
    sync = check_time_sync(source)
    if not sync.synced:
        score += 30.0
        factors.extend(sync.reasons)
    if spoofing.spoofing:
        score += 40.0
        factors.extend(spoofing.reasons)
    if jamming.jamming:
        score += 30.0
        factors.extend(jamming.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return GnssRisk(score, level, factors)
