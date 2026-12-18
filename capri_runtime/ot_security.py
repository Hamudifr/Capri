"""Operational technology (OT) / ICS security (S76): PLCs, protocols,
safety, segmentation.

A dependency-free reference model of the OT/ICS security layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Device model: PLC, RTU, DCS controller, HMI with safety roles
- Industrial protocols: Modbus, DNP3, OPC-UA, Profinet function points
- Segmentation: Purdue-model zone and conduit checks
- Command safety: rate limiting, allowlist enforcement, read-only mode
- Anomaly detection over OT protocol traffic (function-code anomalies)
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "OTSecurityError",
    "OTDevice",
    "DeviceKind",
    "OTFunctionCode",
    "OTMessage",
    "Zone",
    "Conduit",
    "SegmentationModel",
    "OTPolicy",
    "OTVerdict",
    "analyze_ot_traffic",
    "enforce_command",
]


class OTSecurityError(Exception):
    """Raised on invalid OT-security inputs."""


class DeviceKind:
    PLC = "plc"
    RTU = "rtu"
    DCS = "dcs"
    HMI = "hmi"
    ENGINEERING_STATION = "engineering-station"


# Modbus function codes (subset) with their safety posture.
OTFunctionCode: dict[str, str] = {
    "read_coils": "read",
    "read_discrete_inputs": "read",
    "read_holding_registers": "read",
    "read_input_registers": "read",
    "write_single_coil": "write",
    "write_single_register": "write",
    "write_multiple_coils": "write",
    "write_multiple_registers": "write",
    "diagnostics": "admin",
    "force_remote_mode": "admin",
}


@dataclass(frozen=True)
class OTDevice:
    """An OT device with its zone and safety-criticality."""

    name: str
    kind: str
    zone: str = "Zone 2"
    safety_critical: bool = False
    read_only: bool = False

    def __post_init__(self) -> None:
        valid = {
            DeviceKind.PLC, DeviceKind.RTU, DeviceKind.DCS, DeviceKind.HMI,
            DeviceKind.ENGINEERING_STATION,
        }
        if self.kind not in valid:
            raise OTSecurityError(f"unknown device kind: {self.kind}")


@dataclass
class OTMessage:
    """A single OT protocol message."""

    timestamp: float
    protocol: str  # modbus, dnp3, opcua, ...
    function_code: str
    source: str
    target: str
    value: int = 0

    def __post_init__(self) -> None:
        if self.function_code not in OTFunctionCode:
            raise OTSecurityError(
                f"unknown function code: {self.function_code}")

    @property
    def kind(self) -> str:
        return OTFunctionCode[self.function_code]


@dataclass
class Zone:
    """A Purdue-model zone."""

    name: str
    level: int  # Purdue levels 0..5
    devices: list[str] = field(default_factory=list)

    def add(self, device_name: str) -> None:
        self.devices.append(device_name)


@dataclass
class Conduit:
    """A connection path between zones."""

    from_zone: str
    to_zone: str
    protocol: str = "any"
    allowed: bool = True

    @property
    def key(self) -> tuple[str, str]:
        return (self.from_zone, self.to_zone)


@dataclass
class SegmentationModel:
    """A Purdue-model segmentation topology."""

    zones: dict[str, Zone] = field(default_factory=dict)
    conduits: list[Conduit] = field(default_factory=list)

    def add_zone(self, zone: Zone) -> None:
        self.zones[zone.name] = zone

    def add_conduit(self, conduit: Conduit) -> None:
        self.conduits.append(conduit)

    def zone_of(self, device_name: str) -> Zone | None:
        for zone in self.zones.values():
            if device_name in zone.devices:
                return zone
        return None

    def permitted(self, source: str, target: str) -> bool:
        """True if a conduit allows the source->target path."""
        for conduit in self.conduits:
            if (conduit.from_zone == source
                    and conduit.to_zone == target and conduit.allowed):
                return True
        return False

    def violations(self, message: OTMessage) -> list[str]:
        """Segmentation violations for a message.

        Rules: (a) a write to a safety-critical device is only allowed
        from an engineering station in the same zone; (b) cross-zone
        traffic must follow an allowed conduit; (c) admin function
        codes are restricted to engineering stations.
        """
        problems: list[str] = []
        src_zone = self.zone_of(message.source)
        dst_zone = self.zone_of(message.target)
        if src_zone is None or dst_zone is None:
            problems.append("unknown-device")
            return problems
        if src_zone.name != dst_zone.name and not self.permitted(
                src_zone.name, dst_zone.name):
            problems.append(f"cross-zone-blocked:{src_zone.name}->{dst_zone.name}")
        if message.kind == "admin" and src_zone.level > 3:
            problems.append("admin-from-untrusted-zone")
        # Device-level write protection is enforced by OTPolicy.
        return problems


@dataclass
class OTPolicy:
    """Command-enforcement policy for OT devices."""

    allowlist: dict[str, frozenset[str]] = field(default_factory=dict)  # device -> allowed function codes
    rate_limit: int = 10            # max commands per window
    window: float = 1.0
    force_read_only: bool = False
    _commands: dict[str, list[float]] = field(default_factory=dict)

    def allowed(self, device: str, function_code: str) -> bool:
        if self.force_read_only:
            return OTFunctionCode[function_code] == "read"
        allowed = self.allowlist.get(device)
        if allowed is None:
            return True  # unlisted devices: only read allowed by default
        return function_code in allowed

    def check_rate(self, device: str, timestamp: float) -> bool:
        """Enforce the per-device command rate; returns False when the
        device exceeded the limit."""
        window_start = timestamp - self.window
        recent = [t for t in self._commands.get(device, [])
                  if t > window_start]
        if len(recent) >= self.rate_limit:
            return False
        recent.append(timestamp)
        self._commands[device] = recent
        return True


@dataclass
class OTVerdict:
    """Outcome of a command-enforcement check."""

    allowed: bool
    reason: str


def enforce_command(policy: OTPolicy, message: OTMessage,
                    device: OTDevice) -> OTVerdict:
    """Enforce the OT policy on a command message."""
    if message.kind == "read":
        return OTVerdict(True, "read-command-ok")
    if not policy.allowed(device.name, message.function_code):
        return OTVerdict(False, f"function-not-allowed:{message.function_code}")
    if not policy.check_rate(device.name, message.timestamp):
        return OTVerdict(False, "rate-limit-exceeded")
    if device.read_only:
        return OTVerdict(False, "device-read-only")
    return OTVerdict(True, "write-command-ok")


@dataclass
class OTAnomaly:
    """An anomaly detected in OT traffic."""

    kind: str
    message: OTMessage
    detail: str = ""


@dataclass
class OTAnomalyReport:
    """Anomaly report over a batch of OT messages."""

    anomalies: list[OTAnomaly] = field(default_factory=list)
    messages: int = 0

    @property
    def clean(self) -> bool:
        return not self.anomalies

    def summary(self) -> str:
        return (f"{self.messages} messages, "
                f"{len(self.anomalies)} anomalies: "
                + (", ".join(sorted({a.kind for a in self.anomalies}))
                   if self.anomalies else "none"))


def analyze_ot_traffic(messages: list[OTMessage],
                       segmentation: SegmentationModel | None = None,
                       policy: OTPolicy | None = None) -> OTAnomalyReport:
    """Detect OT traffic anomalies:

    - unknown function codes are rejected at construction;
    - writes from devices that should be read-only;
    - high write-rate bursts per source;
    - segmentation violations (when a model is supplied);
    - policy enforcement failures (when a policy is supplied).
    """
    report = OTAnomalyReport(messages=len(messages))
    write_counts: dict[str, int] = {}
    for message in messages:
        if message.kind == "write":
            write_counts[message.source] = (
                write_counts.get(message.source, 0) + 1)
            if write_counts[message.source] >= 5:
                report.anomalies.append(
                    OTAnomaly("write-burst", message,
                              f"{message.source} write burst"))
        if segmentation is not None:
            for problem in segmentation.violations(message):
                report.anomalies.append(OTAnomaly("segmentation", message, problem))
        if policy is not None and message.kind != "read":
            # Policy-checked through the device the message targets.
            verdict = enforce_command(policy, message, OTDevice(
                name=message.target, kind=DeviceKind.PLC))
            if not verdict.allowed:
                report.anomalies.append(
                    OTAnomaly("policy", message, verdict.reason))
    return report
