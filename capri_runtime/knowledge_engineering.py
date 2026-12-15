"""
S235 — Knowledge engineering.

Knowledge engineering builds and maintains the structured knowledge
(ontologies, knowledge graphs, curated corpora) that AI systems reason
over: schema design, entity resolution, curation, and freshness. This
module models the engineering posture of an ontology spec and a
knowledge base, and a composite knowledge-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class KnowledgeEngineeringError(Exception):
    """Raised for invalid knowledge-engineering inputs."""


@dataclass(frozen=True)
class OntologySpec:
    """An ontology specification with its design and coverage posture."""
    ontology_id: str
    classes_defined: bool
    relations_defined: bool
    constraints_defined: bool
    versioned: bool


    def __post_init__(self) -> None:
        if not self.ontology_id or not self.ontology_id.strip():
            raise KnowledgeEngineeringError("OntologySpec requires an ontology_id")


@dataclass(frozen=True)
class KnowledgeBase:
    """A knowledge base with its curation and freshness posture."""
    base_id: str
    entries_curated: bool
    entities_resolved: bool
    freshness_verified: bool
    retrieval_indexed: bool


    def __post_init__(self) -> None:
        if not self.base_id or not self.base_id.strip():
            raise KnowledgeEngineeringError("KnowledgeBase requires a base_id")


@dataclass(frozen=True)
class KnowledgeOperation:
    """A knowledge operation combining an ontology and a knowledge base."""
    operation_id: str
    ontology: OntologySpec
    base: KnowledgeBase
    consistency_checked: bool
    provenance_tracked: bool


    def __post_init__(self) -> None:
        if not self.operation_id or not self.operation_id.strip():
            raise KnowledgeEngineeringError("KnowledgeOperation requires an operation_id")


@dataclass(frozen=True)
class OntologyVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class KnowledgeBaseVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class KnowledgeRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_ontology(ontology: OntologySpec) -> OntologyVerdict:
    reasons: List[str] = []
    if not ontology.classes_defined:
        reasons.append("classes-undefined")
    if not ontology.relations_defined:
        reasons.append("relations-undefined")
    if not ontology.constraints_defined:
        reasons.append("constraints-undefined")
    if not ontology.versioned:
        reasons.append("ontology-unversioned")
    return OntologyVerdict(not reasons, reasons)


def check_knowledge_base(base: KnowledgeBase) -> KnowledgeBaseVerdict:
    reasons: List[str] = []
    if not base.entries_curated:
        reasons.append("entries-uncurated")
    if not base.entities_resolved:
        reasons.append("entities-unresolved")
    if not base.freshness_verified:
        reasons.append("freshness-unverified")
    if not base.retrieval_indexed:
        reasons.append("retrieval-unindexed")
    return KnowledgeBaseVerdict(not reasons, reasons)


def score_knowledge_risk(
    operation: KnowledgeOperation, ontology_verdict: OntologyVerdict,
    base_verdict: KnowledgeBaseVerdict, inconsistent: bool = False,
) -> KnowledgeRisk:
    """Score a knowledge-operation engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if inconsistent:
        score += 30.0
        factors.append("knowledge-inconsistency")
    for reason in ontology_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in base_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not operation.consistency_checked:
        score += 15.0
        factors.append("consistency-unchecked")
    if not operation.provenance_tracked:
        score += 10.0
        factors.append("provenance-untracked")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return KnowledgeRisk(score, level, factors)


__all__ = [
    "OntologySpec",
    "KnowledgeBase",
    "KnowledgeOperation",
    "KnowledgeEngineeringError",
    "OntologyVerdict",
    "KnowledgeBaseVerdict",
    "KnowledgeRisk",
    "check_ontology",
    "check_knowledge_base",
    "score_knowledge_risk",
]
