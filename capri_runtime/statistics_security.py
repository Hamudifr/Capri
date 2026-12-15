"""S175: statistical and census-data security.

Encodes the statistics object model: census-operation integrity,
statistical-disclosure controls, tabulation integrity, and
publication review, plus statistics risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "CensusOperation",
    "DisclosureControl",
    "TabulationRecord",
    "StatisticsError",
    "CensusVerdict",
    "ControlVerdict",
    "TabulationVerdict",
    "StatisticsRisk",
    "check_census",
    "check_control",
    "check_tabulation",
    "score_statistics_risk",
]


class StatisticsError(ValueError):
    """Raised on invalid statistics-model input."""


@dataclass(frozen=True)
class CensusOperation:
    operation_id: str
    collected_securely: bool
    respondent_confidentiality_protected: bool
    audited: bool


@dataclass(frozen=True)
class DisclosureControl:
    control_id: str
    method: str
    threshold_enforced: bool
    review_approved: bool

    def __post_init__(self) -> None:
        if self.method not in ("top-coding", "suppression",
                               "rounding", "noise-addition",
                               "k-anonymity"):
            raise StatisticsError("invalid disclosure-control method")


@dataclass(frozen=True)
class TabulationRecord:
    record_id: str
    source_verified: bool
    aggregate_checked: bool
    published: bool


@dataclass(frozen=True)
class CensusVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ControlVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class TabulationVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class StatisticsRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_census(operation: CensusOperation) -> CensusVerdict:
    """Check a census operation's collection and confidentiality
    posture."""
    reasons: List[str] = []
    if not operation.collected_securely:
        reasons.append("census-collection-insecure")
    if not operation.respondent_confidentiality_protected:
        reasons.append("confidentiality-unprotected")
    if not operation.audited:
        reasons.append("census-not-audited")
    return CensusVerdict(safe=not reasons, reasons=tuple(reasons))


def check_control(control: DisclosureControl) -> ControlVerdict:
    """Check a disclosure control's threshold and review posture."""
    reasons: List[str] = []
    if not control.threshold_enforced:
        reasons.append("control-threshold-not-enforced")
    if not control.review_approved:
        reasons.append("control-not-reviewed")
    return ControlVerdict(safe=not reasons, reasons=tuple(reasons))


def check_tabulation(record: TabulationRecord) -> TabulationVerdict:
    """Check a tabulation record's source and aggregation integrity."""
    reasons: List[str] = []
    if not record.source_verified:
        reasons.append("tabulation-source-unverified")
    if not record.aggregate_checked:
        reasons.append("tabulation-aggregate-unchecked")
    if record.published and not record.aggregate_checked:
        reasons.append("tabulation-published-unverified")
    return TabulationVerdict(safe=not reasons, reasons=tuple(reasons))


def score_statistics_risk(census: CensusVerdict,
                          control: ControlVerdict,
                          tabulation: TabulationVerdict,
                          reidentification: bool) -> StatisticsRisk:
    """Score statistics risk from census, control, tabulation, and
    re-identification posture."""
    score = 0.0
    factors: List[str] = []
    if reidentification:
        score += 35.0
        factors.append("reidentification-evidence")
    if not census.safe:
        score += 30.0
        factors.extend(census.reasons)
    if not control.safe:
        score += 20.0
        factors.extend(control.reasons)
    if not tabulation.safe:
        score += 15.0
        factors.extend(tabulation.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return StatisticsRisk(score, level, tuple(factors))
