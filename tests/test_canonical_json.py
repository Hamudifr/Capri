"""Tests for the shared canonical JSON primitive (S31).

This is the single canonical serialization reference for all Capri integrity
modules. The suite pins the deterministic contract and, critically, the scalar
handling that distinguishes it from the per-module reimplementations it
replaces (notably ``provenance.py``'s ``str(value)`` divergence where ``True``
became ``"True"``).
"""
from __future__ import annotations

import hashlib
import json
import unittest

from capri_core.canonical_json import (
    CanonicalJsonError,
    canonical_json,
    canonical_json_bytes,
    content_digest,
)


class TestDeterminism(unittest.TestCase):
    def test_dict_keys_sorted(self) -> None:
        self.assertEqual(canonical_json({"b": 1, "a": 2}), '{"a":2,"b":1}')

    def test_compact_separators(self) -> None:
        self.assertEqual(canonical_json({"a": 1}), '{"a":1}')

    def test_non_ascii_preserved(self) -> None:
        self.assertEqual(canonical_json({"k": "café"}), '{"k":"café"}')

    def test_nested_sorted(self) -> None:
        value = {"z": {"y": 1, "x": 2}, "a": 3}
        self.assertEqual(
            canonical_json(value), '{"a":3,"z":{"x":2,"y":1}}'
        )

    def test_list_order_preserved(self) -> None:
        # Lists are ordered; only object keys are sorted.
        self.assertEqual(canonical_json([3, 1, 2]), "[3,1,2]")

    def test_matches_json_dumps_canonical_form(self) -> None:
        value = {"b": [1, 2], "a": "x"}
        expected = json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
        self.assertEqual(canonical_json(value), expected)


class TestScalarHandling(unittest.TestCase):
    """The core divergence fix: scalars serialize via json.dumps, not str()."""

    def test_boolean_true_is_json_true(self) -> None:
        # provenance.py's str(True) produced "True"; canonical must be "true".
        self.assertEqual(canonical_json(True), "true")

    def test_boolean_false_is_json_false(self) -> None:
        self.assertEqual(canonical_json(False), "false")

    def test_none_is_json_null(self) -> None:
        self.assertEqual(canonical_json(None), "null")

    def test_integer(self) -> None:
        self.assertEqual(canonical_json(42), "42")

    def test_float(self) -> None:
        self.assertEqual(canonical_json(3.5), "3.5")

    def test_string(self) -> None:
        self.assertEqual(canonical_json("hi"), '"hi"')

    def test_empty_containers(self) -> None:
        self.assertEqual(canonical_json({}), "{}")
        self.assertEqual(canonical_json([]), "[]")


class TestReturnTypes(unittest.TestCase):
    def test_default_returns_str(self) -> None:
        result = canonical_json({"a": 1})
        self.assertIsInstance(result, str)

    def test_as_bytes_returns_bytes(self) -> None:
        result = canonical_json({"a": 1}, as_bytes=True)
        self.assertIsInstance(result, bytes)
        self.assertEqual(result, b'{"a":1}')

    def test_canonical_json_bytes_helper(self) -> None:
        self.assertEqual(canonical_json_bytes({"a": 1}), b'{"a":1}')

    def test_str_and_bytes_agree(self) -> None:
        value = {"k": "café"}
        self.assertEqual(canonical_json(value, as_bytes=True),
                         canonical_json(value).encode("utf-8"))


class TestRejections(unittest.TestCase):
    def test_nan_rejected(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            canonical_json(float("nan"))

    def test_infinity_rejected(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            canonical_json(float("inf"))

    def test_nested_nan_rejected(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            canonical_json({"x": float("nan")})

    def test_non_serializable_object_rejected(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            canonical_json({"x": object()})

    def test_set_rejected(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            canonical_json({"x": {1, 2, 3}})

    def test_lone_surrogate_rejected(self) -> None:
        # A lone surrogate cannot be UTF-8 encoded.
        with self.assertRaises(CanonicalJsonError):
            canonical_json({"k": "\ud800"})

    def test_error_is_valueerror_subclass(self) -> None:
        # Callers catching ValueError keep working.
        self.assertTrue(issubclass(CanonicalJsonError, ValueError))


class TestCrossModuleConsistency(unittest.TestCase):
    """The whole point: one value, one canonical form, everywhere."""

    def test_boolean_consistent_across_shapes(self) -> None:
        # Same logical value in different containers yields consistent scalars.
        self.assertEqual(canonical_json({"flag": True}), '{"flag":true}')
        self.assertEqual(canonical_json([True, False]), "[true,false]")
        self.assertEqual(canonical_json(True), "true")

    def test_deep_structure_digest_stable(self) -> None:
        value = {
            "record": {"id": "r1", "tags": ["a", "b"]},
            "meta": {"z": 1, "a": 2},
        }
        self.assertEqual(canonical_json(value),
                         canonical_json(value))  # deterministic
        # Reordering object keys must not change the canonical form.
        reordered = {
            "meta": {"a": 2, "z": 1},
            "record": {"tags": ["a", "b"], "id": "r1"},
        }
        self.assertEqual(canonical_json(value), canonical_json(reordered))


class TestContentDigest(unittest.TestCase):
    """content_digest is the SHA-256 of the canonical form — one digest per value."""

    def test_digest_is_64_hex_chars(self) -> None:
        digest = content_digest({"a": 1})
        self.assertEqual(len(digest), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in digest))

    def test_digest_matches_canonical_sha256(self) -> None:
        value = {"b": 2, "a": 1}
        expected = hashlib.sha256(
            canonical_json(value, as_bytes=True)
        ).hexdigest()
        self.assertEqual(content_digest(value), expected)

    def test_digest_is_deterministic(self) -> None:
        value = {"record": {"id": "r1"}, "meta": {"z": 1, "a": 2}}
        self.assertEqual(content_digest(value), content_digest(value))

    def test_digest_independent_of_key_order(self) -> None:
        self.assertEqual(
            content_digest({"a": 1, "b": 2}),
            content_digest({"b": 2, "a": 1}),
        )

    def test_digest_differs_for_different_values(self) -> None:
        self.assertNotEqual(content_digest({"a": 1}), content_digest({"a": 2}))

    def test_digest_scalar_boolean_uses_canonical_form(self) -> None:
        # Same divergence fix: digest of True must match canonical "true".
        expected = hashlib.sha256(b"true").hexdigest()
        self.assertEqual(content_digest(True), expected)

    def test_digest_rejects_non_serializable(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            content_digest({"x": object()})

    def test_digest_rejects_nan(self) -> None:
        with self.assertRaises(CanonicalJsonError):
            content_digest({"x": float("nan")})


class TestAdoptionConsistency(unittest.TestCase):
    """S33 adoption: action_capsule now digests via the shared primitives.

    Locks in the fact that the shared ``content_digest`` agrees with the
    canonical form action_capsule has always produced, so the migration is
    digest-identical and backward-compatible.
    """

    def test_action_capsule_digest_matches_shared(self) -> None:
        from capri_core.action_capsule import _content_digest

        value = {"event": "dispatch", "state": "authorized", "data": {"z": 1, "a": [1, 2]}}
        self.assertEqual(_content_digest(value), content_digest(value))

    def test_ledger_canonical_matches_shared(self) -> None:
        from capri_core.ledger import _canonical as ledger_canonical

        value = {"run_id": "r1", "status": "ok", "data": {"z": 1, "a": [1, 2.5, True]}}
        self.assertEqual(ledger_canonical(value), canonical_json(value, as_bytes=True))


if __name__ == "__main__":
    unittest.main()
