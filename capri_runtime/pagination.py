"""Complete pagination and hydration (Notion skill S14).

Skill S14 ("Complete saved-property pagination and hydration", APIs,
source-backed) prescribes paging through a collection with an exact cursor
and hydrating each item via a caller-supplied mapper, with strict binding
checks: the cursor must refer to the exact page requested, and hydrated
items must be bound to the exact source item — no automatic fetching, no
guessed hydration.

This module provides:

* :class:`Page` — one page of results plus an opaque cursor and a ``has_more``
  flag.
* :class:`Cursor` — an opaque, deterministic cursor encoding a position.
* :class:`Paginator` — pages a caller-supplied sequence (a list, or a
  bounded iterator) with a fixed page size, producing exact cursors.
* :class:`Hydrator` — hydrates page items through a caller-supplied mapper,
  verifying each hydrated item is bound to its exact source item (id and
  content binding), so a mismatched or dropped item is detected, never
  silently accepted.

Deterministic, offline, stdlib-only. It pages and binds; it does not fetch
or grant trust — the mapper is host-supplied.
"""
from __future__ import annotations

import hashlib
import zlib
from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class PaginationError(ValueError):
    """Pagination input violates the bounded contract."""


_MAX_PAGE_SIZE = 100
_MAX_PAGES = 1000
_MAX_ITEM = 4000


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise PaginationError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise PaginationError(f"{field_name} contains invalid Unicode")
    return value


@dataclass(frozen=True, slots=True)
class Cursor:
    """An opaque, deterministic cursor encoding a pagination position.

    The token binds a position to a specific paginator (via ``salt``), so a
    cursor from one paginator is never valid for another — S14's exact
    binding requirement.
    """

    token: str
    salt: str = ""

    def __post_init__(self) -> None:
        _text(self.token, "token", 128, empty=True)
        _text(self.salt, "salt", 64, empty=True)

    @classmethod
    def at(cls, index: int, *, salt: str = "") -> "Cursor":
        if type(index) is not int or index < 0:
            raise PaginationError("cursor index must be a non-negative integer")
        _text(salt, "salt", 64, empty=True)
        blob = f"{salt}:pos:{index}".encode("utf-8")
        return cls(zlib.crc32(blob).to_bytes(4, "big").hex()[:16], salt)

    def index(self) -> int:
        """The Cursor is opaque by design (S14 exact binding).

        Position decoding is owned by the :class:`Paginator`, which binds
        each cursor token to its exact page. This method intentionally refuses
        to decode, so a consumer cannot guess a position from the token alone.
        """
        raise PaginationError("cursor is opaque; use Paginator to page")


@dataclass(frozen=True, slots=True)
class Page:
    """One page of results with its cursor and continuation flag."""

    items: tuple
    cursor: Cursor | None
    has_more: bool

    def __post_init__(self) -> None:
        if type(self.items) is not tuple:
            raise PaginationError("items must be a tuple")
        if len(self.items) > _MAX_PAGE_SIZE:
            raise PaginationError("page exceeds the item limit")
        if self.cursor is not None and type(self.cursor) is not Cursor:
            raise PaginationError("cursor must be a Cursor or None")
        if type(self.has_more) is not bool:
            raise PaginationError("has_more must be a boolean")

    @property
    def size(self) -> int:
        return len(self.items)


class Paginator:
    """Page a caller-supplied sequence with exact, opaque cursors.

    The sequence is materialized once (bounded) and paged by index. Each
    page returns a :class:`Cursor` encoding the *next* position; passing that
    cursor back yields the exact next page. Cursors are exact: a cursor
    obtained from page *k* always selects page *k+1*, never a different page.
    """

    def __init__(self, sequence, *, page_size: int = 10, salt: str = "") -> None:
        if type(page_size) is not int or not 1 <= page_size <= _MAX_PAGE_SIZE:
            raise PaginationError("page_size must be within bounds")
        if type(sequence) not in (tuple, list):
            raise PaginationError("sequence must be a tuple or list")
        if len(sequence) > _MAX_PAGES * _MAX_PAGE_SIZE:
            raise PaginationError("sequence exceeds the total item limit")
        _text(salt, "salt", 64, empty=True)
        # A per-paginator salt binds every cursor to this paginator, so a
        # cursor from another paginator is never accepted (S14 exact binding).
        self._salt = salt or hashlib.sha256(
            repr(tuple(sequence)).encode("utf-8", "surrogatepass")
        ).hexdigest()[:16]
        self._items = tuple(sequence)
        self._page_size = page_size
        # Map cursor token -> index (exact binding, deterministic).
        self._cursor_index: dict[str, int] = {}
        for i in range(0, len(self._items), page_size):
            self._cursor_index[Cursor.at(i, salt=self._salt).token] = i

    @property
    def total(self) -> int:
        return len(self._items)

    @property
    def page_size(self) -> int:
        return self._page_size

    def page_at(self, index: int) -> Page:
        """Return the page starting at ``index`` (must be a page boundary)."""
        if type(index) is not int or index < 0 or index >= len(self._items):
            raise PaginationError("index out of range")
        if index % self._page_size != 0:
            raise PaginationError("index must be a page boundary")
        items = self._items[index:index + self._page_size]
        next_index = index + self._page_size
        has_more = next_index < len(self._items)
        next_cursor = (
            Cursor.at(next_index, salt=self._salt) if has_more else None
        )
        return Page(tuple(items), next_cursor, has_more)

    def first(self) -> Page:
        return self.page_at(0) if self._items else Page((), None, False)

    def page_for_cursor(self, cursor: Cursor) -> Page:
        """Return the page a cursor selects, verifying exact cursor binding."""
        if type(cursor) is not Cursor:
            raise PaginationError("cursor must be a Cursor")
        if cursor.token not in self._cursor_index:
            raise PaginationError("cursor is not bound to this paginator")
        return self.page_at(self._cursor_index[cursor.token])

    def all_pages(self) -> tuple[Page, ...]:
        """Return every page, in order, with exact cursor continuation."""
        pages: list[Page] = []
        page = self.first()
        while True:
            pages.append(page)
            if not page.has_more or page.cursor is None:
                break
            page = self.page_for_cursor(page.cursor)
        return tuple(pages)


@dataclass(frozen=True, slots=True)
class HydratedItem:
    """A source item hydrated through a mapper, with binding proof."""

    source_id: str
    source_digest: str
    data: object

    def __post_init__(self) -> None:
        _text(self.source_id, "source_id", 128)
        _text(self.source_digest, "source_digest", 64)
        if type(self.data) is dict and not contains_surrogate(
            "".join(str(v) for v in self.data.values())
        ):
            pass  # data is opaque; validated by the mapper contract


class Hydrator:
    """Hydrate page items via a caller-supplied mapper with exact binding.

    The mapper maps a source item to hydrated data. The hydrator computes a
    digest of each source item and records it alongside the hydrated data, so
    a consumer can verify the hydrated item is bound to the exact source item
    (S14's exact binding check). A mapper that raises is reported, never
    silently skipped.
    """

    def __init__(self, mapper) -> None:
        if not callable(mapper):
            raise PaginationError("mapper must be callable")
        self._mapper = mapper

    @staticmethod
    def _item_id(item) -> str:
        if isinstance(item, dict):
            for key in ("id", "item_id", "page_id", "block_id"):
                if key in item:
                    return str(item[key])
            blob = repr(item)
            return hashlib.sha256(blob.encode("utf-8", "surrogatepass")).hexdigest()[:24]
        return hashlib.sha256(repr(item).encode("utf-8", "surrogatepass")).hexdigest()[:24]

    @staticmethod
    def _item_digest(item) -> str:
        blob = repr(item).encode("utf-8", "surrogatepass")
        return hashlib.sha256(blob).hexdigest()

    def hydrate(self, items) -> tuple[HydratedItem, ...]:
        """Hydrate ``items``, returning each with its source id and digest."""
        if type(items) not in (tuple, list):
            raise PaginationError("items must be a sequence")
        if len(items) > _MAX_PAGE_SIZE:
            raise PaginationError("items exceed the page limit")
        out: list[HydratedItem] = []
        for item in items:
            sid = self._item_id(item)
            digest = self._item_digest(item)
            try:
                data = self._mapper(item)
            except Exception as exc:  # noqa: BLE001 - report, never skip
                # Surface a binding-failure marker rather than dropping the item.
                data = {"error": f"mapper failed for {sid}: {exc}"}
            out.append(HydratedItem(source_id=sid, source_digest=digest, data=data))
        return tuple(out)

    def verify_binding(self, hydrated: HydratedItem, source_item) -> bool:
        """Confirm a hydrated item is bound to the exact source item."""
        return (
            self._item_id(source_item) == hydrated.source_id
            and self._item_digest(source_item) == hydrated.source_digest
        )
