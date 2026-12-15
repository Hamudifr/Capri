"""
S221 — Retrieval-augmented generation (RAG) engineering.

RAG grounds a language model on retrieved context: document chunking,
an embedding-backed index, retrieval with top-k, optional reranking,
and grounded generation with citations. This module models the
engineering posture of a RAG query, the verification surfaces of
document chunks and the retrieval index, and a composite RAG-engineering
risk score.

Dependency-free, stdlib-only; deterministic and side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


class RagError(Exception):
    """Raised for invalid RAG-engineering inputs."""


@dataclass(frozen=True)
class DocumentChunk:
    """A retrieved document chunk with its quality posture."""
    chunk_id: str
    text_present: bool
    metadata_attached: bool
    chunk_size_valid: bool
    overlap_configured: bool


    def __post_init__(self) -> None:
        if not self.chunk_id or not self.chunk_id.strip():
            raise RagError("DocumentChunk requires a chunk_id")


@dataclass(frozen=True)
class RetrievalIndex:
    """A retrieval index with its construction and coverage posture."""
    index_id: str
    embeddings_built: bool
    index_searchable: bool
    freshness_verified: bool
    reranker_enabled: bool


    def __post_init__(self) -> None:
        if not self.index_id or not self.index_id.strip():
            raise RagError("RetrievalIndex requires an index_id")


@dataclass(frozen=True)
class RagQuery:
    """A RAG query combining a chunk and an index."""
    query_id: str
    chunk: DocumentChunk
    index: RetrievalIndex
    top_k_valid: bool
    grounding_cited: bool


    def __post_init__(self) -> None:
        if not self.query_id or not self.query_id.strip():
            raise RagError("RagQuery requires a query_id")


@dataclass(frozen=True)
class ChunkVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class IndexVerdict:
    safe: bool
    reasons: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RagRisk:
    score: float
    level: str
    factors: List[str] = field(default_factory=list)


def check_chunk(chunk: DocumentChunk) -> ChunkVerdict:
    reasons: List[str] = []
    if not chunk.text_present:
        reasons.append("chunk-text-missing")
    if not chunk.metadata_attached:
        reasons.append("chunk-metadata-missing")
    if not chunk.chunk_size_valid:
        reasons.append("chunk-size-invalid")
    if not chunk.overlap_configured:
        reasons.append("chunk-overlap-unconfigured")
    return ChunkVerdict(not reasons, reasons)


def check_index(index: RetrievalIndex) -> IndexVerdict:
    reasons: List[str] = []
    if not index.embeddings_built:
        reasons.append("embeddings-not-built")
    if not index.index_searchable:
        reasons.append("index-not-searchable")
    if not index.freshness_verified:
        reasons.append("index-stale")
    if not index.reranker_enabled:
        reasons.append("reranker-disabled")
    return IndexVerdict(not reasons, reasons)


def score_rag_risk(
    query: RagQuery, chunk_verdict: ChunkVerdict,
    index_verdict: IndexVerdict, retrieval_failure: bool = False,
) -> RagRisk:
    """Score a RAG query's engineering risk (0-100)."""
    score = 0.0
    factors: List[str] = []
    if retrieval_failure:
        score += 30.0
        factors.append("retrieval-failure")
    for reason in chunk_verdict.reasons:
        score += 20.0
        factors.append(reason)
    for reason in index_verdict.reasons:
        score += 20.0
        factors.append(reason)
    if not query.top_k_valid:
        score += 15.0
        factors.append("top-k-invalid")
    if not query.grounding_cited:
        score += 10.0
        factors.append("grounding-uncited")
    score = min(score, 100.0)
    if score >= 70.0:
        level = "critical"
    elif score >= 40.0:
        level = "high"
    elif score >= 20.0:
        level = "medium"
    else:
        level = "low"
    return RagRisk(score, level, factors)


__all__ = [
    "DocumentChunk",
    "RetrievalIndex",
    "RagQuery",
    "RagError",
    "ChunkVerdict",
    "IndexVerdict",
    "RagRisk",
    "check_chunk",
    "check_index",
    "score_rag_risk",
]
