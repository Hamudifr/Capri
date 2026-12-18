"""
S226 — AI skills and capability-formation engineering.

AI skills engineering models how an agent acquires, composes, and
chains capabilities into reusable skills and self-improvement loops:
skill definitions, a skill library, and skill acquisition. This module
models the engineering posture of a skill-formation operation, the
verification surfaces of a skill definition and a skill library, and a
composite skills-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class AiSkillsError(Exception):
    """Raised for invalid AI-skills-engineering inputs."""


@dataclass(frozen=True)
class SkillDefinition:
    """A skill definition with its specification and safety posture."""
    skill_id: str
    capability_specified: bool
    inputs_documented: bool
    outputs_documented: bool
    safety_assessed: bool


    def __post_init__(self) -> None:
        if not self.skill_id or not self.skill_id.strip():
            raise AiSkillsError("SkillDefinition requires a skill_id")


@dataclass(frozen=True)
class SkillLibrary:
    """A skill library with its organization and access posture."""
    library_id: str
    skills_catalogued: bool
    composition_supported: bool
    retrieval_verified: bool
    version_controlled: bool


    def __post_init__(self) -> None:
        if not self.library_id or not self.library_id.strip():
            raise AiSkillsError("SkillLibrary requires a library_id")


@dataclass(frozen=True)
class SkillAcquisition:
    """A skill-acquisition workflow combining a definition and a library."""
    acquisition_id: str
    skill: SkillDefinition
    library: SkillLibrary
    practice_verified: bool
    composition_tested: bool


    def __post_init__(self) -> None:
        if not self.acquisition_id or not self.acquisition_id.strip():
            raise AiSkillsError("SkillAcquisition requires an acquisition_id")


@dataclass(frozen=True)
class SkillVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class LibraryVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class SkillsRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_skill(skill: SkillDefinition) -> SkillVerdict:
    reasons: List[str] = []
    if not skill.capability_specified:
        reasons.append("capability-unspecified")
    if not skill.inputs_documented:
        reasons.append("inputs-undocumented")
    if not skill.outputs_documented:
        reasons.append("outputs-undocumented")
    if not skill.safety_assessed:
        reasons.append("safety-unassessed")
    return SkillVerdict(not reasons, reasons)


def check_library(library: SkillLibrary) -> LibraryVerdict:
    reasons: List[str] = []
    if not library.skills_catalogued:
        reasons.append("skills-uncatalogued")
    if not library.composition_supported:
        reasons.append("composition-unsupported")
    if not library.retrieval_verified:
        reasons.append("retrieval-unverified")
    if not library.version_controlled:
        reasons.append("version-uncontrolled")
    return LibraryVerdict(not reasons, reasons)


def score_skills_risk(
    acquisition: SkillAcquisition, skill_verdict: SkillVerdict,
    library_verdict: LibraryVerdict, degradation: bool = False,
) -> SkillsRisk:
    """Score a skill-acquisition operation's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degradation:
        score += 30.0
        factors.append("skill-degradation")
    for reason in skill_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in library_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not acquisition.practice_verified:
        score += 15.0
        factors.append("practice-unverified")
    if not acquisition.composition_tested:
        score += 10.0
        factors.append("composition-untested")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return SkillsRisk(score, level, factors)


__all__ = [
    "SkillDefinition",
    "SkillLibrary",
    "SkillAcquisition",
    "AiSkillsError",
    "SkillVerdict",
    "LibraryVerdict",
    "SkillsRisk",
    "check_skill",
    "check_library",
    "score_skills_risk",
]
