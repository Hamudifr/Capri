"""
S199 — Labor and workplace security.

Workplaces manage employee records, HR systems, and physical
employment environments whose integrity affects employee privacy,
workplace safety, and organizational trust. This module models the
security posture of a labor/workplace operation, the verification
surfaces of employee records, HR systems, and workplace handling, and
a composite labor-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class LaborError(Exception):
    """Raised for invalid labor-security inputs."""


@dataclass(frozen=True)
class EmployeeRecord:
    """An employee HR record with its confidentiality posture."""
    record_id: str
    encryption_at_rest: bool
    access_restricted: bool
    integrity_verified: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise LaborError("EmployeeRecord requires a record_id")


@dataclass(frozen=True)
class WorkplaceEnvironment:
    """A physical/digital workplace with its safety and access posture."""
    workplace_id: str
    access_controlled: bool
    safety_systems_verified: bool
    systems_access_controlled: bool
    monitoring_compliant: bool


    def __post_init__(self) -> None:
        if not self.workplace_id or not self.workplace_id.strip():
            raise LaborError("WorkplaceEnvironment requires a workplace_id")


@dataclass(frozen=True)
class LaborOperation:
    """A labor workflow combining an employee record and workplace."""
    operation_id: str
    employee: EmployeeRecord
    workplace: WorkplaceEnvironment
    hr_system_secured: bool
    policy_compliance_audited: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise LaborError("LaborOperation requires an operation_id")


@dataclass(frozen=True)
class EmployeeVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class WorkplaceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LaborRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_employee(employee: EmployeeRecord) -> EmployeeVerdict:
    reasons: List[str] = []
    if not employee.encryption_at_rest:
        reasons.append("employee-record-unencrypted")
    if not employee.access_restricted:
        reasons.append("employee-record-access-unrestricted")
    if not employee.integrity_verified:
        reasons.append("employee-record-integrity-unverified")
    if not employee.audit_logged:
        reasons.append("employee-record-not-audited")
    return EmployeeVerdict(not reasons, reasons)


def check_workplace(workplace: WorkplaceEnvironment) -> WorkplaceVerdict:
    reasons: List[str] = []
    if not workplace.access_controlled:
        reasons.append("workplace-access-uncontrolled")
    if not workplace.safety_systems_verified:
        reasons.append("workplace-safety-unverified")
    if not workplace.systems_access_controlled:
        reasons.append("workplace-systems-uncontrolled")
    if not workplace.monitoring_compliant:
        reasons.append("workplace-monitoring-noncompliant")
    return WorkplaceVerdict(not reasons, reasons)


def score_labor_risk(
    operation: LaborOperation, employee_verdict: EmployeeVerdict,
    workplace_verdict: WorkplaceVerdict, breach: bool = False,
) -> LaborRisk:
    """Score a labor operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("employee-data-breach")
    for reason in employee_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in workplace_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.hr_system_secured:
        score += 15.0
        factors.append("hr-system-unsecured")
    if not operation.policy_compliance_audited:
        score += 10.0
        factors.append("policy-compliance-unaudited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return LaborRisk(score, level, factors)


__all__ = [
    "EmployeeRecord",
    "WorkplaceEnvironment",
    "LaborOperation",
    "LaborError",
    "EmployeeVerdict",
    "WorkplaceVerdict",
    "LaborRisk",
    "check_employee",
    "check_workplace",
    "score_labor_risk",
]
