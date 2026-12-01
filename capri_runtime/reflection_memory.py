"""Episodic reflection memory for the evolution loop.

Reflexion (Shinn et al., 2023 — "Language Agents with Verbal Reinforcement
Learning") teaches agents to learn from failure by writing a verbal
self-critique after each failed attempt, storing it in bounded episodic
memory, and conditioning the next attempt on those critiques. The gain comes
from turning a sparse "this failed" signal into a reusable, readable lesson.

The evolution stack already learns *that* an agent is weak at a capability
(the skill ledger's EMA score) but not *why* — the specific failure mode and
what to try differently. This module adds that missing layer: a
:class:`ReflectionStore` holding bounded, scoped verbal critiques produced
from failed verifications.

Design and soundness properties:

* **Learn from failure, not success**: a reflection is only produced from a
  non-verified verification (REFUTED or PARTIAL). Reflecting on a verified
  step would fabricate a lesson from a non-failure; :meth:`reflect_on_failure`
  enforces this and returns ``None`` for a verified report.
* **Bounded episodic memory**: the store keeps at most ``max_size``
  reflections, evicting the oldest (FIFO) when full. Long memories degrade
  performance (old reflections about different failure modes act as
  distractors); a bounded sliding window is the reflexion design choice.
* **Scoped retrieval**: reflections are keyed by the subject they failed on
  and indexed by agent and capability, so the next attempt can retrieve the
  lessons relevant to what it is about to do.
* **Never fabricate provenance**: every reflection records the source status,
  agent, and capability it came from, so a critique is always traceable to an
  actual failed verification.

Deterministic given the inputs; stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate
from .proof import PARTIAL, REFUTED, ProofClaim, ProofReport


class ReflectionMemoryError(ValueError):
    """Raised for invalid reflection-memory inputs."""


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise ReflectionMemoryError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise ReflectionMemoryError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class Reflection:
    """A verbal self-critique produced from a failed verification.

    ``subject`` identifies what failed (a claim/step id); ``critique`` is the
    natural-language lesson ("what went wrong, what to do differently").
    The source fields record the failed verification's provenance so a
    critique is always traceable to an actual failure.
    """

    subject: str
    critique: str
    source_status: str
    source_agent: str
    source_capability: str
    reflection_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "subject", _text(self.subject, "subject", 128))
        object.__setattr__(self, "critique", _text(self.critique, "critique", 4096))
        if self.source_status not in (REFUTED, PARTIAL):
            raise ReflectionMemoryError("a reflection must come from a failed verification")
        object.__setattr__(self, "source_status", self.source_status)
        object.__setattr__(self, "source_agent", _text(self.source_agent, "source_agent", 128, empty=True))
        object.__setattr__(self, "source_capability", _text(self.source_capability, "source_capability", 128, empty=True))
        if type(self.reflection_id) is not str or len(self.reflection_id) > 64:
            raise ReflectionMemoryError("reflection_id must be a bounded string")
        if not self.reflection_id:
            object.__setattr__(self, "reflection_id", f"ref-{abs(hash((self.subject, self.critique))) & 0xFFFFFFFFFFFF:012x}")


@dataclass
class ReflectionStore:
    """Bounded episodic memory of reflections, scoped for retrieval.

    Reflections are appended in insertion order; when the store exceeds
    ``max_size`` the oldest reflection is evicted (FIFO). Retrieval is by
    subject (exact match), or by agent / capability (indexed), and is
    deterministic (oldest first within each result).
    """

    max_size: int = 16

    def __post_init__(self) -> None:
        if isinstance(self.max_size, bool) or not isinstance(self.max_size, int) or not 1 <= self.max_size <= 256:
            raise ReflectionMemoryError("max_size must be an integer from 1 through 256")
        self._items: list[Reflection] = []

    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)

    def add(self, reflection: Reflection) -> Reflection:
        """Append a reflection, evicting the oldest if the store is full."""
        if type(reflection) is not Reflection:
            raise ReflectionMemoryError("reflection must be a Reflection")
        self._items.append(reflection)
        while len(self._items) > self.max_size:
            self._items.pop(0)
        return reflection

    def for_subject(self, subject: str) -> tuple[Reflection, ...]:
        """Reflections whose subject matches exactly, oldest first."""
        _text(subject, "subject", 128)
        return tuple(r for r in self._items if r.subject == subject)

    def for_agent(self, agent: str) -> tuple[Reflection, ...]:
        """Reflections originating from a given agent, oldest first."""
        _text(agent, "agent", 128)
        return tuple(r for r in self._items if r.source_agent == agent)

    def for_capability(self, capability: str) -> tuple[Reflection, ...]:
        """Reflections about a given capability, oldest first."""
        _text(capability, "capability", 128)
        return tuple(r for r in self._items if r.source_capability == capability)

    def has_failure(self, agent: str, capability: str) -> bool:
        """Whether a given agent has any stored failure reflection for a capability."""
        _text(agent, "agent", 128)
        _text(capability, "capability", 128)
        return any(
            r.source_agent == agent and r.source_capability == capability
            for r in self._items
        )

    def recent(self, limit: int | None = None) -> tuple[Reflection, ...]:
        """The most recent reflections (the active sliding window)."""
        if limit is None:
            return tuple(self._items)
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
            raise ReflectionMemoryError("limit must be a non-negative integer")
        return tuple(self._items[-limit:])

    def all(self) -> tuple[Reflection, ...]:
        return tuple(self._items)

    def clear(self) -> None:
        self._items.clear()

    def reflect_on_failure(
        self,
        claim: ProofClaim,
        report: ProofReport,
        *,
        agent: str,
        capability: str,
        reflect,
    ) -> Reflection | None:
        """Produce and store a reflection from a failed verification.

        ``reflect`` is a host-supplied callable
        ``(claim, report, agent, capability) -> str`` that writes the
        verbal critique. Returns ``None`` when ``report`` is VERIFIED — you
        do not reflect on a success, so no lesson is fabricated. The
        critique is bounded and validated before storage.
        """
        if report.status not in (REFUTED, PARTIAL):
            return None
        if not callable(reflect):
            raise ReflectionMemoryError("reflect must be callable")
        critique = reflect(claim, report, agent, capability)
        reflection = Reflection(
            subject=claim.claim_id,
            critique=critique,
            source_status=report.status,
            source_agent=agent,
            source_capability=capability,
        )
        return self.add(reflection)


__all__ = [
    "ReflectionMemoryError",
    "Reflection",
    "ReflectionStore",
]
