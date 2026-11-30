"""
S223 — Embedding and vector-search engineering.

Embedding engineering maps text to vectors and serves similarity
search over them: embedding-model configuration, vector-index
construction, similarity queries, and nearest-neighbor search. This
module models the engineering posture of an embedding operation, the
verification surfaces of the embedding model and the vector index, and
a composite embedding-engineering risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class EmbeddingError(Exception):
    """Raised for invalid embedding-engineering inputs."""


@dataclass(frozen=True)
class EmbeddingModel:
    """An embedding model with its configuration posture."""
    model_id: str
    dimension_valid: bool
    normalization_enabled: bool
    batching_configured: bool
    quality_verified: bool


    def __post_init__(self) -> None:
        if not self.model_id or not self.model_id.strip():
            raise EmbeddingError("EmbeddingModel requires a model_id")


@dataclass(frozen=True)
class VectorIndex:
    """A vector index with its construction and search posture."""
    index_id: str
    vectors_indexed: bool
    searchable: bool
    recall_verified: bool
    distance_metric_set: bool


    def __post_init__(self) -> None:
        if not self.index_id or not self.index_id.strip():
            raise EmbeddingError("VectorIndex requires an index_id")


@dataclass(frozen=True)
class SimilarityQuery:
    """A similarity query combining a model and an index."""
    query_id: str
    model: EmbeddingModel
    index: VectorIndex
    top_k_valid: bool
    results_normalized: bool


    def __post_init__(self) -> None:
        if not self.query_id or not self.query_id.strip():
            raise EmbeddingError("SimilarityQuery requires a query_id")


@dataclass(frozen=True)
class ModelVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class VectorIndexVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EmbeddingRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_model(model: EmbeddingModel) -> ModelVerdict:
    reasons: List[str] = []
    if not model.dimension_valid:
        reasons.append("dimension-invalid")
    if not model.normalization_enabled:
        reasons.append("normalization-disabled")
    if not model.batching_configured:
        reasons.append("batching-unconfigured")
    if not model.quality_verified:
        reasons.append("quality-unverified")
    return ModelVerdict(not reasons, reasons)


def check_index(index: VectorIndex) -> VectorIndexVerdict:
    reasons: List[str] = []
    if not index.vectors_indexed:
        reasons.append("vectors-not-indexed")
    if not index.searchable:
        reasons.append("index-not-searchable")
    if not index.recall_verified:
        reasons.append("recall-unverified")
    if not index.distance_metric_set:
        reasons.append("distance-metric-unset")
    return VectorIndexVerdict(not reasons, reasons)


def score_embedding_risk(
    query: SimilarityQuery, model_verdict: ModelVerdict,
    index_verdict: VectorIndexVerdict, degradation: bool = False,
) -> EmbeddingRisk:
    """Score an embedding query's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if degradation:
        score += 30.0
        factors.append("embedding-degradation")
    for reason in model_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in index_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not query.top_k_valid:
        score += 15.0
        factors.append("top-k-invalid")
    if not query.results_normalized:
        score += 10.0
        factors.append("results-unnormalized")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return EmbeddingRisk(score, level, factors)


__all__ = [
    "EmbeddingModel",
    "VectorIndex",
    "SimilarityQuery",
    "EmbeddingError",
    "ModelVerdict",
    "VectorIndexVerdict",
    "EmbeddingRisk",
    "check_model",
    "check_index",
    "score_embedding_risk",
]
