"""S168: voting and election security.

Encodes the election object model: ballot integrity, voting-system
posture, registration integrity, result aggregation, and election
risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "Ballot",
    "VotingSystem",
    "RegistrationRecord",
    "VotingError",
    "BallotVerdict",
    "SystemVerdict",
    "RegistrationVerdict",
    "ElectionRisk",
    "check_ballot",
    "check_system",
    "check_registration",
    "score_election_risk",
]


class VotingError(ValueError):
    """Raised on invalid voting-model input."""


@dataclass(frozen=True)
class Ballot:
    ballot_id: str
    voter_id: str
    cast: bool
    encrypted: bool
    verifiable: bool

    def __post_init__(self) -> None:
        if not self.ballot_id:
            raise VotingError("ballot_id is required")


@dataclass(frozen=True)
class VotingSystem:
    system_id: str
    kind: str
    auditable: bool
    network_isolated: bool
    software_signed: bool

    def __post_init__(self) -> None:
        if self.kind not in ("paper", "evm", "drv", "hybrid",
                             "online-voting"):
            raise VotingError("invalid voting system kind")


@dataclass(frozen=True)
class RegistrationRecord:
    voter_id: str
    verified: bool
    unique_ballot: bool
    challenge_period_open: bool


@dataclass(frozen=True)
class BallotVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SystemVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RegistrationVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ElectionRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_ballot(ballot: Ballot) -> BallotVerdict:
    """Check a ballot's cast, encryption, and verifiability posture."""
    reasons: List[str] = []
    if ballot.cast and not ballot.encrypted:
        reasons.append("ballot-unencrypted")
    if ballot.cast and not ballot.verifiable:
        reasons.append("ballot-not-verifiable")
    return BallotVerdict(safe=not reasons, reasons=tuple(reasons))


def check_system(system: VotingSystem) -> SystemVerdict:
    """Check a voting system's auditability, isolation, and signing."""
    reasons: List[str] = []
    if not system.auditable:
        reasons.append("system-not-auditable")
    if not system.network_isolated:
        reasons.append("system-network-connected")
    if not system.software_signed:
        reasons.append("system-software-unsigned")
    if system.kind == "online-voting":
        reasons.append("online-voting-insecure")
    return SystemVerdict(safe=not reasons, reasons=tuple(reasons))


def check_registration(record: RegistrationRecord) -> RegistrationVerdict:
    """Check a registration record's verification and uniqueness."""
    reasons: List[str] = []
    if not record.verified:
        reasons.append("registration-unverified")
    if not record.unique_ballot:
        reasons.append("duplicate-ballot")
    return RegistrationVerdict(safe=not reasons, reasons=tuple(reasons))


def score_election_risk(system: SystemVerdict,
                        registration: RegistrationVerdict,
                        ballots: Tuple[BallotVerdict, ...],
                        results_tamper_evidence: bool) -> ElectionRisk:
    """Score election risk from system, registration, ballot, and
    result-tamper posture."""
    score = 0.0
    factors: List[str] = []
    if results_tamper_evidence:
        score += 30.0
        factors.append("results-tamper-evidence")
    if not system.safe:
        score += 30.0
        factors.extend(system.reasons)
    if not registration.safe:
        score += 25.0
        factors.extend(registration.reasons)
    for bv in ballots:
        if not bv.safe:
            score += 15.0
            factors.extend(bv.reasons)
            break
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return ElectionRisk(score, level, tuple(factors))
