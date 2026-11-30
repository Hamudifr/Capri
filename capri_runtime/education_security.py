"""
S197 — Education and academic-institution security.

Schools, universities, and academic institutions manage student
records, research data, and learning systems whose integrity affects
student privacy, academic integrity, and institutional trust. This
module models the security posture of an education operation, the
verification surfaces of student records, research, and platform
handling, and a composite education-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class EducationError(Exception):
    """Raised for invalid education-security inputs."""


@dataclass(frozen=True)
class StudentRecord:
    """A student record with its confidentiality and integrity posture."""
    record_id: str
    encryption_at_rest: bool
    access_restricted: bool
    integrity_verified: bool
    audit_logged: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise EducationError("StudentRecord requires a record_id")


@dataclass(frozen=True)
class ResearchData:
    """Academic research data with its protection and provenance posture."""
    data_id: str
    access_controlled: bool
    integrity_verified: bool
    provenance_documented: bool
    data_encrypted: bool


    def __post_init__(self) -> None:
        if not self.data_id or not self.data_id.strip():
            raise EducationError("ResearchData requires a data_id")


@dataclass(frozen=True)
class EducationOperation:
    """An education workflow combining student records and research."""
    operation_id: str
    student: StudentRecord
    research: ResearchData
    learning_platform_secured: bool
    academic_integrity_checked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise EducationError("EducationOperation requires an operation_id")


@dataclass(frozen=True)
class StudentVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class ResearchVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EducationRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_student(student: StudentRecord) -> StudentVerdict:
    reasons: List[str] = []
    if not student.encryption_at_rest:
        reasons.append("student-record-unencrypted")
    if not student.access_restricted:
        reasons.append("student-record-access-unrestricted")
    if not student.integrity_verified:
        reasons.append("student-record-integrity-unverified")
    if not student.audit_logged:
        reasons.append("student-record-not-audited")
    return StudentVerdict(not reasons, reasons)


def check_research(research: ResearchData) -> ResearchVerdict:
    reasons: List[str] = []
    if not research.access_controlled:
        reasons.append("research-access-uncontrolled")
    if not research.integrity_verified:
        reasons.append("research-integrity-unverified")
    if not research.provenance_documented:
        reasons.append("research-provenance-undocumented")
    if not research.data_encrypted:
        reasons.append("research-data-unencrypted")
    return ResearchVerdict(not reasons, reasons)


def score_education_risk(
    operation: EducationOperation, student_verdict: StudentVerdict,
    research_verdict: ResearchVerdict, breach: bool = False,
) -> EducationRisk:
    """Score an education operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("student-data-breach")
    for reason in student_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in research_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.learning_platform_secured:
        score += 15.0
        factors.append("learning-platform-unsecured")
    if not operation.academic_integrity_checked:
        score += 10.0
        factors.append("academic-integrity-unchecked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return EducationRisk(score, level, factors)


__all__ = [
    "StudentRecord",
    "ResearchData",
    "EducationOperation",
    "EducationError",
    "StudentVerdict",
    "ResearchVerdict",
    "EducationRisk",
    "check_student",
    "check_research",
    "score_education_risk",
]
