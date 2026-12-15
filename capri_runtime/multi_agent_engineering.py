"""
S237 — Multi-agent systems engineering.

Multi-agent systems coordinate multiple agents to solve problems
beyond a single model's reach: role assignment, communication,
consensus, and conflict resolution. This module models the engineering
posture of an agent team and a coordination protocol, and a composite
multi-agent risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class MultiAgentError(Exception):
    """Raised for invalid multi-agent-engineering inputs."""


@dataclass(frozen=True)
class AgentTeam:
    """An agent team with its composition and capability posture."""
    team_id: str
    roles_assigned: bool
    capabilities_verified: bool
    dependencies_mapped: bool
    redundancy_configured: bool


    def __post_init__(self) -> None:
        if not self.team_id or not self.team_id.strip():
            raise MultiAgentError("AgentTeam requires a team_id")


@dataclass(frozen=True)
class CoordinationProtocol:
    """A coordination protocol with its communication and consensus posture."""
    protocol_id: str
    communication_configured: bool
    consensus_mechanism_set: bool
    conflict_resolution_set: bool
    termination_defined: bool


    def __post_init__(self) -> None:
        if not self.protocol_id or not self.protocol_id.strip():
            raise MultiAgentError("CoordinationProtocol requires a protocol_id")


@dataclass(frozen=True)
class MultiAgentOperation:
    """A multi-agent operation combining a team and a protocol."""
    operation_id: str
    team: AgentTeam
    protocol: CoordinationProtocol
    shared_state_synced: bool
    escalation_configured: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise MultiAgentError("MultiAgentOperation requires an operation_id")


@dataclass(frozen=True)
class TeamVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ProtocolVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MultiAgentRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_team(team: AgentTeam) -> TeamVerdict:
    reasons: List[str] = []
    if not team.roles_assigned:
        reasons.append("roles-unassigned")
    if not team.capabilities_verified:
        reasons.append("capabilities-unverified")
    if not team.dependencies_mapped:
        reasons.append("dependencies-unmapped")
    if not team.redundancy_configured:
        reasons.append("redundancy-unconfigured")
    return TeamVerdict(not reasons, reasons)


def check_protocol(protocol: CoordinationProtocol) -> ProtocolVerdict:
    reasons: List[str] = []
    if not protocol.communication_configured:
        reasons.append("communication-unconfigured")
    if not protocol.consensus_mechanism_set:
        reasons.append("consensus-unset")
    if not protocol.conflict_resolution_set:
        reasons.append("conflict-resolution-unset")
    if not protocol.termination_defined:
        reasons.append("termination-undefined")
    return ProtocolVerdict(not reasons, reasons)


def score_multi_agent_risk(
    operation: MultiAgentOperation, team_verdict: TeamVerdict,
    protocol_verdict: ProtocolVerdict, deadlock: bool = False,
) -> MultiAgentRisk:
    """Score a multi-agent operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if deadlock:
        score += 30.0
        factors.append("agent-deadlock")
    for reason in team_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in protocol_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.shared_state_synced:
        score += 15.0
        factors.append("state-unsynced")
    if not operation.escalation_configured:
        score += 10.0
        factors.append("escalation-unconfigured")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return MultiAgentRisk(score, level, factors)


__all__ = [
    "AgentTeam",
    "CoordinationProtocol",
    "MultiAgentOperation",
    "MultiAgentError",
    "TeamVerdict",
    "ProtocolVerdict",
    "MultiAgentRisk",
    "check_team",
    "check_protocol",
    "score_multi_agent_risk",
]
