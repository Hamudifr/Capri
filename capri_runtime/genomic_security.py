"""
S178 — Genomic data and bio-sequence security.

Genomic data is uniquely identifying and immutable, so its
confidentiality, integrity, and usage-control requirements are
stricter than for ordinary health data. This module models the
security posture of genomic sequencing workflows, the verification
surfaces of sample-to-sequence provenance and sequence-data
handling, and a composite genomic-security risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class GenomicError(Exception):
    """Raised for invalid genomic-security inputs."""


@dataclass(frozen=True)
class GenomeSample:
    """A patient/donor genomic sample with identity and tracking posture."""
    sample_id: str
    donor_consent_verified: bool
    sample_access_controlled: bool
    de_identified: bool
    chain_of_custody_verified: bool


    def __post_init__(self) -> None:
        if not self.sample_id or not self.sample_id.strip():
            raise GenomicError("GenomeSample requires a sample_id")


@dataclass(frozen=True)
class SequenceRecord:
    """A sequenced read/consensus record produced from a sample."""
    sequence_id: str
    sample_linked: bool
    sequenced_by_verified_instrument: bool
    integrity_checked: bool
    access_controlled: bool


    def __post_init__(self) -> None:
        if not self.sequence_id or not self.sequence_id.strip():
            raise GenomicError("SequenceRecord requires a sequence_id")


@dataclass(frozen=True)
class GenomicOperation:
    """A genomic workflow combining a sample and its sequence records."""
    operation_id: str
    sample: GenomeSample
    sequence: SequenceRecord
    usage_scope_restricted: bool
    retention_compliant: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise GenomicError("GenomicOperation requires an operation_id")


@dataclass(frozen=True)
class SampleVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SequenceVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class GenomicRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_sample(sample: GenomeSample) -> SampleVerdict:
    reasons: List[str] = []
    if not sample.donor_consent_verified:
        reasons.append("sample-consent-unverified")
    if not sample.sample_access_controlled:
        reasons.append("sample-access-uncontrolled")
    if not sample.de_identified:
        reasons.append("sample-not-deidentified")
    if not sample.chain_of_custody_verified:
        reasons.append("sample-custody-unverified")
    return SampleVerdict(not reasons, reasons)


def check_sequence(sequence: SequenceRecord) -> SequenceVerdict:
    reasons: List[str] = []
    if not sequence.sample_linked:
        reasons.append("sequence-unlinked-sample")
    if not sequence.sequenced_by_verified_instrument:
        reasons.append("sequence-instrument-unverified")
    if not sequence.integrity_checked:
        reasons.append("sequence-integrity-unchecked")
    if not sequence.access_controlled:
        reasons.append("sequence-access-uncontrolled")
    return SequenceVerdict(not reasons, reasons)


def score_genomic_risk(
    operation: GenomicOperation, sample_verdict: SampleVerdict,
    sequence_verdict: SequenceVerdict, reidentification: bool = False,
) -> GenomicRisk:
    """Score a genomic workflow's security risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if reidentification:
        score += 35.0
        factors.append("genomic-reidentification")
    for reason in sample_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in sequence_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.usage_scope_restricted:
        score += 15.0
        factors.append("usage-scope-unrestricted")
    if not operation.retention_compliant:
        score += 10.0
        factors.append("retention-noncompliant")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return GenomicRisk(score, level, factors)


__all__ = [
    "GenomeSample",
    "SequenceRecord",
    "GenomicOperation",
    "GenomicError",
    "SampleVerdict",
    "SequenceVerdict",
    "GenomicRisk",
    "check_sample",
    "check_sequence",
    "score_genomic_risk",
]
