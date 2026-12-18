"""
S209 — GDPR / data-privacy compliance security.

GDPR and analogous data-protection regimes require personal-data
processing to be lawful, minimized, secured, and auditable. This module
models the compliance posture of a data-processing operation, the
verification surfaces of consent, retention, and subject rights, and a
composite GDPR-compliance risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class GdprError(Exception):
    """Raised for invalid GDPR-security inputs."""


@dataclass(frozen=True)
class DataProcessing:
    """A personal-data processing activity with its compliance posture."""
    processing_id: str
    lawful_basis_documented: bool
    consent_captured: bool
    data_minimized: bool
    retention_policy_enforced: bool


    def __post_init__(self) -> None:
        if not self.processing_id or not self.processing_id.strip():
            raise GdprError("DataProcessing requires a processing_id")


@dataclass(frozen=True)
class SubjectRights:
    """A data-subject-rights workflow with its fulfillment posture."""
    rights_case_id: str
    access_requests_fulfilled: bool
    erasure_requests_fulfilled: bool
    portability_requests_fulfilled: bool
    response_time_compliant: bool


    def __post_init__(self) -> None:
        if not self.rights_case_id or not self.rights_case_id.strip():
            raise GdprError("SubjectRights requires a rights_case_id")


@dataclass(frozen=True)
class ComplianceOperation:
    """A compliance workflow combining processing and subject rights."""
    operation_id: str
    processing: DataProcessing
    rights: SubjectRights
    transfer_mechanism_verified: bool
    breach_notification_ready: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise GdprError("ComplianceOperation requires an operation_id")


@dataclass(frozen=True)
class ProcessingVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RightsVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class GdprRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_processing(processing: DataProcessing) -> ProcessingVerdict:
    reasons: List[str] = []
    if not processing.lawful_basis_documented:
        reasons.append("lawful-basis-undocumented")
    if not processing.consent_captured:
        reasons.append("consent-not-captured")
    if not processing.data_minimized:
        reasons.append("data-not-minimized")
    if not processing.retention_policy_enforced:
        reasons.append("retention-policy-unenforced")
    return ProcessingVerdict(not reasons, reasons)


def check_rights(rights: SubjectRights) -> RightsVerdict:
    reasons: List[str] = []
    if not rights.access_requests_fulfilled:
        reasons.append("access-requests-unfulfilled")
    if not rights.erasure_requests_fulfilled:
        reasons.append("erasure-requests-unfulfilled")
    if not rights.portability_requests_fulfilled:
        reasons.append("portability-requests-unfulfilled")
    if not rights.response_time_compliant:
        reasons.append("response-time-noncompliant")
    return RightsVerdict(not reasons, reasons)


def score_gdpr_risk(
    operation: ComplianceOperation, processing_verdict: ProcessingVerdict,
    rights_verdict: RightsVerdict, data_breach: bool = False,
) -> GdprRisk:
    """Score a GDPR-compliance operation's risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if data_breach:
        score += 30.0
        factors.append("data-breach")
    for reason in processing_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in rights_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.transfer_mechanism_verified:
        score += 15.0
        factors.append("transfer-mechanism-unverified")
    if not operation.breach_notification_ready:
        score += 10.0
        factors.append("breach-notification-unready")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return GdprRisk(score, level, factors)


__all__ = [
    "DataProcessing",
    "SubjectRights",
    "ComplianceOperation",
    "GdprError",
    "ProcessingVerdict",
    "RightsVerdict",
    "GdprRisk",
    "check_processing",
    "check_rights",
    "score_gdpr_risk",
]
