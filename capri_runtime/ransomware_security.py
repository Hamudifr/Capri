"""Ransomware defense (S140): incident modeling, encryption
progression, exfiltration signals, recovery checks, and ransomware
risk scoring.

A dependency-free reference model of the ransomware-defense layer,
encoded as tested primitives (stdlib only) so it can be trained
against offline.

Covers:
- Ransomware incidents: attacker, encryption scope, and demands
- Encryption progression: files encrypted vs total exposure
- Exfiltration signals: data stolen before/alongside encryption
- Recovery posture: backup availability, immutability, and tested
  restores
- Recovery verdicts: expected recovery time and feasibility
- Ransomware risk scoring: encryption, exfiltration, and recovery
  factors
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "RansomwareError",
    "RansomwareIncident",
    "EncryptionReport",
    "RecoveryPosture",
    "RecoveryVerdict",
    "assess_recovery",
    "ExfiltrationVerdict",
    "check_exfiltration",
    "RansomwareRisk",
    "score_ransomware_risk"
]


class RansomwareError(Exception):
    """Raised on invalid ransomware-defense inputs."""


@dataclass
class RansomwareIncident:
    """A ransomware incident."""

    incident_id: str
    attacker: str = "unknown"
    encryption_started: bool = True
    double_extortion: bool = False
    demanded_ransom: float = 0.0

    def __post_init__(self) -> None:
        if not self.incident_id:
            raise RansomwareError("incident requires an id")


@dataclass
class EncryptionReport:
    """Progress of encryption across a victim estate."""

    files_total: int = 0
    files_encrypted: int = 0

    def __post_init__(self) -> None:
        if self.files_encrypted > self.files_total:
            raise RansomwareError("encrypted files exceed total")

    @property
    def progress(self) -> float:
        if self.files_total <= 0:
            return 0.0
        return self.files_encrypted / self.files_total


@dataclass
class RecoveryPosture:
    """Backup and recovery posture of the victim."""

    backups_available: bool = False
    backups_immutable: bool = False
    last_restore_tested: float = 0.0   # days since last tested restore
    rpo_hours: float = 24.0            # recovery point objective
    rto_hours: float = 72.0            # recovery time objective


@dataclass
class RecoveryVerdict:
    """Result of a recovery assessment."""

    recoverable: bool
    expected_rto_hours: float
    reasons: list[str] = field(default_factory=list)


def assess_recovery(report: EncryptionReport,
                    posture: RecoveryPosture) -> RecoveryVerdict:
    """Assess ransomware recovery feasibility from backup posture."""
    reasons: list[str] = []
    expected_rto = posture.rto_hours
    if not posture.backups_available:
        return RecoveryVerdict(False, expected_rto,
                               ["no-backups-available"])
    if not posture.backups_immutable:
        reasons.append("backups-not-immutable")
        expected_rto += 12.0
    if posture.last_restore_tested > 30.0:
        reasons.append("restore-not-recently-tested")
        expected_rto += 12.0
    if report.progress >= 1.0 and posture.rpo_hours > 4.0:
        reasons.append("widespread-encryption")
        expected_rto += 12.0
    return RecoveryVerdict(True, expected_rto, reasons)


@dataclass
class ExfiltrationVerdict:
    """Result of an exfiltration check."""

    exfiltrated: bool
    data_stolen: bool = False
    reasons: list[str] = field(default_factory=list)


def check_exfiltration(incident: RansomwareIncident,
                       stolen_gb: float = 0.0) -> ExfiltrationVerdict:
    """Check for data exfiltration alongside ransomware."""
    reasons: list[str] = []
    data_stolen = stolen_gb > 0.0
    if data_stolen:
        reasons.append("data-stolen")
    if incident.double_extortion:
        reasons.append("double-extortion-demand")
    if not reasons:
        return ExfiltrationVerdict(False, False, ["no-exfiltration"])
    return ExfiltrationVerdict(True, data_stolen, reasons)


@dataclass
class RansomwareRisk:
    """A ransomware-risk assessment."""

    score: float
    level: str
    factors: list[str] = field(default_factory=list)


def score_ransomware_risk(incident: RansomwareIncident,
                          report: EncryptionReport,
                          exfiltration: ExfiltrationVerdict,
                          recovery: RecoveryVerdict) -> RansomwareRisk:
    """Score ransomware risk from encryption, exfiltration, and recovery."""
    score = 0.0
    factors: list[str] = []
    if report.progress >= 0.8:
        score += 35.0
        factors.append("high-encryption-progress")
    elif report.progress >= 0.4:
        score += 20.0
        factors.append("significant-encryption-progress")
    if exfiltration.exfiltrated:
        score += 30.0
        factors.extend(exfiltration.reasons)
    if not recovery.recoverable:
        score += 35.0
        factors.extend(recovery.reasons)
    elif recovery.expected_rto_hours > 84.0:
        score += 15.0
        factors.append("slow-expected-recovery")
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return RansomwareRisk(score, level, factors)
