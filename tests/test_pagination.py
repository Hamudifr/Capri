"""Tests for pagination and hydration (Notion skill S14)."""
from __future__ import annotations

import unittest

from capri_runtime.pagination import (
    Cursor,
    Hydrator,
    PaginationError,
    Paginator,
)


class CursorTests(unittest.TestCase):
    def test_cursor_deterministic(self) -> None:
        self.assertEqual(Cursor.at(5).token, Cursor.at(5).token)

    def test_cursor_different_positions_differ(self) -> None:
        self.assertNotEqual(Cursor.at(5).token, Cursor.at(6).token)

    def test_cursor_invalid_index(self) -> None:
        with self.assertRaises(PaginationError):
            Cursor.at(-1)


class PaginatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.items = list(range(25))  # 25 items, page size 10
        self.pager = Paginator(self.items, page_size=10)

    def test_total_and_page_size(self) -> None:
        self.assertEqual(self.pager.total, 25)
        self.assertEqual(self.pager.page_size, 10)

    def test_first_page(self) -> None:
        page = self.pager.first()
        self.assertEqual(page.items, tuple(range(10)))
        self.assertTrue(page.has_more)
        self.assertIsNotNone(page.cursor)

    def test_page_for_cursor_exact_binding(self) -> None:
        first = self.pager.first()
        second = self.pager.page_for_cursor(first.cursor)
        self.assertEqual(second.items, tuple(range(10, 20)))

    def test_third_page(self) -> None:
        first = self.pager.first()
        second = self.pager.page_for_cursor(first.cursor)
        third = self.pager.page_for_cursor(second.cursor)
        self.assertEqual(third.items, tuple(range(20, 25)))
        self.assertFalse(third.has_more)
        self.assertIsNone(third.cursor)

    def test_all_pages_in_order(self) -> None:
        pages = self.pager.all_pages()
        self.assertEqual(len(pages), 3)
        collected = [i for p in pages for i in p.items]
        self.assertEqual(collected, list(range(25)))
        # Each page's cursor selects the next page exactly.
        for p in pages[:-1]:
            self.assertTrue(p.has_more)

    def test_cursor_not_bound_raises(self) -> None:
        # A cursor from a different paginator is not bound.
        other = Paginator(list(range(100)), page_size=10).first()
        with self.assertRaises(PaginationError):
            self.pager.page_for_cursor(other.cursor)

    def test_unbound_token_raises(self) -> None:
        with self.assertRaises(PaginationError):
            self.pager.page_for_cursor(Cursor("bogus-token"))

    def test_page_at_requires_boundary(self) -> None:
        with self.assertRaises(PaginationError):
            self.pager.page_at(3)  # not a page boundary

    def test_page_at_out_of_range(self) -> None:
        with self.assertRaises(PaginationError):
            self.pager.page_at(100)

    def test_empty_sequence(self) -> None:
        pager = Paginator([], page_size=10)
        page = pager.first()
        self.assertEqual(page.items, ())
        self.assertFalse(page.has_more)

    def test_invalid_page_size(self) -> None:
        with self.assertRaises(PaginationError):
            Paginator([1, 2, 3], page_size=0)
        with self.assertRaises(PaginationError):
            Paginator([1, 2, 3], page_size=101)

    def test_invalid_sequence_type(self) -> None:
        with self.assertRaises(PaginationError):
            Paginator("not-a-sequence")  # type: ignore[arg-type]

    def test_exact_page_size(self) -> None:
        # 20 items, page size 10 -> exactly 2 full pages, second has no more.
        pager = Paginator(list(range(20)), page_size=10)
        pages = pager.all_pages()
        self.assertEqual(len(pages), 2)
        self.assertFalse(pages[1].has_more)


class HydratorTests(unittest.TestCase):
    def test_hydrate_binds_source(self) -> None:
        items = [{"id": "a", "v": 1}, {"id": "b", "v": 2}]
        hydrator = Hydrator(lambda item: {"value": item["v"], "doubled": item["v"] * 2})
        hydrated = hydrator.hydrate(items)
        self.assertEqual(len(hydrated), 2)
        self.assertEqual(hydrated[0].source_id, "a")
        self.assertEqual(hydrated[0].data, {"value": 1, "doubled": 2})

    def test_verify_binding(self) -> None:
        items = [{"id": "x", "v": 10}]
        hydrator = Hydrator(lambda item: {"v": item["v"]})
        hydrated = hydrator.hydrate(items)[0]
        self.assertTrue(hydrator.verify_binding(hydrated, items[0]))

    def test_verify_binding_detects_tampering(self) -> None:
        items = [{"id": "x", "v": 10}]
        hydrator = Hydrator(lambda item: {"v": item["v"]})
        hydrated = hydrator.hydrate(items)[0]
        # Tampered source (changed content) fails binding.
        self.assertFalse(hydrator.verify_binding(hydrated, {"id": "x", "v": 99}))

    def test_verify_binding_detects_id_swap(self) -> None:
        items = [{"id": "x", "v": 10}]
        hydrator = Hydrator(lambda item: {"v": item["v"]})
        hydrated = hydrator.hydrate(items)[0]
        self.assertFalse(hydrator.verify_binding(hydrated, {"id": "y", "v": 10}))

    def test_mapper_error_reported_not_skipped(self) -> None:
        items = [{"id": "a"}, {"id": "b"}]

        def boom(item):
            if item["id"] == "b":
                raise RuntimeError("boom")
            return {"ok": item["id"]}

        hydrator = Hydrator(boom)
        hydrated = hydrator.hydrate(items)
        self.assertEqual(len(hydrated), 2)  # not dropped
        self.assertIn("error", hydrated[1].data)

    def test_hydrate_requires_sequence(self) -> None:
        hydrator = Hydrator(lambda item: item)
        with self.assertRaises(PaginationError):
            hydrator.hydrate("not-a-sequence")  # type: ignore[arg-type]

    def test_hydrate_page_limit(self) -> None:
        hydrator = Hydrator(lambda item: item)
        big = [{"id": i} for i in range(101)]
        with self.assertRaises(PaginationError):
            hydrator.hydrate(big)

    def test_non_dict_item_hydrated(self) -> None:
        hydrator = Hydrator(lambda item: {"value": item})
        hydrated = hydrator.hydrate(["hello", "world"])
        self.assertEqual(hydrated[0].data, {"value": "hello"})
        self.assertTrue(hydrator.verify_binding(hydrated[0], "hello"))


if __name__ == "__main__":
    unittest.main()
