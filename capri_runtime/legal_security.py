"""
S177 — Legal, e-discovery, and case-record security.

Legal workflows carry confidential client material, privileged
communications, and evidence whose integrity determines outcomes.
This module models the security posture of legal-case management and
e-discovery operations, the verification surfaces of the discovery and
record-handling pipeline, and a composite legal-workflow risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LegalError(Exception):
    """Raised for invalid legal-security inputs."""


@dataclass(frozen=True)
class CaseRecord:
    """A legal case record with privilege and confidentiality posture."""
    case_id: str
    encrypted_at_rest: bool
    privilege_marked: bool
    access_restricted: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.case_id or not self.case_id.strip():
            raise LegalError("CaseRecord requires a case_id")


@dataclass(frozen=True)
class DiscoveryRequest:
    """An e-discovery request for documents and evidence."""
    request_id: str
    custodian_identified: bool
    scope_defined: bool
    privilege_screened: bool
    response_complete: bool


    def __post_init__(self) -> None:
        if not self.request_id or not self.request_id.strip():
            raise LegalError("DiscoveryRequest requires a request_id")


@dataclass(frozen=True)
class LegalOperation:
    """A legal workflow combining a case and its discovery activity."""
    operation_id: str
    case: CaseRecord
    discovery: DiscoveryRequest
    chain_of_custody_verified: bool
    communications_confidential: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise LegalError("LegalOperation requires an operation_id")


@dataclass(frozen=True)
class CaseVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DiscoveryVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LegalRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_case(case: CaseRecord) -> CaseVerdict:
    reasons: List[str] = []
    if not case.encrypted_at_rest:
        reasons.append("case-unencrypted")
    if not case.privilege_marked:
        reasons.append("case-privilege-unmarked")
    if not case.access_restricted:
        reasons.append("case-access-unrestricted")
    if not case.audit_logged:
        reasons.append("case-not-audited")
    return CaseVerdict(not reasons, reasons)


def check_discovery(discovery: DiscoveryRequest) -> DiscoveryVerdict:
    reasons: List[str] = []
    if not discovery.custodian_identified:
        reasons.append("discovery-custodian-unidentified")
    if not discovery.scope_defined:
        reasons.append("discovery-scope-undefined")
    if not discovery.privilege_screened:
        reasons.append("discovery-privilege-unscreened")
    if not discovery.response_complete:
        reasons.append("discovery-response-incomplete")
    return DiscoveryVerdict(not reasons, reasons)


def score_legal_risk(
    operation: LegalOperation, case_verdict: CaseVerdict,
    discovery_verdict: DiscoveryVerdict, exfiltration: bool = False,
) -> LegalRisk:
    """Score a legal workflow's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if exfiltration:
        score += 30.0
        factors.append("record-exfiltration")
    for reason in case_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in discovery_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.chain_of_custody_verified:
        score += 15.0
        factors.append("custody-unverified")
    if not operation.communications_confidential:
        score += 10.0
        factors.append("communications-exposed")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return LegalRisk(score, level, factors)


__all__ = [
    "CaseRecord",
    "DiscoveryRequest",
    "LegalOperation",
    "LegalError",
    "CaseVerdict",
    "DiscoveryVerdict",
    "LegalRisk",
    "check_case",
    "check_discovery",
    "score_legal_risk",
]
