"""Reflection retrieval index — relevance-ranked retrieval over failure lessons.

The reflection store (:mod:`.reflection_memory`) keeps bounded, scoped verbal
critiques of failed verifications, with scoped retrieval by subject, agent,
and capability. But scoped retrieval answers "show me the lessons for *this*
agent/capability" - it does not answer "which past failure lessons are most
*relevant* to this new task?" A fleet facing a new goal has no way to pull the
most applicable prior failure lessons by relevance.

Voyager (Wang et al. 2023) solves the analogous problem for skills: every
verified behavior is banked in a library indexed by the embedding of its
description, and a new task retrieves the nearest skills by semantic
similarity. The principle is reusable, persistent, retrievable memory
indexed for relevance - and it beats catastrophic forgetting because lessons
are retrieved, not overwritten.

This module adapts that pattern to failure lessons. :class:`ReflectionIndex`
wraps a :class:`.reflection_memory.ReflectionStore` (in-memory or durable)
and ranks its reflections by a **deterministic relevance score** for a query:

* **capability match** (+0.5) - the reflection's source capability equals the
  queried capability.
* **agent match** (+0.25) - the reflection's source agent equals the queried
  agent.
* **text similarity** (up to +0.25) - Jaccard token overlap between the query
  and the reflection's subject + critique text.

Ties break by recency (newer lessons first). The index is **read-only** over
the store - it never modifies it - so it can wrap any reflection store and
stays consistent with the store's bounded FIFO window. Retrieval computes
fresh from the store's current contents each call (the store is bounded, so
this is cheap), so the index never goes stale.

The index is optimized for repeated retrieval: reflection text is tokenized
once per reflection (cached by reflection id, since reflections are immutable
frozen dataclasses) and recency is computed in a single pass, so repeated
calls do not re-tokenize or re-scan. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from capri_core.validation import contains_surrogate
from .reflection_memory import Reflection, ReflectionStore


class ReflectionRetrievalError(ValueError):
    """Raised for invalid reflection-retrieval inputs."""


_TOKEN_RE = re.compile(r"[a-z0-9]+", re.UNICODE)

_MAX_QUERY = 2000
_MAX_LIMIT = 32

# Relevance-score weights (sum to at most 1.0).
_CAPABILITY_WEIGHT = 0.5
_AGENT_WEIGHT = 0.25
_TEXT_WEIGHT = 0.25


def _tokens(text: str) -> frozenset[str]:
    return frozenset(_TOKEN_RE.findall(text.lower()))


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


@dataclass(frozen=True, slots=True)
class RetrievalHit:
    """One reflection with its relevance score and matched fields."""

    reflection: Reflection
    score: float
    matched: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.reflection) is not Reflection:
            raise ReflectionRetrievalError("reflection must be a Reflection")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)) or not 0.0 <= float(self.score) <= 1.0:
            raise ReflectionRetrievalError("score must be between zero and one")
        if type(self.matched) is not tuple:
            raise ReflectionRetrievalError("matched must be a tuple")


class ReflectionIndex:
    """Relevance-ranked retrieval over a reflection store's failure lessons.

    Wraps a :class:`ReflectionStore` read-only. :meth:`retrieve` ranks the
    store's current reflections by a deterministic relevance score for a
    query (capability match, agent match, text similarity), breaking ties by
    recency. The index never modifies the store.
    """

    def __init__(self, store: ReflectionStore) -> None:
        if type(store) is not ReflectionStore:
            raise ReflectionRetrievalError("store must be a ReflectionStore")
        self._store = store
        # Token-set cache, keyed by reflection_id. Reflections are immutable
        # frozen dataclasses, so a reflection's tokens never change; caching
        # avoids re-tokenizing subject+critique text on every retrieval.
        # Bounded implicitly by the store's own FIFO window: evicted
        # reflections' cache entries simply go unused.
        self._token_cache: dict[str, frozenset[str]] = {}

    @property
    def store(self) -> ReflectionStore:
        return self._store

    def __len__(self) -> int:
        return len(self._store.all())

    @property
    def is_empty(self) -> bool:
        return len(self._store.all()) == 0

    def refresh(self) -> None:
        """No-op: retrieval computes fresh from the store each call.

        Provided for API symmetry with cache-backed indexes; the store is
        bounded, so recomputing is cheap and the index never goes stale.
        """
        return None

    def _reflection_tokens(self, reflection: Reflection) -> frozenset[str]:
        """Token set for a reflection, cached by reflection id."""
        rid = reflection.reflection_id
        cached = self._token_cache.get(rid)
        if cached is not None:
            return cached
        tokens = _tokens(reflection.subject + " " + reflection.critique)
        self._token_cache[rid] = tokens
        return tokens

    def retrieve(self, query: str, *, capability: str | None = None,
                 agent: str | None = None, limit: int = 5) -> tuple[RetrievalHit, ...]:
        """Return the most relevant reflections for ``query``, ranked.

        Each reflection is scored by capability match (+0.5), agent match
        (+0.25), and Jaccard text similarity between the query and the
        reflection's subject + critique (up to +0.25). Ties break by recency
        (newer first). Only the top ``limit`` hits are returned, ordered by
        descending score. Reflections with a zero score are included only if
        fewer than ``limit`` reflections have a positive score (so the caller
        always gets up to ``limit`` lessons, most relevant first).
        """
        if type(query) is not str or len(query) > _MAX_QUERY:
            raise ReflectionRetrievalError("query must be a bounded string")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_LIMIT:
            raise ReflectionRetrievalError("limit must be an integer from 1 through 32")
        if contains_surrogate(query):
            raise ReflectionRetrievalError("query contains invalid Unicode")

        query_tokens = _tokens(query)
        reflections = self._store.all()
        hits: list[tuple[float, int, RetrievalHit]] = []
        # Single pass: compute score and recency together. Recency is the
        # iteration index (higher index = newer, since the store appends in
        # insertion order), so ranking is O(n log n) instead of O(n^2) from
        # re-scanning. Sorting by (score, index) descending puts the newest
        # reflection first on equal scores.
        for index, reflection in enumerate(reflections):
            matched: list[str] = []
            score = 0.0
            if capability is not None and reflection.source_capability == capability:
                score += _CAPABILITY_WEIGHT
                matched.append("capability")
            if agent is not None and reflection.source_agent == agent:
                score += _AGENT_WEIGHT
                matched.append("agent")
            text_sim = _jaccard(query_tokens, self._reflection_tokens(reflection))
            if text_sim > 0.0:
                score += _TEXT_WEIGHT * text_sim
                matched.append("text")
            hits.append((score, index, RetrievalHit(
                reflection=reflection,
                score=round(score, 4),
                matched=tuple(matched),
            )))

        # Rank by score desc, then recency desc (newer = higher index first).
        ranked = sorted(hits, key=lambda h: (h[0], h[1]), reverse=True)
        positive = [h for h in ranked if h[0] > 0.0]
        chosen = positive if len(positive) >= limit else ranked
        return tuple(h[2] for h in chosen[:limit])


__all__ = [
    "ReflectionRetrievalError",
    "RetrievalHit",
    "ReflectionIndex",
]
