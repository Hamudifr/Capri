"""
S206 — Intelligence and espionage security.

Intelligence organizations handle classified information, agents, and
sensitive operations whose confidentiality and integrity determine
national security and operational safety. This module models the
security posture of an intelligence operation, the verification
surfaces of classified-information handling, agent management, and
operational handling, and a composite intelligence-security risk
score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class IntelligenceError(Exception):
    """Raised for invalid intelligence-security inputs."""


@dataclass(frozen=True)
class ClassifiedDocument:
    """A classified document with its handling and clearance posture."""
    document_id: str
    classification_enforced: bool
    clearance_verified: bool
    access_restricted: bool
    handling_audited: bool


    def __post_init__(self) -> None:
        if not self.document_id or not self.document_id.strip():
            raise IntelligenceError("ClassifiedDocument requires a document_id")


@dataclass(frozen=True)
class AgentRecord:
    """An intelligence agent record with its protection posture."""
    agent_id: str
    identity_protected: bool
    communications_secured: bool
    access_restricted: bool
    handling_audited: bool


    def __post_init__(self) -> None:
        if not self.agent_id or not self.agent_id.strip():
            raise IntelligenceError("AgentRecord requires an agent_id")


@dataclass(frozen=True)
class IntelligenceOperation:
    """An intelligence workflow combining a document and an agent record."""
    operation_id: str
    document: ClassifiedDocument
    agent: AgentRecord
    operation_plan_secured: bool
    counterintelligence_active: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise IntelligenceError("IntelligenceOperation requires an operation_id")


@dataclass(frozen=True)
class DocumentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class IntelligenceRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_document(document: ClassifiedDocument) -> DocumentVerdict:
    reasons: List[str] = []
    if not document.classification_enforced:
        reasons.append("classification-not-enforced")
    if not document.clearance_verified:
        reasons.append("clearance-unverified")
    if not document.access_restricted:
        reasons.append("document-access-unrestricted")
    if not document.handling_audited:
        reasons.append("document-handling-unaudited")
    return DocumentVerdict(not reasons, reasons)


def check_agent(agent: AgentRecord) -> AgentVerdict:
    reasons: List[str] = []
    if not agent.identity_protected:
        reasons.append("agent-identity-unprotected")
    if not agent.communications_secured:
        reasons.append("agent-communications-unsecured")
    if not agent.access_restricted:
        reasons.append("agent-record-access-unrestricted")
    if not agent.handling_audited:
        reasons.append("agent-handling-unaudited")
    return AgentVerdict(not reasons, reasons)


def score_intelligence_risk(
    operation: IntelligenceOperation, document_verdict: DocumentVerdict,
    agent_verdict: AgentVerdict, exposure: bool = False,
) -> IntelligenceRisk:
    """Score an intelligence operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if exposure:
        score += 30.0
        factors.append("intelligence-exposure")
    for reason in document_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in agent_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.operation_plan_secured:
        score += 15.0
        factors.append("operation-plan-unsecured")
    if not operation.counterintelligence_active:
        score += 10.0
        factors.append("counterintelligence-inactive")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return IntelligenceRisk(score, level, factors)


__all__ = [
    "ClassifiedDocument",
    "AgentRecord",
    "IntelligenceOperation",
    "IntelligenceError",
    "DocumentVerdict",
    "AgentVerdict",
    "IntelligenceRisk",
    "check_document",
    "check_agent",
    "score_intelligence_risk",
]
