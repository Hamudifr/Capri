"""Domain context term registry - the glossary governance, made deterministic.

ECC's ``context-and-decisions`` skill governs stable domain context in a
narrowly scoped ``CONTEXT.md``: it records **domain terms and precise
definitions**, relationships among core concepts, confirmed ambiguities and
their chosen interpretation, and ambiguities still awaiting confirmation. The
governance rules are the buildable core: a term must be **traceable to
evidence** (code, contracts, or business evidence), unconfirmed interpretations
are marked ``needs confirmation`` rather than guessed, and definitions stay
short and free of implementation detail.

This module turns that governance into a deterministic, count-backed registry.
`DomainTerm` captures one term with its definition, status (confirmed or
needs-confirmation), evidence source, related terms, and avoided synonyms.
`TermRegistry` accumulates terms and exposes the confirmed and
needs-confirmation views, so the glossary's state - what is settled and what
still awaits a domain owner - is inspectable.

The point is that "what do these business terms mean?" becomes a governed,
evidence-backed registry rather than repeated explanation or silent
redefinition. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class DomainContextError(ValueError):
    """Domain-context input violates the bounded contract."""


class TermStatus:
    """The confirmation state of a domain term."""

    CONFIRMED = "confirmed"
    NEEDS_CONFIRMATION = "needs_confirmation"

    ALL = frozenset((CONFIRMED, NEEDS_CONFIRMATION))


@dataclass(frozen=True, slots=True)
class DomainTerm:
    """One governed domain term.

    ``definition`` is one or two sentences; ``source`` is the evidence the term
    is traceable to (code, contract, or business evidence); ``related`` names
    other terms it relates to; ``avoided_synonyms`` records rejected synonyms
    that denote the same concept in this context.
    """

    name: str
    definition: str
    status: str
    source: str
    related: tuple = ()
    avoided_synonyms: tuple = ()

    def __post_init__(self) -> None:
        if type(self.name) is not str or not self.name.strip() or len(self.name) > 128:
            raise DomainContextError("name is invalid")
        if contains_surrogate(self.name):
            raise DomainContextError("name contains invalid Unicode")
        if type(self.definition) is not str or not self.definition.strip() \
                or len(self.definition) > 1024:
            raise DomainContextError("definition is invalid")
        if self.status not in TermStatus.ALL:
            raise DomainContextError("status must be confirmed or needs_confirmation")
        if type(self.source) is not str or not self.source.strip() or len(self.source) > 512:
            raise DomainContextError("source is invalid (terms must be traceable to evidence)")
        for name, values in (("related", self.related),
                             ("avoided_synonyms", self.avoided_synonyms)):
            if type(values) is not tuple or any(type(v) is not str for v in values):
                raise DomainContextError(f"{name} must be a tuple of str")


@dataclass(slots=True)
class TermRegistry:
    """A bounded registry of governed domain terms."""

    max_terms: int = 256
    _terms: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.max_terms, bool) or not isinstance(self.max_terms, int) \
                or not 1 <= self.max_terms <= 1024:
            raise DomainContextError("max_terms must be an integer from 1 through 1024")

    def add(self, term: DomainTerm) -> None:
        """Register a term, replacing any existing definition of the same name."""
        if type(term) is not DomainTerm:
            raise DomainContextError("term must be a DomainTerm")
        if len(self._terms) >= self.max_terms and term.name not in self._terms:
            # Bounded: evict the oldest inserted term (FIFO by insertion order).
            oldest = next(iter(self._terms))
            del self._terms[oldest]
        self._terms[term.name] = term

    def get(self, name: str):
        return self._terms.get(name)

    @property
    def terms(self) -> tuple:
        return tuple(self._terms.values())

    @property
    def count(self) -> int:
        return len(self._terms)

    @property
    def confirmed(self) -> tuple:
        return tuple(t for t in self._terms.values()
                     if t.status == TermStatus.CONFIRMED)

    @property
    def needs_confirmation(self) -> tuple:
        return tuple(t for t in self._terms.values()
                     if t.status == TermStatus.NEEDS_CONFIRMATION)

    def confirm(self, name: str) -> DomainTerm:
        """Mark a needs-confirmation term as confirmed (a domain owner resolved it)."""
        term = self._terms.get(name)
        if term is None:
            raise DomainContextError(f"no term named {name!r}")
        updated = DomainTerm(term.name, term.definition, TermStatus.CONFIRMED,
                             term.source, term.related, term.avoided_synonyms)
        self._terms[name] = updated
        return updated
