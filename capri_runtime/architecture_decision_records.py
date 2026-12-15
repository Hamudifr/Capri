"""Architecture decision records - the ADR lifecycle ledger, made deterministic.

ECC's ``architecture-decision-records`` skill captures architectural decisions
as numbered ADR documents with context, alternatives, consequences, and a
lifecycle of ``proposed -> accepted -> [deprecated | superseded by ADR-NNNN]``.
Its buildable core is that **lifecycle ledger**: each ADR has a status and,
when superseded, a link to the ADR that replaces it; the store enforces the
transitions and can answer "what is the current decision?" - the accepted ADR
that has not been superseded or deprecated.

This module turns that into a deterministic store. `ADR` captures a number,
title, status, optional supersede link, and date. `ADRStore` adds ADRs in a
bounded FIFO, enforces the lifecycle via `accept`, `deprecate`, and
`supersede` (which marks the old ADR superseded **by** the new one), and
`current` returns the accepted ADRs that are neither superseded nor
deprecated - the decisions actually in effect - with `current_decision`
returning the latest one.

The point is that "why did we choose X?" and "what is the decision in effect
now?" become computed queries over a ledger rather than a search through
documents. Deterministic, offline, stdlib-only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from capri_core.validation import contains_surrogate


class AdrStoreError(ValueError):
    """Architecture-decision-records input violates the contract."""


class AdrStatus:
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    DEPRECATED = "deprecated"
    SUPERSEDED = "superseded"

    ALL = frozenset((PROPOSED, ACCEPTED, DEPRECATED, SUPERSEDED))


@dataclass(frozen=True, slots=True)
class ADR:
    """One architecture decision record."""

    number: int
    title: str
    status: str = AdrStatus.PROPOSED
    superseded_by: int | None = None
    date: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.number, bool) or not isinstance(self.number, int) \
                or not 1 <= self.number <= 9999:
            raise AdrStoreError("number must be an integer from 1 through 9999")
        if type(self.title) is not str or not self.title.strip() or len(self.title) > 256:
            raise AdrStoreError("title is invalid")
        if contains_surrogate(self.title):
            raise AdrStoreError("title contains invalid Unicode")
        if self.status not in AdrStatus.ALL:
            raise AdrStoreError("status is invalid")
        if self.status == AdrStatus.SUPERSEDED:
            if isinstance(self.superseded_by, bool) or not isinstance(
                    self.superseded_by, int) or not 1 <= self.superseded_by <= 9999:
                raise AdrStoreError("a superseded ADR must reference a superseding number")


@dataclass(slots=True)
class ADRStore:
    """A bounded FIFO store of ADRs tracking the lifecycle."""

    max_adrs: int = 128
    _adrs: dict = field(default_factory=dict)
    _order: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.max_adrs, bool) or not isinstance(self.max_adrs, int) \
                or not 1 <= self.max_adrs <= 512:
            raise AdrStoreError("max_adrs must be an integer from 1 through 512")

    @property
    def adrs(self) -> tuple:
        return tuple(self._order)

    @property
    def count(self) -> int:
        return len(self._order)

    def get(self, number: int) -> ADR | None:
        return self._adrs.get(number)

    def _require(self, number: int) -> ADR:
        if isinstance(number, bool) or not isinstance(number, int):
            raise AdrStoreError("number must be an integer")
        adr = self._adrs.get(number)
        if adr is None:
            raise AdrStoreError(f"ADR {number} does not exist")
        return adr

    def add(self, adr: ADR) -> ADR:
        """Add an ADR, rejecting duplicate numbers and enforcing the bound."""
        if type(adr) is not ADR:
            raise AdrStoreError("adr must be an ADR")
        if adr.number in self._adrs:
            raise AdrStoreError(f"ADR {adr.number} already exists")
        self._adrs[adr.number] = adr
        self._order.append(adr)
        if len(self._order) > self.max_adrs:
            old = self._order.pop(0)
            self._adrs.pop(old.number, None)
        return adr

    def accept(self, number: int) -> ADR:
        """Move a proposed ADR to accepted."""
        adr = self._require(number)
        if adr.status != AdrStatus.PROPOSED:
            raise AdrStoreError(f"ADR {number} cannot be accepted from {adr.status}")
        return self._replace(adr, status=AdrStatus.ACCEPTED)

    def deprecate(self, number: int) -> ADR:
        """Mark an ADR deprecated."""
        adr = self._require(number)
        if adr.status == AdrStatus.SUPERSEDED:
            raise AdrStoreError(f"ADR {number} is already superseded")
        return self._replace(adr, status=AdrStatus.DEPRECATED)

    def supersede(self, old_number: int, new_number: int) -> ADR:
        """Mark old_number superseded by new_number (which must exist)."""
        old = self._require(old_number)
        new = self._require(new_number)
        if old_number == new_number:
            raise AdrStoreError("an ADR cannot supersede itself")
        if old.status == AdrStatus.SUPERSEDED:
            raise AdrStoreError(f"ADR {old_number} is already superseded")
        return self._replace(old, status=AdrStatus.SUPERSEDED,
                             superseded_by=new_number)

    def _replace(self, adr: ADR, **changes) -> ADR:
        updated = ADR(
            number=adr.number, title=adr.title,
            status=changes.get("status", adr.status),
            superseded_by=changes.get("superseded_by", adr.superseded_by),
            date=adr.date,
        )
        self._adrs[adr.number] = updated
        # keep the ordering list in sync
        for i, existing in enumerate(self._order):
            if existing.number == adr.number:
                self._order[i] = updated
                break
        return updated

    def current(self) -> tuple:
        """Accepted ADRs that are neither superseded nor deprecated, by number."""
        live = [a for a in self._order
                if a.status == AdrStatus.ACCEPTED]
        return tuple(sorted(live, key=lambda a: a.number))

    def current_decision(self) -> ADR | None:
        """The latest current ADR, or None if there is no decision in effect."""
        live = self.current()
        return live[-1] if live else None
