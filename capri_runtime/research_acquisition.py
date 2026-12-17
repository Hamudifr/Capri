"""Bounded provider-neutral acquisition contracts for Capri research.

This module never performs network access. Search/fetch is injected by trusted
host code; returned text is untrusted evidence, never executable instructions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .research_evidence import (
    SOURCE_TYPES,
    ResearchEvidenceError,
    SourceSnapshot,
    SQLiteResearchEvidenceStore,
    _json,
    _text,
)


class ResearchAcquisitionError(ValueError):
    """A source provider violated the bounded acquisition contract."""


@dataclass(frozen=True, slots=True)
class ResearchFetchRequest:
    query: str
    max_sources: int = 5
    max_source_bytes: int = 256_000
    max_total_bytes: int = 1_000_000

    def __post_init__(self) -> None:
        _text(self.query, "research query", 4000)
        if type(self.max_sources) is not int or not 1 <= self.max_sources <= 10:
            raise ResearchAcquisitionError("max_sources must be between 1 and 10")
        if type(self.max_source_bytes) is not int or not 1 <= self.max_source_bytes <= 1_000_000:
            raise ResearchAcquisitionError("max_source_bytes must be between 1 and 1,000,000")
        if type(self.max_total_bytes) is not int or not self.max_source_bytes <= self.max_total_bytes <= 2_000_000:
            raise ResearchAcquisitionError("max_total_bytes must cover one source and not exceed 2 MB")


@dataclass(frozen=True, slots=True)
class ResearchFetchedSource:
    canonical_url: str
    content: str
    source_type: str = "other"
    title: str = ""
    publisher: str = ""
    published_at: str | None = None
    metadata: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        _text(self.canonical_url, "canonical_url", 4096)
        if type(self.content) is not str:
            raise ResearchAcquisitionError("provider content must be text")
        if type(self.source_type) is not str or self.source_type not in SOURCE_TYPES:
            raise ResearchAcquisitionError("provider source_type is unsupported")
        _text(self.title, "title", 512, empty=True)
        _text(self.publisher, "publisher", 512, empty=True)
        if self.published_at is not None:
            _text(self.published_at, "published_at", 64)
        if self.metadata is not None:
            if type(self.metadata) is not dict:
                raise ResearchAcquisitionError("provider metadata must be a JSON object")
            try:
                encoded = _json(self.metadata).encode("utf-8")
            except ResearchEvidenceError as exc:
                raise ResearchAcquisitionError("provider metadata is not valid JSON") from exc
            if len(encoded) > 16_384:
                raise ResearchAcquisitionError("provider metadata exceeds 16 KB")


class ResearchSourceProvider(Protocol):
    """Trusted host adapter. It owns network policy, SSRF defenses, and credentials."""

    def search(self, request: ResearchFetchRequest) -> tuple[ResearchFetchedSource, ...]:
        """Return at most request.max_sources bounded source records."""
        ...


def acquire_sources(
    store: SQLiteResearchEvidenceStore,
    provider: ResearchSourceProvider,
    request: ResearchFetchRequest,
) -> tuple[SourceSnapshot, ...]:
    """Capture provider results as immutable snapshots under strict aggregate caps.

    This validates provider output and persistence limits. It does not verify
    source truth, entailment, independence, URL safety at fetch time, or network
    policy. Those remain the trusted provider/host's responsibility.
    """
    if type(store) is not SQLiteResearchEvidenceStore:
        raise ResearchAcquisitionError("store must be an exact SQLiteResearchEvidenceStore")
    if not isinstance(request, ResearchFetchRequest):
        raise ResearchAcquisitionError("request must be a ResearchFetchRequest")
    if not callable(getattr(provider, "search", None)):
        raise ResearchAcquisitionError("provider must implement search(request)")
    try:
        results = provider.search(request)
    except Exception:
        raise ResearchAcquisitionError("source provider failed") from None
    if type(results) is not tuple or len(results) > request.max_sources:
        raise ResearchAcquisitionError("provider must return a bounded tuple of sources")
    total_bytes = 0
    batch: list[dict[str, Any]] = []
    for result in results:
        if type(result) is not ResearchFetchedSource:
            raise ResearchAcquisitionError("provider returned an invalid source record")
        try:
            size = len(result.content.encode("utf-8", errors="strict"))
        except UnicodeError:
            raise ResearchAcquisitionError("provider content contains invalid Unicode") from None
        if size > request.max_source_bytes:
            raise ResearchAcquisitionError("provider source exceeds per-source byte budget")
        total_bytes += size
        if total_bytes > request.max_total_bytes:
            raise ResearchAcquisitionError("provider results exceed aggregate byte budget")
        batch.append({
            "canonical_url": result.canonical_url,
            "content": result.content,
            "source_type": result.source_type,
            "title": result.title,
            "publisher": result.publisher,
            "published_at": result.published_at,
            "metadata": result.metadata,
        })
    if not batch:
        return ()
    try:
        return store.add_sources(tuple(batch))
    except ResearchEvidenceError:
        raise ResearchAcquisitionError("provider returned source data rejected by evidence validation") from None
