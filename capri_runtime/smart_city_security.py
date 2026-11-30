"""Smart city security (S149): municipal-system modeling, sensor
network posture, traffic/lighting/utility subsystem checks, command
authorization, and smart-city risk scoring.

A dependency-free reference model of the smart-city security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Subsystems: traffic, lighting, waste, parking, environmental
- Sensors: municipal sensors with identity and trust posture
- Sensor networks: LPWAN/mesh network posture and join policies
- Subsystem commands: control commands with authorization checks
- City operations: ops-center and failover posture
- Smart-city risk scoring: subsystem, network, and command factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "SmartCitySecurityError",
    "CitySubsystem",
    "CitySensor",
    "SensorNetwork",
    "NetworkVerdict",
    "check_sensor_network",
    "SubsystemCommand",
    "CommandVerdict",
    "validate_subsystem_command",
    "OpsPosture",
    "OpsVerdict",
    "check_ops_posture",
    "SmartCityRisk",
    "score_smart_city_risk"
]


class SmartCitySecurityError(Exception):
    """Raised on invalid smart-city-security inputs."""


@dataclass
class CitySubsystem:
    """A smart-city subsystem."""

    name: str
    subsystem_type: str = "traffic"   # traffic, lighting, waste,
                                      # parking, environmental
    criticality: str = "medium"       # low, medium, high
    command_port_open: bool = True

    def __post_init__(self) -> None:
        if self.subsystem_type not in ("traffic", "lighting", "waste",
                                       "parking", "environmental"):
            raise SmartCitySecurityError(
                f"unknown subsystem type: {self.subsystem_type}")
        if self.criticality not in ("low", "medium", "high"):
            raise SmartCitySecurityError(
                f"unknown criticality: {self.criticality}")


@dataclass
class CitySensor:
    """A municipal sensor."""

    sensor_id: str
    subsystem: str = "traffic"
    trusted: bool = False
    battery_pct: float = 100.0


@dataclass
class SensorNetwork:
    """A municipal sensor network."""

    name: str
    join_policy: str = "open"       # open, approved, certificate
    encrypted: bool = False
    mesh_mode: bool = False


@dataclass
class NetworkVerdict:
    """Result of a sensor-network check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_sensor_network(network: SensorNetwork) -> NetworkVerdict:
    """Check a sensor network's posture."""
    reasons: list[str] = []
    if network.join_policy == "open":
        reasons.append("open-join-policy")
    if not network.encrypted:
        reasons.append("network-not-encrypted")
    if not network.mesh_mode and network.join_policy == "certificate":
        reasons.append("certificate-without-mesh")
    return NetworkVerdict(not reasons, reasons)


@dataclass
class SubsystemCommand:
    """A control command for a city subsystem."""

    command_id: str
    subsystem_name: str
    action: str = "control"        # control, read, override
    caller: str = ""

    def __post_init__(self) -> None:
        if self.action not in ("control", "read", "override"):
            raise SmartCitySecurityError(f"unknown action: {self.action}")


@dataclass
class CommandVerdict:
    """Result of a subsystem command validation."""

    allowed: bool
    reason: str


def validate_subsystem_command(cmd: SubsystemCommand,
                               subsystem: CitySubsystem,
                               authorized_callers: frozenset[str]
                               ) -> CommandVerdict:
    """Validate a subsystem command's authorization."""
    if cmd.subsystem_name != subsystem.name:
        return CommandVerdict(False, "subsystem-mismatch")
    if cmd.action == "override" and subsystem.criticality == "high":
        return CommandVerdict(False, "critical-override-blocked")
    if cmd.caller not in authorized_callers:
        return CommandVerdict(False, "caller-not-authorized")
    return CommandVerdict(True, "command-authorized")


@dataclass
class OpsPosture:
    """The city ops-center posture."""

    monitoring_active: bool = False
    failover_tested: bool = False
    outpost_isolated: bool = False


@dataclass
class OpsVerdict:
    """Result of an ops-posture check."""

    healthy: bool
    reasons: list[str] = field(default_factory=list)


def check_ops_posture(posture: OpsPosture) -> OpsVerdict:
    """Check the city ops-center posture."""
    reasons: list[str] = []
    if not posture.monitoring_active:
        reasons.append("monitoring-inactive")
    if not posture.failover_tested:
        reasons.append("failover-untested")
    if posture.outpost_isolated:
        reasons.append("outpost-isolated")
    return OpsVerdict(not reasons, reasons)


@dataclass
class SmartCityRisk:
    """A smart-city-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_smart_city_risk(subsystem: CitySubsystem,
                          network: NetworkVerdict,
                          command: CommandVerdict,
                          ops: OpsVerdict) -> SmartCityRisk:
    """Score smart-city risk from subsystem, network, command, ops."""
    score = 0.0
    factors: list[str] = []
    if subsystem.criticality == "high" and subsystem.command_port_open:
        score += 15.0
        factors.append("critical-subsystem-exposed")
    if not network.safe:
        score += 30.0
        factors.extend(network.reasons)
    if not command.allowed:
        score += 30.0
        factors.append(f"command:{command.reason}")
    if not ops.healthy:
        score += 25.0
        factors.extend(ops.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SmartCityRisk(score, level, factors)
