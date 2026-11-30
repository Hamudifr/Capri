"""S174: chemical, biological, and clinical-trial security.

Encodes the bio-domain object model: hazardous-agent accountability,
bio-sample chain of custody, clinical-trial data integrity,
laboratory access posture, and bio risk scoring.

Dependency-free (stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

__all__ = [
    "HazardousAgent",
    "BioSample",
    "ClinicalTrial",
    "BioError",
    "AgentVerdict",
    "SampleVerdict",
    "TrialVerdict",
    "BioRisk",
    "check_agent",
    "check_sample",
    "check_trial",
    "score_bio_risk",
]


class BioError(ValueError):
    """Raised on invalid bio-model input."""


@dataclass(frozen=True)
class HazardousAgent:
    agent_id: str
    category: str
    accounted: bool
    access_controlled: bool
    inventory_matches: bool

    def __post_init__(self) -> None:
        if self.category not in ("chemical", "biological",
                                 "toxin", "radiological-nonnuclear"):
            raise BioError("invalid hazardous agent category")


@dataclass(frozen=True)
class BioSample:
    sample_id: str
    chain_of_custody_verified: bool
    transport_sealed: bool
    storage_temperature_ok: bool


@dataclass(frozen=True)
class ClinicalTrial:
    trial_id: str
    data_integrity_checked: bool
    participant_consent_verified: bool
    results_locked: bool


@dataclass(frozen=True)
class AgentVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SampleVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class TrialVerdict:
    safe: bool
    reasons: Tuple[str, ...] = ()


@dataclass(frozen=True)
class BioRisk:
    score: float
    level: str
    factors: Tuple[str, ...] = ()


def check_agent(agent: HazardousAgent) -> AgentVerdict:
    """Check a hazardous agent's accountability and access posture."""
    reasons: List[str] = []
    if not agent.accounted:
        reasons.append("agent-unaccounted")
    if not agent.access_controlled:
        reasons.append("agent-access-uncontrolled")
    if not agent.inventory_matches:
        reasons.append("agent-inventory-mismatch")
    return AgentVerdict(safe=not reasons, reasons=tuple(reasons))


def check_sample(sample: BioSample) -> SampleVerdict:
    """Check a bio-sample's chain-of-custody and transport posture."""
    reasons: List[str] = []
    if not sample.chain_of_custody_verified:
        reasons.append("custody-unverified")
    if not sample.transport_sealed:
        reasons.append("transport-unsealed")
    if not sample.storage_temperature_ok:
        reasons.append("storage-temperature-failure")
    return SampleVerdict(safe=not reasons, reasons=tuple(reasons))


def check_trial(trial: ClinicalTrial) -> TrialVerdict:
    """Check a clinical trial's data-integrity and consent posture."""
    reasons: List[str] = []
    if not trial.data_integrity_checked:
        reasons.append("trial-data-integrity-unchecked")
    if not trial.participant_consent_verified:
        reasons.append("trial-consent-unverified")
    if not trial.results_locked:
        reasons.append("trial-results-unlocked")
    return TrialVerdict(safe=not reasons, reasons=tuple(reasons))


def score_bio_risk(agent: AgentVerdict,
                   sample: SampleVerdict,
                   trial: TrialVerdict,
                   agent_diversion: bool) -> BioRisk:
    """Score bio risk from agent, sample, trial, and diversion
    posture."""
    score = 0.0
    factors: List[str] = []
    if agent_diversion:
        score += 35.0
        factors.append("agent-diversion")
    if not agent.safe:
        score += 30.0
        factors.extend(agent.reasons)
    if not sample.safe:
        score += 20.0
        factors.extend(sample.reasons)
    if not trial.safe:
        score += 15.0
        factors.extend(trial.reasons)
    score = min(score, 100.0)
    if score >= 70:
        level = "critical"
    elif score >= 40:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"
    return BioRisk(score, level, tuple(factors))
