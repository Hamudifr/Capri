"""Fuzzy name matching for instrument/entity normalization.

Grounded in the Notion "AI Capability & Repository Radar" adoption candidate
"trgm/unaccent for fuzzy name matching." Market-intelligence and graph layers
deal with instrument and entity names that arrive in many forms ("Apple Inc.",
"apple", "APPLE.", "Appl e"); this module normalizes and fuzzy-matches them so
the same entity can be reconciled across sources without brittle exact-string
comparison.

Two similarity primitives are provided:

- **Trigram similarity** (à la PostgreSQL ``pg_trgm``): the Jaccard overlap of
  character trigrams, robust to typos and word-order variation.
- **Normalized edit distance** (Levenshtein): character-level distance mapped
  to a [0, 1] similarity, robust to small insertions/deletions.

:class:`FuzzyMatcher` normalizes names (lowercase, strip accents, collapse
whitespace, strip punctuation) and finds the best match against a catalog with
a configurable threshold, returning the match and its score.

Only the Python standard library is used; no external index or dependency.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass


class FuzzyMatchError(ValueError):
    """Raised when a fuzzy match operation is malformed."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise FuzzyMatchError(f"{field_name} must be a string")
    value = value.strip()
    if empty and not value:
        raise FuzzyMatchError(f"{field_name} must be non-empty")
    if len(value) > maximum:
        raise FuzzyMatchError(f"{field_name} exceeds {maximum} characters")
    return value


_NORMALIZE_RE = re.compile(r"[^a-z0-9]+")


def normalize_name(name: str) -> str:
    """Normalize a name for matching: NFKD-strip accents, lowercase, collapse.

    Accents are stripped (à→a, ñ→n), the result is lowercased, all
    non-alphanumeric characters are collapsed to single spaces, and surrounding
    whitespace is trimmed. This is the unaccent + normalization step.
    """
    name = _text(name, "name", 200, empty=True)
    decomposed = unicodedata.normalize("NFKD", name)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    lowered = stripped.lower()
    collapsed = _NORMALIZE_RE.sub(" ", lowered).strip()
    return collapsed


def _trigrams(text: str) -> frozenset[str]:
    """Character trigrams of ``text`` (padded so short strings still match)."""
    padded = f"  {text} "
    if len(padded) < 3:
        return frozenset({padded})
    return frozenset(padded[i : i + 3] for i in range(len(padded) - 2))


def trigram_similarity(a: str, b: str) -> float:
    """Jaccard overlap of the trigrams of two (already-normalized) strings.

     Returns 1.0 for identical normalized strings and 0.0 when they share no
     trigrams.
    """
    ta, tb = _trigrams(a), _trigrams(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    union = len(ta | tb)
    return inter / union if union else 0.0


def _levenshtein(a: str, b: str) -> int:
    """Standard Levenshtein edit distance."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def edit_similarity(a: str, b: str) -> float:
    """Normalized Levenshtein similarity in [0, 1] (1 = identical)."""
    if a == b:
        return 1.0
    max_len = max(len(a), len(b))
    if max_len == 0:
        return 1.0
    return 1.0 - (_levenshtein(a, b) / max_len)


@dataclass(frozen=True, slots=True)
class FuzzyMatch:
    """The result of matching one query against the best catalog entry."""

    query: str
    matched: str
    score: float
    method: str

    def __post_init__(self) -> None:
        _text(self.query, "query", 200, empty=True)
        _text(self.matched, "matched", 200, empty=True)
        if not 0.0 <= self.score <= 1.0:
            raise FuzzyMatchError("score must be in [0, 1]")
        _text(self.method, "method", 32, empty=True)


@dataclass(frozen=True, slots=True)
class FuzzyMatcher:
    """A normalized fuzzy matcher over a catalog of names."""

    catalog: tuple[str, ...]
    threshold: float = 0.6
    method: str = "trigram"

    def __post_init__(self) -> None:
        if type(self.catalog) is not tuple:
            raise FuzzyMatchError("catalog must be a tuple")
        cats = tuple(self.catalog)
        for c in cats:
            _text(c, "catalog entry", 200, empty=True)
        object.__setattr__(self, "catalog", cats)
        if not 0.0 <= self.threshold <= 1.0:
            raise FuzzyMatchError("threshold must be in [0, 1]")
        if self.method not in ("trigram", "edit", "combined"):
            raise FuzzyMatchError(
                "method must be one of trigram, edit, combined"
            )

    def score(self, query_norm: str, entry_norm: str) -> float:
        if self.method == "trigram":
            return trigram_similarity(query_norm, entry_norm)
        if self.method == "edit":
            return edit_similarity(query_norm, entry_norm)
        # combined: average of trigram and edit similarity.
        return (
            trigram_similarity(query_norm, entry_norm)
            + edit_similarity(query_norm, entry_norm)
        ) / 2.0

    def best_match(self, query: str) -> FuzzyMatch | None:
        """Return the best catalog match for ``query`` above the threshold.

        Returns ``None`` when no catalog entry meets the threshold. Ties break
        on the catalog order (first entry wins) for determinism.
        """
        query_norm = normalize_name(query)
        best: FuzzyMatch | None = None
        best_score = -1.0
        for entry in self.catalog:
            entry_norm = normalize_name(entry)
            score = self.score(query_norm, entry_norm)
            if score > best_score:
                best_score = score
                best = FuzzyMatch(
                    query=query, matched=entry, score=score, method=self.method
                )
        if best is None or best_score < self.threshold:
            return None
        return best

    def match(self, query: str) -> FuzzyMatch:
        """Return the best match, or raise if none meets the threshold."""
        result = self.best_match(query)
        if result is None:
            raise FuzzyMatchError(
                f"no catalog entry matched {query!r} at threshold {self.threshold}"
            )
        return result

    def score_all(self, query: str) -> tuple[tuple[str, float], ...]:
        """Return ``(entry, score)`` for every catalog entry, sorted desc."""
        query_norm = normalize_name(query)
        scored = [
            (entry, self.score(query_norm, normalize_name(entry)))
            for entry in self.catalog
        ]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return tuple(scored)


def reconcile(
    names: Iterable[str],
    *,
    threshold: float = 0.6,
    method: str = "trigram",
) -> dict[str, str]:
    """Reconcile a sequence of names to their best-matching canonical form.

    Returns a mapping of each original name to a canonical string. Names are
    grouped with union-find: a name is linked to another name when some
    *different* name scores at least ``threshold`` (a name never links to
    itself, since every name scores 1.0 against itself). Each connected group
    collapses to one canonical — the first name in original order within the
    group — so variants of the same entity map to a single canonical string,
    while genuinely distinct names stay distinct.
    """
    items = tuple(names)
    if not items:
        raise FuzzyMatchError("at least one name is required")
    matcher = FuzzyMatcher(catalog=items, threshold=threshold, method=method)
    norms = tuple(normalize_name(name) for name in items)

    # Union-find over indices.
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            # Preserve the earliest index as the representative.
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    for i, qi in enumerate(norms):
        best_other = -1.0
        best_j = -1
        for j, qj in enumerate(norms):
            if j == i:
                continue
            score = matcher.score(qi, qj)
            if score > best_other:
                best_other = score
                best_j = j
        if best_j >= 0 and best_other >= threshold:
            union(i, best_j)

    # Canonical = first (lowest-index) name in each group.
    canonical_of: dict[int, str] = {}
    for i in range(len(items)):
        root = find(i)
        if root not in canonical_of:
            canonical_of[root] = items[root]
    return {item: canonical_of[find(i)] for i, item in enumerate(items)}
