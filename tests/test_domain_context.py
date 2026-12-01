"""Tests for capri_runtime.domain_context - domain-term glossary governance."""
from __future__ import annotations

import unittest

from capri_runtime.domain_context import (
    DomainContextError,
    DomainTerm,
    TermRegistry,
    TermStatus,
)


def _term(name="t", definition="a definition",
          status=TermStatus.CONFIRMED, source="contracts/x.md"):
    return DomainTerm(name, definition, status, source)


class DomainTermTests(unittest.TestCase):

    def test_valid_term(self) -> None:
        t = _term("order", "a purchase record")
        self.assertEqual(t.name, "order")
        self.assertEqual(t.status, TermStatus.CONFIRMED)

    def test_invalid_name_rejected(self) -> None:
        with self.assertRaises(DomainContextError):
            _term("", source="s")
        with self.assertRaises(DomainContextError):
            _term("x" * 129, source="s")

    def test_empty_definition_rejected(self) -> None:
        with self.assertRaises(DomainContextError):
            _term(definition="   ")

    def test_empty_source_rejected(self) -> None:
        # Terms must be traceable to evidence.
        with self.assertRaises(DomainContextError):
            _term(source="")
        with self.assertRaises(DomainContextError):
            _term(source="   ")

    def test_invalid_status_rejected(self) -> None:
        with self.assertRaises(DomainContextError):
            _term(status="maybe")

    def test_related_must_be_tuple_of_str(self) -> None:
        with self.assertRaises(DomainContextError):
            DomainTerm("t", "d", TermStatus.CONFIRMED, "s", "not-a-tuple")


class TermRegistryTests(unittest.TestCase):

    def test_add_and_get(self) -> None:
        reg = TermRegistry()
        reg.add(_term("order", "a purchase record"))
        self.assertEqual(reg.count, 1)
        self.assertEqual(reg.get("order").definition, "a purchase record")

    def test_confirmed_and_needs_confirmation_views(self) -> None:
        reg = TermRegistry()
        reg.add(_term("cancellation", status=TermStatus.CONFIRMED))
        reg.add(_term("partial_cancel", status=TermStatus.NEEDS_CONFIRMATION))
        self.assertEqual([t.name for t in reg.confirmed], ["cancellation"])
        self.assertEqual([t.name for t in reg.needs_confirmation], ["partial_cancel"])

    def test_confirm_resolves_a_term(self) -> None:
        reg = TermRegistry()
        reg.add(_term("partial_cancel", status=TermStatus.NEEDS_CONFIRMATION))
        updated = reg.confirm("partial_cancel")
        self.assertEqual(updated.status, TermStatus.CONFIRMED)
        self.assertEqual([t.name for t in reg.needs_confirmation], [])
        self.assertEqual([t.name for t in reg.confirmed], ["partial_cancel"])

    def test_confirm_missing_raises(self) -> None:
        with self.assertRaises(DomainContextError):
            TermRegistry().confirm("nope")

    def test_bounded_fifo_eviction(self) -> None:
        reg = TermRegistry(max_terms=2)
        for i in range(4):
            reg.add(_term(f"t{i}"))
        self.assertEqual(reg.count, 2)
        self.assertEqual(sorted(t.name for t in reg.terms), ["t2", "t3"])

    def test_re_add_replaces_without_growing(self) -> None:
        reg = TermRegistry(max_terms=2)
        reg.add(_term("a"))
        reg.add(_term("a", definition="updated"))
        self.assertEqual(reg.count, 1)
        self.assertEqual(reg.get("a").definition, "updated")

    def test_invalid_max_terms_rejected(self) -> None:
        with self.assertRaises(DomainContextError):
            TermRegistry(max_terms=0)
        with self.assertRaises(DomainContextError):
            TermRegistry(max_terms=2000)

    def test_invalid_add_rejected(self) -> None:
        with self.assertRaises(DomainContextError):
            TermRegistry().add("not-a-term")


if __name__ == "__main__":
    unittest.main()
