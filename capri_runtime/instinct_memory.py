"""Instinct memory — atomic learned behaviors with confidence scoring.

The reflection store (:mod:`.reflection_memory`) keeps verbal critiques of
failures, and the reflection index (:mod:`.reflection_index`) retrieves them
by relevance. But a critique is *descriptive* ("what went wrong"); the fleet
also needs *prescriptive*, actionable learned behaviors — small rules it can
act on, with a confidence that reflects how well-supported the rule is.

ECC's continuous-learning-v2 (affaan-m/ECC) models this as **instincts**:
atomic learned behaviors, one trigger and one action, each with a
confidence score (0.3 tentative to 0.9 near-certain), a domain tag, and an
evidence trail. Instincts are reinforced by outcomes (success raises
confidence, failure lowers it) and can be evolved — clustered by domain and
promoted to a stronger/global scope when they hold across multiple sources.

This module adapts that model to Capri. An :class:`Instinct` is a bounded,
immutable rule:

* **trigger** - the situation the instinct applies to (a capability, a step
  pattern, a condition).
* **action** - the learned behavior / what to do.
* **domain** - a categorical tag (``build``, ``fetch``, ``routing``, ...).
* **confidence** - in ``[0.3, 0.9]`; 0.3 tentative, 0.9 near-certain.
* **evidence** - the observations that created or reinforced it.
* **scope** - ``"project"`` (scoped to a capability/agent) or ``"global"``.

The :class:`InstinctStore` is bounded FIFO (like the reflection store),
supports confidence reinforcement by outcome, relevance retrieval, and
evolution (domain clustering + promotion of well-supported instincts).

Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class InstinctMemoryError(ValueError):
    """Raised for invalid instinct-memory inputs."""


CONFIDENCE_MIN = 0.3
CONFIDENCE_MAX = 0.9

# Default reinforcement step and promotion threshold.
DEFAULT_STEP = 0.1
PROMOTION_THRESHOLD = 0.7

SCOPES = frozenset({"project", "global"})

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.UNICODE)

_MAX_TRIGGER = 256
_MAX_ACTION = 4096
_MAX_DOMAIN = 64
_MAX_ID = 64
_MAX_EVIDENCE = 16
_MAX_EVIDENCE_LEN = 256


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise InstinctMemoryError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise InstinctMemoryError(f"{field_name} contains invalid Unicode")
    return value


def _confidence(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InstinctMemoryError("confidence must be a number")
    if not CONFIDENCE_MIN <= float(value) <= CONFIDENCE_MAX:
        raise InstinctMemoryError(
            f"confidence must be between {CONFIDENCE_MIN} and {CONFIDENCE_MAX}")
    return float(value)


def _tokens(text: str) -> frozenset[str]:
    return frozenset(_TOKEN_RE.findall(text.lower()))


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


@dataclass(frozen=True, slots=True)
class Instinct:
    """One atomic learned behavior with a confidence score.

    ``trigger`` is the situation the instinct applies to; ``action`` is the
    learned behavior. ``confidence`` is bounded to ``[0.3, 0.9]``. ``evidence``
    is the trail of observations that created or reinforced the instinct.
    ``scope`` is ``"project"`` (scoped) or ``"global"`` (shared).
    """

    trigger: str
    action: str
    domain: str
    confidence: float
    evidence: tuple[str, ...] = ()
    scope: str = "project"
    source_agent: str = ""
    source_capability: str = ""
    instinct_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "trigger", _text(self.trigger, "trigger", _MAX_TRIGGER))
        object.__setattr__(self, "action", _text(self.action, "action", _MAX_ACTION))
        object.__setattr__(self, "domain", _text(self.domain, "domain", _MAX_DOMAIN))
        object.__setattr__(self, "confidence", _confidence(self.confidence))
        if type(self.evidence) is not tuple:
            raise InstinctMemoryError("evidence must be a tuple")
        if len(self.evidence) > _MAX_EVIDENCE:
            raise InstinctMemoryError("evidence is too large")
        normed: list[str] = []
        for ev in self.evidence:
            normed.append(_text(ev, "evidence entry", _MAX_EVIDENCE_LEN, empty=True))
        object.__setattr__(self, "evidence", tuple(normed))
        if self.scope not in SCOPES:
            raise InstinctMemoryError("scope must be 'project' or 'global'")
        object.__setattr__(self, "scope", self.scope)
        object.__setattr__(self, "source_agent", _text(self.source_agent, "source_agent", 128, empty=True))
        object.__setattr__(self, "source_capability", _text(self.source_capability, "source_capability", 128, empty=True))
        if type(self.instinct_id) is not str or len(self.instinct_id) > _MAX_ID:
            raise InstinctMemoryError("instinct_id must be a bounded string")
        if not self.instinct_id:
            object.__setattr__(self, "instinct_id",
                               f"ins-{abs(hash((self.trigger, self.action, self.domain))) & 0xFFFFFFFFFFFF:012x}")

    @property
    def is_strong(self) -> bool:
        """Whether the instinct is well-supported enough to act on / promote."""
        return self.confidence >= PROMOTION_THRESHOLD


@dataclass
class InstinctStore:
    """Bounded FIFO memory of instincts, with confidence reinforcement.

    Instincts are appended in insertion order; when the store exceeds
    ``max_size`` the oldest is evicted (FIFO). Confidence is reinforced by
    outcomes: success raises it (toward 0.9), failure lowers it (toward 0.3),
    clamped to ``[0.3, 0.9]``. Retrieval is by domain, capability, or
    relevance to a query. Deterministic (oldest first within each result).
    """

    max_size: int = 16

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) or not 1 <= self.max_size <= 256:
            raise InstinctMemoryError("max_size must be an integer from 1 through 256")
        self._items: list[Instinct] = []

    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)

    def add(self, instinct: Instinct) -> Instinct:
        """Append an instinct, evicting the oldest if the store is full."""
        if type(instinct) is not Instinct:
            raise InstinctMemoryError("instinct must be an Instinct")
        self._items.append(instinct)
        while len(self._items) > self.max_size:
            self._items.pop(0)
        return instinct

    def create(self, trigger: str, action: str, *, domain: str,
               confidence: float = 0.5, evidence: tuple[str, ...] = (),
               scope: str = "project", source_agent: str = "",
               source_capability: str = "",
               instinct_id: str = "") -> Instinct:
        """Create and store a new instinct in one step."""
        instinct = Instinct(
            trigger=trigger, action=action, domain=domain,
            confidence=confidence, evidence=evidence, scope=scope,
            source_agent=source_agent, source_capability=source_capability,
            instinct_id=instinct_id,
        )
        return self.add(instinct)

    def reinforce(self, instinct_id: str, *, success: bool,
                  step: float = DEFAULT_STEP, note: str = "") -> Instinct:
        """Reinforce an instinct's confidence by an outcome.

        ``success=True`` raises confidence toward 0.9; ``success=False``
        lowers it toward 0.3, clamped to ``[0.3, 0.9]``. The instinct is
        replaced in place (preserving FIFO order) and ``note`` is appended to
        its evidence (bounded). Returns the updated instinct.
        """
        _text(instinct_id, "instinct_id", _MAX_ID)
        for idx, instinct in enumerate(self._items):
            if instinct.instinct_id == instinct_id:
                new_conf = instinct.confidence + (step if success else -step)
                new_conf = max(CONFIDENCE_MIN, min(CONFIDENCE_MAX, new_conf))
                evidence = instinct.evidence
                if note:
                    if len(evidence) < _MAX_EVIDENCE:
                        evidence = evidence + (note,)
                updated = Instinct(
                    trigger=instinct.trigger, action=instinct.action,
                    domain=instinct.domain, confidence=round(new_conf, 4),
                    evidence=evidence, scope=instinct.scope,
                    source_agent=instinct.source_agent,
                    source_capability=instinct.source_capability,
                    instinct_id=instinct.instinct_id,
                )
                self._items[idx] = updated
                return updated
        raise InstinctMemoryError("no instinct with that id")

    def for_domain(self, domain: str) -> tuple[Instinct, ...]:
        """Instincts in a domain, oldest first."""
        _text(domain, "domain", _MAX_DOMAIN)
        return tuple(i for i in self._items if i.domain == domain)

    def for_capability(self, capability: str) -> tuple[Instinct, ...]:
        """Instincts sourced from a capability, oldest first."""
        _text(capability, "capability", 128)
        return tuple(i for i in self._items if i.source_capability == capability)

    def strong(self, threshold: float = PROMOTION_THRESHOLD) -> tuple[Instinct, ...]:
        """Instincts at or above a confidence threshold, oldest first."""
        conf = _confidence(threshold) if CONFIDENCE_MIN <= threshold <= CONFIDENCE_MAX else PROMOTION_THRESHOLD
        return tuple(i for i in self._items if i.confidence >= conf)

    def retrieve(self, query: str, *, domain: str | None = None,
                 capability: str | None = None,
                 limit: int = 5) -> tuple[Instinct, ...]:
        """Relevance-rank instincts for a query, most relevant first.

        Scores by domain match (+0.5), capability match (+0.25), and Jaccard
        text similarity between the query and the instinct's trigger+action
        (up to +0.25). Ties break by recency (newer first). Returns up to
        ``limit`` instincts.
        """
        _text(query, "query", 2000)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 32:
            raise InstinctMemoryError("limit must be an integer from 1 through 32")
        query_tokens = _tokens(query)
        scored: list[tuple[float, int, Instinct]] = []
        for index, instinct in enumerate(self._items):
            score = 0.0
            if domain is not None and instinct.domain == domain:
                score += 0.5
            if capability is not None and instinct.source_capability == capability:
                score += 0.25
            sim = _jaccard(query_tokens, _tokens(instinct.trigger + " " + instinct.action))
            if sim > 0.0:
                score += 0.25 * sim
            scored.append((score, index, instinct))
        ranked = sorted(scored, key=lambda s: (s[0], s[1]), reverse=True)
        positive = [s for s in ranked if s[0] > 0.0]
        chosen = positive if len(positive) >= limit else ranked
        return tuple(s[2] for s in chosen[:limit])

    def evolve(self) -> dict[str, tuple[Instinct, ...]]:
        """Cluster instincts by domain and flag promotion candidates.

        Returns a mapping ``domain -> tuple of instincts`` (oldest first),
        plus a ``"_promotable"`` key holding the strong instincts (confidence
        >= PROMOTION_THRESHOLD) that are well-supported enough to promote from
        project to global scope. Deterministic.
        """
        by_domain: dict[str, list[Instinct]] = {}
        for instinct in self._items:
            by_domain.setdefault(instinct.domain, []).append(instinct)
        result: dict[str, tuple[Instinct, ...]] = {
            domain: tuple(items) for domain, items in sorted(by_domain.items())
        }
        result["_promotable"] = tuple(
            i for i in self._items if i.is_strong and i.scope == "project"
        )
        return result

    def all(self) -> tuple[Instinct, ...]:
        return tuple(self._items)

    def clear(self) -> None:
        self._items.clear()


__all__ = [
    "CONFIDENCE_MIN",
    "CONFIDENCE_MAX",
    "PROMOTION_THRESHOLD",
    "InstinctMemoryError",
    "Instinct",
    "InstinctStore",
]
