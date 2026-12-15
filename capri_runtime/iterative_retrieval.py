"""Iterative retrieval — progressive multi-pass refinement of retrieval.

The reflection index (:mod:`.reflection_index`) does single-pass retrieval:
one query, one ranked result. That works when the query is well-formed, but a
fleet learning from its own history faces the same context problem ECC's
iterative-retrieval pattern solves: an agent often does not know *what* it
needs to retrieve until it sees the first results. A single broad pass may
miss the most relevant lessons, or include tangential ones that crowd out the
real matches.

ECC's iterative-retrieval pattern (affaan-m/ECC) solves this with a bounded
4-phase loop that **progressively refines** retrieval:

* **DISPATCH** - run the current query to gather candidate lessons.
* **EVALUATE** - score each candidate's relevance (high / medium / low).
* **REFINE** - expand the query with terms from high-relevance hits, exclude
  low-relevance hits, and target identified gaps.
* **LOOP** - repeat (max cycles), stopping once enough high-relevance lessons
  are found.

The principles: start broad and narrow progressively; track what is missing;
stop at "good enough" (a few high-relevance lessons beat many mediocre ones);
exclude confidently.

This module adapts that pattern to Capri. :class:`IterativeRetriever` wraps a
:class:`.reflection_index.ReflectionIndex` and runs the DISPATCH-EVALUATE-
REFINE-LOOP cycle: the first cycle dispatches the original query; each cycle's
high-relevance hits contribute terms to refine the next cycle's query, and
low-relevance hits are excluded so they cannot crowd the results again. It
stops early when enough high-relevance lessons are gathered, or after
``max_cycles``. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re

from capri_core.validation import contains_surrogate
from .reflection_index import ReflectionIndex, RetrievalHit


class IterativeRetrievalError(ValueError):
    """Raised for invalid iterative-retrieval inputs."""


_TOKEN_RE = re.compile(r"[a-z0-9]+", re.UNICODE)

_MAX_QUERY = 2000
_MAX_CYCLES = 5

# Relevance band boundaries. Calibrated to the reflection index's score
# scale: a capability match alone scores 0.5, so "high" means a capability
# match (with text overlap pushing higher). "Low" is well below a capability
# match, i.e. a tangential hit with negligible text overlap.
HIGH_THRESHOLD = 0.5
MID_THRESHOLD = 0.4


def _tokens(text: str) -> frozenset[str]:
    return frozenset(_TOKEN_RE.findall(text.lower()))


class IterativeRetriever:
    """Progressive multi-pass refinement over a reflection index.

    Wraps a :class:`ReflectionIndex` and runs the DISPATCH-EVALUATE-REFINE-
    LOOP cycle: each cycle retrieves with the current query, evaluates
    relevance, refines the query from high-relevance hits, and excludes
    low-relevance hits. Stops early when enough high-relevance lessons are
    gathered, or after ``max_cycles``.
    """

    def __init__(self, index: ReflectionIndex, *, max_cycles: int = 3,
                 high_threshold: float = HIGH_THRESHOLD,
                 mid_threshold: float = MID_THRESHOLD,
                 sufficient: int = 3) -> None:
        if type(index) is not ReflectionIndex:
            raise IterativeRetrievalError("index must be a ReflectionIndex")
        if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or not 1 <= max_cycles <= _MAX_CYCLES:
            raise IterativeRetrievalError("max_cycles must be an integer from 1 through 5")
        if not 0.0 <= high_threshold <= 1.0:
            raise IterativeRetrievalError("high_threshold must be between zero and one")
        if not 0.0 <= mid_threshold <= 1.0:
            raise IterativeRetrievalError("mid_threshold must be between zero and one")
        if isinstance(sufficient, bool) or not isinstance(sufficient, int) or not 1 <= sufficient <= 32:
            raise IterativeRetrievalError("sufficient must be an integer from 1 through 32")
        self._index = index
        self._max_cycles = max_cycles
        self._high_threshold = high_threshold
        self._mid_threshold = mid_threshold
        self._sufficient = sufficient

    @property
    def index(self) -> ReflectionIndex:
        return self._index

    def retrieve(self, query: str, *, capability: str | None = None,
                 agent: str | None = None,
                 limit: int = 5) -> tuple[RetrievalHit, ...]:
        """Refine retrieval for ``query`` across up to ``max_cycles`` passes.

        Cycle 1 dispatches the original query. Each cycle evaluates the
        candidates, folds high-relevance hits' terms into the next query, and
        excludes low-relevance hits. Stops early when at least ``sufficient``
        high-relevance hits are gathered; otherwise runs all ``max_cycles``.
        Returns up to ``limit`` hits, most relevant first (high-relevance
        first, then by descending score).
        """
        if type(query) is not str or len(query) > _MAX_QUERY:
            raise IterativeRetrievalError("query must be a bounded string")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 32:
            raise IterativeRetrievalError("limit must be an integer from 1 through 32")
        if contains_surrogate(query):
            raise IterativeRetrievalError("query contains invalid Unicode")

        query_tokens = _tokens(query)
        extra_terms: list[str] = []
        excluded: set[str] = set()
        gathered: list[RetrievalHit] = []
        seen_ids: set[str] = set()

        def coverage(hit: RetrievalHit) -> float:
            """How much of the query the candidate's text satisfies (0-1).

            Query-token coverage is a stable relevance measure for banding: it
            is independent of the index's mixed score (which is dominated by
            the capability match) and of candidate length (Jaccard dilutes a
            match against a long critique; coverage does not).
            """
            if not query_tokens:
                return 0.0
            text_tokens = _tokens(hit.reflection.subject + " " + hit.reflection.critique)
            return len(query_tokens & text_tokens) / len(query_tokens)

        for cycle in range(self._max_cycles):
            # DISPATCH: build this cycle's query from the original plus any
            # terms learned from high-relevance hits in prior cycles.
            cycle_query = query if not extra_terms else query + " " + " ".join(extra_terms)
            candidates = self._index.retrieve(
                cycle_query, capability=capability, agent=agent,
                limit=limit * 2,
            )
            # Drop excluded hits so they cannot crowd the results again.
            candidates = [
                h for h in candidates
                if h.reflection.reflection_id not in excluded
            ]

            # EVALUATE: band by query-token coverage, not the index's score.
            scored = [(coverage(h), h) for h in candidates]
            high = [(c, h) for c, h in scored if c >= self._high_threshold]
            low = [(c, h) for c, h in scored if c < self._mid_threshold]

            # REFINE: high-relevance hits contribute terms; low-relevance
            # hits are excluded from future cycles.
            for _c, hit in high:
                text = hit.reflection.subject + " " + hit.reflection.critique
                for tok in _tokens(text):
                    if tok not in extra_terms:
                        extra_terms.append(tok)
            for _c, hit in low:
                excluded.add(hit.reflection.reflection_id)

            # Fold high-relevance hits into the gathered set (dedup, newest
            # kept by first appearance).
            for _c, hit in high:
                rid = hit.reflection.reflection_id
                if rid not in seen_ids:
                    seen_ids.add(rid)
                    gathered.append(hit)

            # LOOP: stop early once enough high-relevance lessons are found.
            if len(high) >= self._sufficient:
                break

        # Return gathered hits: high-coverage first (by coverage desc), then
        # mid-coverage fillers, capped at limit. Within a band, the index's
        # score breaks ties.
        high_hits = [h for h in gathered if coverage(h) >= self._high_threshold]
        mid_hits = [h for h in gathered if self._mid_threshold <= coverage(h) < self._high_threshold]
        ordered = sorted(high_hits, key=lambda h: (coverage(h), h.score), reverse=True) + \
            sorted(mid_hits, key=lambda h: (coverage(h), h.score), reverse=True)
        return tuple(ordered[:limit])


__all__ = [
    "IterativeRetrievalError",
    "IterativeRetriever",
    "HIGH_THRESHOLD",
    "MID_THRESHOLD",
]
