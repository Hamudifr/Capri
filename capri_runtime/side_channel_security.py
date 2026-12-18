"""Microarchitectural side-channel security (S145): cache-timing,
speculative-execution, branch-predictor, and power/EM side-channel
modeling, mitigation posture, and side-channel risk scoring.

A dependency-free reference model of the side-channel security
layer, encoded as tested primitives (stdlib only) so it can be
trained against offline.

Covers:
- Side-channel vectors: cache timing, speculative execution,
  branch prediction, power analysis, EM emanation
- Attack surfaces: shared-hardware co-tenancy and local access
- Mitigation posture: microcode, retpoline, cache partitioning,
  constant-time coding
- Detection signals: timing-variance, covert-channel, and flush
  behavior checks
- Exposure modeling: who can exploit a given vector
- Side-channel risk scoring: vector, surface, and mitigation factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SideChannelError",
    "SideChannelVector",
    "AttackSurface",
    "MitigationPosture",
    "MitigationVerdict",
    "evaluate_mitigations",
    "DetectionSignal",
    "DetectionVerdict",
    "detect_side_channel",
    "ExposureVerdict",
    "assess_exposure",
    "SideChannelRisk",
    "score_side_channel_risk"
]


class SideChannelError(Exception):
    """Raised on invalid side-channel inputs."""


@dataclass
class SideChannelVector:
    """A microarchitectural side-channel vector."""

    vector: str = "cache-timing"   # cache-timing, speculative,
                                   # branch-predictor, power, em
    severity: float = 0.5          # 0.0 (low) to 1.0 (critical)

    def __post_init__(self) -> None:
        if self.vector not in ("cache-timing", "speculative",
                               "branch-predictor", "power", "em"):
            raise SideChannelError(f"unknown vector: {self.vector}")
        if not 0.0 <= self.severity <= 1.0:
            raise SideChannelError("severity out of range")


@dataclass
class AttackSurface:
    """The exposure surface for side-channel attacks."""

    shared_hardware: bool = False     # multi-tenant / shared core
    local_access: bool = False        # local code execution possible
    hypervisor_access: bool = False
    remote_access: bool = False


@dataclass
class MitigationPosture:
    """The mitigation posture of a system."""

    microcode_updated: bool = False
    retpoline_enabled: bool = False
    cache_partitioned: bool = False
    constant_time_coding: bool = False


@dataclass
class MitigationVerdict:
    """Result of a mitigation evaluation."""

    protected: bool
    reasons: list[str] = field(default_factory=list)


def evaluate_mitigations(vector: SideChannelVector,
                         posture: MitigationPosture) -> MitigationVerdict:
    """Evaluate mitigation posture against a specific vector."""
    reasons: list[str] = []
    if vector.vector == "speculative":
        if not posture.microcode_updated:
            reasons.append("microcode-stale")
        if not posture.retpoline_enabled:
            reasons.append("retpoline-missing")
    if vector.vector == "cache-timing":
        if not posture.cache_partitioned:
            reasons.append("cache-not-partitioned")
        if not posture.constant_time_coding:
            reasons.append("constant-time-missing")
    if vector.vector == "power":
        if not posture.constant_time_coding:
            reasons.append("constant-time-missing")
    if vector.vector == "branch-predictor":
        if not posture.retpoline_enabled:
            reasons.append("retpoline-missing")
    if vector.vector == "em":
        if not posture.cache_partitioned:
            reasons.append("cache-not-partitioned")
    return MitigationVerdict(not reasons, reasons)


@dataclass
class DetectionSignal:
    """A side-channel detection signal."""

    timing_variance_ms: float = 0.0
    covert_channel_detected: bool = False
    flush_behavior_anomalous: bool = False


@dataclass
class DetectionVerdict:
    """Result of side-channel detection."""

    detected: bool
    reasons: list[str] = field(default_factory=list)


def detect_side_channel(signal: DetectionSignal,
                        variance_threshold: float = 5.0) -> DetectionVerdict:
    """Detect side-channel activity from measurement signals."""
    reasons: list[str] = []
    if signal.timing_variance_ms > variance_threshold:
        reasons.append("timing-variance")
    if signal.covert_channel_detected:
        reasons.append("covert-channel")
    if signal.flush_behavior_anomalous:
        reasons.append("flush-anomaly")
    return DetectionVerdict(bool(reasons), reasons)


@dataclass
class ExposureVerdict:
    """Result of an exposure assessment."""

    exploitable: bool
    factors: list[str] = field(default_factory=list)


def assess_exposure(vector: SideChannelVector,
                    surface: AttackSurface) -> ExposureVerdict:
    """Assess whether a vector is exploitable on a surface."""
    factors: list[str] = []
    reachable = surface.local_access or surface.hypervisor_access
    if vector.vector in ("cache-timing", "branch-predictor", "power", "em"):
        reachable = reachable or surface.shared_hardware
    if surface.remote_access and vector.vector == "speculative":
        factors.append("remote-speculative-surface")
    if not reachable:
        factors.append("surface-not-reachable")
        return ExposureVerdict(False, factors)
    if vector.severity >= 0.7:
        factors.append("high-severity-vector")
    return ExposureVerdict(True, factors)


@dataclass
class SideChannelRisk:
    """A side-channel-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_side_channel_risk(vector: SideChannelVector,
                            surface: AttackSurface,
                            mitigation: MitigationVerdict,
                            detection: DetectionVerdict,
                            exposure: ExposureVerdict) -> SideChannelRisk:
    """Score side-channel risk from vector, surface, mitigation,
    detection, and exposure."""
    score = 0.0
    factors: list[str] = []
    score += vector.severity * 30.0
    if surface.shared_hardware:
        score += 20.0
        factors.append("shared-hardware")
    if surface.local_access or surface.hypervisor_access:
        score += 15.0
        factors.append("local-or-hypervisor-access")
    if not mitigation.protected:
        score += 20.0
        factors.extend(mitigation.reasons)
    if detection.detected:
        score += 15.0
        factors.extend(detection.reasons)
    if exposure.exploitable:
        score += 10.0
        factors.extend(exposure.factors)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SideChannelRisk(score, level, factors)
