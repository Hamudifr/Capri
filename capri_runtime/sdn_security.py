"""Software-Defined Networking (SDN) security (S141): controller
modeling, flow-rule validation, northbound API checks, southbound
protocol posture, and SDN risk scoring.

A dependency-free reference model of the SDN security layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- SDN controllers: controller instances with roles and versions
- Flow rules: flow entries with match, action, and priority
- Flow validation: rule conflicts, shadowed rules, and policy
  violations
- Controller checks: controller failover, version posture, and
  authentication
- Northbound APIs: REST/API surface auth posture
- Southbound protocols: OpenFlow/southbound channel posture
- SDN risk scoring: controller, flow, and channel factors
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field

__all__ = [
    "SDNSecurityError",
    "SDNController",
    "FlowRule",
    "FlowVerdict",
    "validate_flow",
    "ControllerVerdict",
    "check_controller",
    "NorthboundVerdict",
    "check_northbound",
    "ChannelVerdict",
    "check_channel",
    "SDNRisk",
    "score_sdn_risk"
]


class SDNSecurityError(Exception):
    """Raised on invalid SDN-security inputs."""


@dataclass
class SDNController:
    """An SDN controller."""

    name: str
    role: str = "primary"       # primary, secondary, standby
    version: str = "1.0"
    auth_required: bool = True
    last_failover_seconds: float = 0.0

    def __post_init__(self) -> None:
        if self.role not in ("primary", "secondary", "standby"):
            raise SDNSecurityError(f"unknown role: {self.role}")


@dataclass
class FlowRule:
    """A flow rule installed on an SDN switch."""

    rule_id: str
    match_dst: str = "0.0.0.0/0"
    action: str = "forward"     # forward, drop, redirect
    priority: int = 100

    def __post_init__(self) -> None:
        if self.action not in ("forward", "drop", "redirect"):
            raise SDNSecurityError(f"unknown action: {self.action}")
        try:
            ipaddress.ip_network(self.match_dst, strict=False)
        except ValueError as exc:
            raise SDNSecurityError(f"invalid match dst: {exc}")


@dataclass
class FlowVerdict:
    """Result of a flow-rule validation."""

    valid: bool
    reasons: list[str] = field(default_factory=list)


def validate_flow(rule: FlowRule,
                  all_rules: list[FlowRule]) -> FlowVerdict:
    """Validate a flow rule against the installed rule set."""
    reasons: list[str] = []
    if rule.action == "drop" and rule.priority == 0:
        reasons.append("drop-rule-default-priority")
    if rule.priority < 0:
        reasons.append("invalid-priority")
    for other in all_rules:
        if other is rule:
            continue
        if (other.match_dst == rule.match_dst
                and other.priority == rule.priority):
            reasons.append("duplicate-priority-match")
    return FlowVerdict(not reasons, reasons)


@dataclass
class ControllerVerdict:
    """Result of a controller check."""

    healthy: bool
    reasons: list[str] = field(default_factory=list)


def check_controller(controller: SDNController) -> ControllerVerdict:
    """Check SDN controller posture."""
    reasons: list[str] = []
    if not controller.auth_required:
        reasons.append("no-controller-auth")
    if controller.last_failover_seconds > 3600.0:
        reasons.append("stale-failover-state")
    if controller.role == "primary" and "1.0" in controller.version:
        reasons.append("outdated-controller-version")
    return ControllerVerdict(not reasons, reasons)


@dataclass
class NorthboundVerdict:
    """Result of a northbound API check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_northbound(api_name: str, requires_mfa: bool = False,
                     encryption: bool = False) -> NorthboundVerdict:
    """Check a northbound API surface."""
    reasons: list[str] = []
    if not encryption:
        reasons.append("northbound-not-encrypted")
    if not requires_mfa:
        reasons.append("northbound-no-mfa")
    return NorthboundVerdict(not reasons, reasons)


@dataclass
class ChannelVerdict:
    """Result of a southbound channel check."""

    safe: bool
    reasons: list[str] = field(default_factory=list)


def check_channel(encrypted: bool = True,
                  authenticated: bool = True) -> ChannelVerdict:
    """Check a southbound channel (e.g. OpenFlow) posture."""
    reasons: list[str] = []
    if not encrypted:
        reasons.append("channel-not-encrypted")
    if not authenticated:
        reasons.append("channel-not-authenticated")
    return ChannelVerdict(not reasons, reasons)


@dataclass
class SDNRisk:
    """An SDN-security risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_sdn_risk(controller: SDNController,
                   flow_verdict: FlowVerdict,
                   northbound: NorthboundVerdict,
                   channel: ChannelVerdict) -> SDNRisk:
    """Score SDN risk from controller, flow, northbound, and channel."""
    score = 0.0
    factors: list[str] = []
    ctrl = check_controller(controller)
    if not ctrl.healthy:
        score += 30.0
        factors.extend(ctrl.reasons)
    if not flow_verdict.valid:
        score += 30.0
        factors.extend(flow_verdict.reasons)
    if not northbound.safe:
        score += 20.0
        factors.extend(northbound.reasons)
    if not channel.safe:
        score += 20.0
        factors.extend(channel.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return SDNRisk(score, level, factors)
