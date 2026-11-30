"""Robotics security (S148): robot fleet modeling, control-link
checks, firmware and safety-controller posture, command validation,
and robotics risk scoring.

A dependency-free reference model of the robotics-security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Robots: robots with identity, type, and operational state
- Control links: command/telemetry links with authentication
- Commands: robot commands with validation and authorization
- Safety controllers: safety-controller and interlock posture
- Firmware: robot firmware versions and update posture
- Robotics risk scoring: link, command, and firmware factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "RoboticsSecurityError",
    "Robot",
    "ControlLink",
    "RobotCommand",
    "CommandVerdict",
    "validate_command",
    "LinkVerdict",
    "check_control_link",
    "SafetyPosture",
    "SafetyVerdict",
    "check_safety_posture",
    "FirmwareVerdict",
    "check_firmware",
    "RoboticsRisk",
    "score_robotics_risk"
]


class RoboticsSecurityError(Exception):
    """Raised on invalid robotics-security inputs."""


@dataclass
class Robot:
    """A robot."""

    robot_id: str
    kind: str = "industrial"    # industrial, service, mobile, aerial
    firmware_version: str = "1.0"
    authorized: bool = True

    def __post_init__(self) -> None:
        if not self.robot_id:
            raise RoboticsSecurityError("robot requires an id")
        if self.kind not in ("industrial", "service", "mobile", "aerial"):
            raise RoboticsSecurityError(f"unknown kind: {self.kind}")


@dataclass
class ControlLink:
    """A robot control link (command/telemetry)."""

    link_id: str
    robot_id: str
    encrypted: bool = False
    authenticated: bool = False
    latency_ms: float = 0.0


@dataclass
class RobotCommand:
    """A robot command."""

    command_id: str
    robot_id: str
    command: str = "move"       # move, calibrate, tool-action, stop
    parameters: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.command not in ("move", "calibrate", "tool-action",
                                "stop"):
            raise RoboticsSecurityError(f"unknown command: {self.command}")


@dataclass
class CommandVerdict:
    """Result of a command validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_command(cmd: RobotCommand,
                     robot: Robot) -> CommandVerdict:
    """Validate a robot command against the robot."""
    reasons: list[str] = []
    if not cmd.command_id:
        reasons.append("missing-command-id")
    if cmd.robot_id != robot.robot_id:
        reasons.append("robot-mismatch")
    if not robot.authorized:
        reasons.append("robot-unauthorized")
    if cmd.command == "tool-action" and not robot.authorized:
        reasons.append("tool-action-requires-authorization")
    return CommandVerdict(not reasons, reasons)


@dataclass
class LinkVerdict:
    """Result of a control-link check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_control_link(link: ControlLink) -> LinkVerdict:
    """Check a robot control link's security posture."""
    reasons: list[str] = []
    if not link.encrypted:
        reasons.append("link-not-encrypted")
    if not link.authenticated:
        reasons.append("link-not-authenticated")
    if link.latency_ms > 500.0:
        reasons.append("link-high-latency")
    return LinkVerdict(not reasons, reasons)


@dataclass
class SafetyPosture:
    """A robot's safety-controller posture."""

    interlocks_enabled: bool = False
    safe_stop_available: bool = False
    estop_verified: bool = False


@dataclass
class SafetyVerdict:
    """Result of a safety-posture check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_safety_posture(posture: SafetyPosture) -> SafetyVerdict:
    """Check robot safety-controller posture."""
    reasons: list[str] = []
    if not posture.interlocks_enabled:
        reasons.append("interlocks-disabled")
    if not posture.safe_stop_available:
        reasons.append("safe-stop-unavailable")
    if not posture.estop_verified:
        reasons.append("estop-unverified")
    return SafetyVerdict(not reasons, reasons)


@dataclass
class FirmwareVerdict:
    """Result of a firmware check."""

    current: bool
    reasons: list[str] = field(default_factory=list)


def check_firmware(robot: Robot, min_version: str = "1.1") -> FirmwareVerdict:
    """Check robot firmware version posture."""
    reasons: list[str] = []
    try:
        current = tuple(int(p) for p in robot.firmware_version.split("."))
        required = tuple(int(p) for p in min_version.split("."))
        outdated = current < required
    except ValueError:
        outdated = True
    if outdated:
        reasons.append("firmware-outdated")
    return FirmwareVerdict(not outdated, reasons)


@dataclass
class RoboticsRisk:
    """A robotics-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_robotics_risk(robot: Robot,
                        command: CommandVerdict,
                        link: LinkVerdict,
                        safety: SafetyVerdict,
                        firmware: FirmwareVerdict) -> RoboticsRisk:
    """Score robotics risk from command, link, safety, and firmware."""
    score = 0.0
    factors: list[str] = []
    if not command.valid:
        score += 30.0
        factors.extend(command.reasons)
    if not link.safe:
        score += 30.0
        factors.extend(link.reasons)
    if not safety.safe:
        score += 25.0
        factors.extend(safety.reasons)
    if not firmware.current:
        score += 15.0
        factors.extend(firmware.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return RoboticsRisk(score, level, factors)
