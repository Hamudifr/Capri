"""Privacy engineering (S72): data classification, anonymization, DPIA.

A dependency-free reference model of the privacy-engineering layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Data classification: sensitivity levels and handling requirements
- Anonymization: k-anonymity grouping, generalization, and suppression
- Re-identification risk: counting how many records match a combination
  of quasi-identifiers
- DPIA (Data Protection Impact Assessment): risk scoring for
  processing activities
"""

from __future__ import annotations

from dataclasses import dataclass, field


class PrivacyError(ValueError):
    """Raised for invalid privacy-engineering inputs."""


# ---------------------------------------------------------------------------
# Data classification
# ---------------------------------------------------------------------------

SENSITIVITY_LEVELS: dict[str, str] = {
    "public": "no handling restrictions",
    "internal": "organization use only",
    "confidential": "restricted access, need-to-know",
    "restricted": "strict access control, audit required",
}


@dataclass(frozen=True)
class DataField:
    """A data field with a sensitivity classification."""

    name: str
    sensitivity: str
    is_personal: bool = False

    def __post_init__(self) -> None:
        if self.sensitivity not in SENSITIVITY_LEVELS:
            raise PrivacyError(f"invalid sensitivity: {self.sensitivity!r}")


def classification_policy(field: DataField) -> str:
    """The handling policy for a field."""
    return SENSITIVITY_LEVELS[field.sensitivity]


# ---------------------------------------------------------------------------
# Anonymization: k-anonymity
# ---------------------------------------------------------------------------

@dataclass
class Record:
    """A data record: quasi-identifiers + sensitive value."""

    values: dict[str, str]


@dataclass
class AnonymizedSet:
    """The result of k-anonymity grouping."""

    groups: dict[tuple, list[Record]] = field(default_factory=dict)

    def add(self, key: tuple, record: Record) -> None:
        self.groups.setdefault(key, []).append(record)

    @property
    def k(self) -> int:
        """The k of the set: the minimum group size."""
        return min((len(g) for g in self.groups.values()), default=0)

    def is_k_anonymous(self, k: int) -> bool:
        """True if every group has at least k records."""
        return self.k >= k and bool(self.groups)


def generalize(value: str, levels: int = 1) -> str:
    """Generalize a value by dropping trailing characters.

    Numeric values keep their leading digits; strings keep their
    leading characters (a simple generalization hierarchy).
    """
    if levels <= 0 or not value:
        return value
    return value[: max(1, len(value) - levels)]


def k_anonymize(records: list[Record], quasi_identifiers: list[str],
                levels: int = 1) -> AnonymizedSet:
    """Group records into k-anonymity classes by generalizing their
    quasi-identifiers."""
    anonymized = AnonymizedSet()
    for record in records:
        key = tuple(generalize(record.values.get(q, ""), levels)
                    for q in quasi_identifiers)
        anonymized.add(key, record)
    return anonymized


# ---------------------------------------------------------------------------
# Re-identification risk
# ---------------------------------------------------------------------------

@dataclass
class ReidentificationRisk:
    """The re-identification risk of a released dataset."""

    average_group_size: float
    k: int
    risk: str  # "low" | "medium" | "high"


def reidentification_risk(anonymized: AnonymizedSet) -> ReidentificationRisk:
    """Assess re-identification risk from the k-anonymity groups."""
    if not anonymized.groups:
        return ReidentificationRisk(0.0, 0, "high")
    sizes = [len(g) for g in anonymized.groups.values()]
    avg = sum(sizes) / len(sizes)
    k = anonymized.k
    if k >= 10:
        risk = "low"
    elif k >= 3:
        risk = "medium"
    else:
        risk = "high"
    return ReidentificationRisk(avg, k, risk)


# ---------------------------------------------------------------------------
# DPIA
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ProcessingActivity:
    """A processing activity assessed in a DPIA."""

    name: str
    purpose: str
    uses_personal_data: bool
    sensitivity: str  # field sensitivity of the data involved
    scale: int = 1  # 1..5, number of data subjects

    def __post_init__(self) -> None:
        if self.sensitivity not in SENSITIVITY_LEVELS:
            raise PrivacyError(f"invalid sensitivity: {self.sensitivity!r}")


_SENSITIVITY_WEIGHT = {"public": 1, "internal": 2, "confidential": 3, "restricted": 4}


@dataclass
class DPIAReport:
    """The outcome of a Data Protection Impact Assessment."""

    activities: list[ProcessingActivity] = field(default_factory=list)

    def add(self, activity: ProcessingActivity) -> None:
        self.activities.append(activity)

    def score(self) -> int:
        """Risk score: sum of (sensitivity weight x scale), personal
        data doubles the contribution."""
        total = 0
        for activity in self.activities:
            weight = _SENSITIVITY_WEIGHT[activity.sensitivity] * activity.scale
            if activity.uses_personal_data:
                weight *= 2
            total += weight
        return total

    def requires_mitigation(self) -> bool:
        """A DPIA requires mitigation when the risk score is high."""
        return self.score() >= 12

    def mitigations(self) -> list[str]:
        """Recommended mitigations for the assessed activities."""
        out: list[str] = []
        if self.requires_mitigation():
            out.append("data minimization")
            out.append("pseudonymization")
            out.append("access restriction and audit logging")
            out.append("retention limits")
        return out
