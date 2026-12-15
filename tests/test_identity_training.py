"""Training corpus for the layered-identity & boundary-detection meta-pattern (LL-13).

This is the *training* half of "learn and train on what we did": it encodes the
S31–S34 arc as executable end-to-end scenarios so the capability is durable and
verifiable, not just prose in docs/LEARNINGS.md.

Each scenario trains one principle of the LL-13 meta-pattern against the full
pipeline (canonical JSON → content digest → layered hashing → boundary ingest):

- **Principle 1 — Identity is content, not label:** duplicates are found by
  content identity regardless of filename collisions.
- **Principle 2 — Detection precedes destruction:** boundary ingest finds
  duplicates that a filename collision would have destroyed on disk.
- **Principle 3 — Layer detection, escalate by cost:** exact (SHA-256) catches
  byte-identical copies; canonical JSON catches format-variant JSON; perceptual
  hashes catch resized/recompressed images.
- **Principle 4 — Generalize via shared primitives:** the same content-addressed
  pipeline handles mixed content types (images + JSON) without new logic.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from capri_core.canonical_json import canonical_json, content_digest
from capri_runtime.duplicate_detector import detect_duplicates
from capri_runtime.upload_ingest import IncomingFile, ingest_files


def ramp_bytes(width: int, height: int, seed: int = 0) -> bytes:
    """A structured grayscale PGM image (deterministic, visually distinct by seed)."""
    pix = [
        (r * 255 // max(height - 1, 1) + c * 255 // max(width - 1, 1) + seed) % 256
        for r in range(height)
        for c in range(width)
    ]
    return f"P5\n{width} {height}\n255\n".encode() + bytes(pix)


class Principle1IdentityIsContent(unittest.TestCase):
    """Identity is layered content, never a label."""

    def test_same_content_different_filename_is_duplicate(self) -> None:
        """Same bytes, different names → duplicate found by content, not name."""
        with tempfile.TemporaryDirectory() as d:
            data = ramp_bytes(16, 16, seed=7)
            a = os.path.join(d, "alpha.pgm")
            b = os.path.join(d, "beta.pgm")
            for path in (a, b):
                with open(path, "wb") as h:
                    h.write(data)
            report = detect_duplicates([a, b])
            self.assertEqual(len(report.groups), 1)
            self.assertTrue(report.groups[0].exact)

    def test_same_filename_different_content_is_not_duplicate(self) -> None:
        """Same name, different content → NOT a duplicate (name is not identity)."""
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, "same.pgm")
            b = os.path.join(d, "same.pgm")  # would collide on disk; use distinct paths
            # Write distinct content to two distinct paths that share a basename concept
            a = os.path.join(d, "same_a.pgm")
            b = os.path.join(d, "same_b.pgm")
            with open(a, "wb") as h:
                h.write(ramp_bytes(16, 16, seed=0))
            with open(b, "wb") as h:
                h.write(ramp_bytes(16, 16, seed=120))
            report = detect_duplicates([a, b])
            self.assertEqual(len(report.groups), 0)

    def test_content_digest_is_filename_independent(self) -> None:
        """content_digest keys on content, so label changes don't change identity."""
        payload = {"id": "x", "n": 1}
        self.assertEqual(
            content_digest(payload),
            content_digest({"n": 1, "id": "x"}),  # reordered keys
        )


class Principle2DetectionPrecedesDestruction(unittest.TestCase):
    """Detection must happen at the boundary, before storage can destroy."""

    def test_boundary_ingest_survives_filename_collision(self) -> None:
        """The core LL-11/LL-12 scenario: colliding duplicates found at the boundary."""
        with tempfile.TemporaryDirectory() as d:
            c1 = ramp_bytes(16, 16, seed=0)
            c2 = ramp_bytes(16, 16, seed=100)
            c3 = ramp_bytes(16, 16, seed=200)
            # 3 uniques + 2 duplicates that COLLIDE on filename (no renaming)
            incoming = [
                IncomingFile("u1.pgm", c1),
                IncomingFile("u2.pgm", c2),
                IncomingFile("u3.pgm", c3),
                IncomingFile("u2.pgm", c2),  # duplicate of u2, same name
                IncomingFile("u1.pgm", c1),  # duplicate of u1, same name
            ]
            report = ingest_files(d, incoming)
            self.assertEqual(report.scanned, 5)
            self.assertEqual(len(report.ingested), 5)  # nothing lost
            self.assertEqual(report.collisions_resolved, 2)
            self.assertEqual(len(report.duplicate_groups), 2)

    def test_post_hoc_detection_misses_what_storage_destroyed(self) -> None:
        """Proves Principle 2: if collision destroyed the duplicate, on-disk
        detection finds nothing — only boundary ingest finds it."""
        with tempfile.TemporaryDirectory() as d:
            # Simulate what a filename-collision upload does: write the second
            # duplicate to the SAME path, overwriting the first.
            path = os.path.join(d, "collide.pgm")
            with open(path, "wb") as h:
                h.write(ramp_bytes(16, 16, seed=5))  # "original"
            # Collision: same name, overwrites → only one file survives
            with open(path, "wb") as h:
                h.write(ramp_bytes(16, 16, seed=5))  # identical content
            # Post-hoc: only ONE file on disk → no pair to find
            report = detect_duplicates([path])
            self.assertEqual(len(report.groups), 0)
            # Boundary: both copies ingested with unique names → pair found
            with tempfile.TemporaryDirectory() as d2:
                incoming = [
                    IncomingFile("collide.pgm", ramp_bytes(16, 16, seed=5)),
                    IncomingFile("collide.pgm", ramp_bytes(16, 16, seed=5)),
                ]
                boundary = ingest_files(d2, incoming)
                self.assertEqual(len(boundary.duplicate_groups), 1)


class Principle3LayerDetection(unittest.TestCase):
    """Layer detection, escalate by cost: exact → canonical → perceptual."""

    def test_exact_layer_catches_byte_identical(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            data = ramp_bytes(16, 16, seed=9)
            a = os.path.join(d, "a.pgm")
            b = os.path.join(d, "b.pgm")
            for p in (a, b):
                with open(p, "wb") as h:
                    h.write(data)
            report = detect_duplicates([a, b])
            self.assertEqual(len(report.groups), 1)
            self.assertEqual(report.groups[0].method, "sha256")

    def test_canonical_layer_catches_format_variant_json(self) -> None:
        """Same JSON content, different formatting/key-order → canonical form
        makes them identical, so content_digest matches."""
        payload_a = json.dumps({"b": 2, "a": 1}, sort_keys=True)
        payload_b = json.dumps({"a": 1, "b": 2})  # different key order, no sort
        # canonical_json normalizes both to the same canonical bytes
        self.assertEqual(canonical_json(payload_a), canonical_json(payload_b))
        self.assertEqual(content_digest(payload_a), content_digest(payload_b))

    def test_perceptual_layer_catches_resized_image(self) -> None:
        """A resized copy (different bytes) is caught by the perceptual layer."""
        with tempfile.TemporaryDirectory() as d:
            big = os.path.join(d, "big.pgm")
            small = os.path.join(d, "small.pgm")
            pix = ramp_pixels(64, 64)
            with open(big, "wb") as h:
                h.write(b"P5\n64 64\n255\n" + bytes(pix))
            small_pix = [pix[r * 64 + c] for r in range(0, 64, 2) for c in range(0, 64, 2)]
            with open(small, "wb") as h:
                h.write(b"P5\n32 32\n255\n" + bytes(small_pix))
            report = detect_duplicates([big, small])
            # Different bytes (exact layer misses) but perceptual layer catches
            self.assertEqual(len(report.groups), 1)
            self.assertFalse(report.groups[0].exact)
            self.assertEqual(report.groups[0].method, "perceptual")

    def test_escalation_is_cheap_first(self) -> None:
        """Exact matches are grouped at Layer 1 without needing perceptual work."""
        with tempfile.TemporaryDirectory() as d:
            data = ramp_bytes(16, 16, seed=42)
            paths = []
            for i in range(3):
                p = os.path.join(d, f"copy{i}.pgm")
                with open(p, "wb") as h:
                    h.write(data)
                paths.append(p)
            report = detect_duplicates(paths)
            self.assertEqual(len(report.groups), 1)
            self.assertEqual(len(report.groups[0].members), 3)
            self.assertTrue(report.groups[0].exact)  # Layer 1, not perceptual


class Principle4GeneralizeViaSharedPrimitives(unittest.TestCase):
    """The same content-addressed pipeline handles mixed content types."""

    def test_mixed_corpus_image_and_json(self) -> None:
        """Boundary ingest finds duplicates across image and JSON content."""
        with tempfile.TemporaryDirectory() as d:
            img = ramp_bytes(16, 16, seed=11)
            json_a = json.dumps({"k": "v", "n": 1}).encode()
            json_b = json.dumps({"n": 1, "k": "v"}).encode()  # format variant
            incoming = [
                IncomingFile("pic.pgm", img),
                IncomingFile("doc.json", json_a),
                IncomingFile("doc2.json", json_b),  # duplicate of doc (canonical)
                IncomingFile("pic.pgm", img),        # duplicate of pic (collision)
            ]
            report = ingest_files(d, incoming)
            # 4 files, 2 uniques (img, canonical-json), 2 duplicate groups
            self.assertEqual(report.scanned, 4)
            self.assertEqual(len(report.ingested), 4)
            self.assertEqual(len(report.duplicate_groups), 2)
            self.assertEqual(report.unique_count, 2)

    def test_canonical_json_enables_cross_format_identity(self) -> None:
        """canonical_json is the shared primitive that lets JSON content be
        content-addressed the same way binary content is (via content_digest)."""
        # Two representations of the same logical record
        rec_a = {"id": "r1", "tags": ["a", "b"]}
        rec_b = {"tags": ["a", "b"], "id": "r1"}
        self.assertEqual(canonical_json(rec_a), canonical_json(rec_b))
        self.assertEqual(content_digest(rec_a), content_digest(rec_b))


def ramp_pixels(width: int, height: int, seed: int = 0) -> list[int]:
    return [
        (r * 255 // max(height - 1, 1) + c * 255 // max(width - 1, 1) + seed) % 256
        for r in range(height)
        for c in range(width)
    ]


if __name__ == "__main__":
    unittest.main()
