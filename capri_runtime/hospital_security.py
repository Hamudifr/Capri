"""
S196 — Hospital and healthcare-organization security.

Hospitals and healthcare organizations manage patient records, medical
devices, and clinical workflows whose integrity affects patient safety,
privacy, and care continuity. This module models the security posture
of a hospital operation, the verification surfaces of patient records,
medical devices, and facility handling, and a composite hospital-
security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class HospitalError(Exception):
    """Raised for invalid hospital-security inputs."""


@dataclass(frozen=True)
class PatientRecord:
    """A patient medical record with its confidentiality posture."""
    record_id: str
    encryption_at_rest: bool
    access_restricted: bool
    access_audited: bool
    integrity_verified: bool


    def __post_init__(self) -> None:
        if not self.record_id or not self.record_id.strip():
            raise HospitalError("PatientRecord requires a record_id")


@dataclass(frozen=True)
class MedicalDevice:
    """A connected medical device with its operational posture."""
    device_id: str
    firmware_verified: bool
    access_controlled: bool
    network_isolated: bool
    data_encrypted: bool


    def __post_init__(self) -> None:
        if not self.device_id or not self.device_id.strip():
            raise HospitalError("MedicalDevice requires a device_id")


@dataclass(frozen=True)
class HospitalOperation:
    """A hospital workflow combining patient records and devices."""
    operation_id: str
    record: PatientRecord
    device: MedicalDevice
    clinical_workflow_verified: bool
    staff_credentials_verified: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise HospitalError("HospitalOperation requires an operation_id")


@dataclass(frozen=True)
class RecordVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DeviceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class HospitalRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_record(record: PatientRecord) -> RecordVerdict:
    reasons: List[str] = []
    if not record.encryption_at_rest:
        reasons.append("patient-record-unencrypted")
    if not record.access_restricted:
        reasons.append("patient-record-access-unrestricted")
    if not record.access_audited:
        reasons.append("patient-record-not-audited")
    if not record.integrity_verified:
        reasons.append("patient-record-integrity-unverified")
    return RecordVerdict(not reasons, reasons)


def check_device(device: MedicalDevice) -> DeviceVerdict:
    reasons: List[str] = []
    if not device.firmware_verified:
        reasons.append("device-firmware-unverified")
    if not device.access_controlled:
        reasons.append("device-access-uncontrolled")
    if not device.network_isolated:
        reasons.append("device-network-unisolated")
    if not device.data_encrypted:
        reasons.append("device-data-unencrypted")
    return DeviceVerdict(not reasons, reasons)


def score_hospital_risk(
    operation: HospitalOperation, record_verdict: RecordVerdict,
    device_verdict: DeviceVerdict, breach: bool = False,
) -> HospitalRisk:
    """Score a hospital operation's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if breach:
        score += 30.0
        factors.append("patient-data-breach")
    for reason in record_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in device_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.clinical_workflow_verified:
        score += 15.0
        factors.append("clinical-workflow-unverified")
    if not operation.staff_credentials_verified:
        score += 10.0
        factors.append("staff-credentials-unverified")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return HospitalRisk(score, level, factors)


__all__ = [
    "PatientRecord",
    "MedicalDevice",
    "HospitalOperation",
    "HospitalError",
    "RecordVerdict",
    "DeviceVerdict",
    "HospitalRisk",
    "check_record",
    "check_device",
    "score_hospital_risk",
]
