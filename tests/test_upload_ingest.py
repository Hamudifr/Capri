"""Tests for content-addressed upload ingestion (S34, LL-11 evolution).

The core guarantee under test: duplicates are found at the boundary *without
the user renaming files* — incoming files may share colliding filenames, and
the content-addressed ingest still groups the duplicate pairs. No file is lost
to a filename collision.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from capri_runtime.upload_ingest import (
    IncomingFile,
    ingest_files,
)


def write_pgm(path: str, width: int, height: int, pixels: list[int]) -> None:
    data = bytes(pixels[: width * height])
    with open(path, "wb") as handle:
        handle.write(f"P5\n{width} {height}\n255\n".encode())
        handle.write(data)


def ramp_bytes(width: int, height: int, seed: int = 0) -> bytes:
    pix = [
        (r * 255 // max(height - 1, 1) + c * 255 // max(width - 1, 1) + seed) % 256
        for r in range(height)
        for c in range(width)
    ]
    return f"P5\n{width} {height}\n255\n".encode() + bytes(pix)


class TestContentAddressedIngest(unittest.TestCase):
    def test_duplicates_found_with_colliding_filenames(self) -> None:
        """The LL-11 scenario: 2 uniques + 2 duplicates, all sharing names.

        No renaming required — the user sends duplicate copies under the SAME
        filenames as the originals, and the ingest still finds the 2 pairs.
        """
        with tempfile.TemporaryDirectory() as d:
            # Build the 3 unique file contents as raw bytes.
            content_a = ramp_bytes(32, 32, seed=0)
            content_b = ramp_bytes(32, 32, seed=120)
            content_c = ramp_bytes(32, 32, seed=200)

            # 5 incoming files: 3 uniques + 2 duplicates that COLLIDE on name.
            # The duplicates reuse the exact filenames of their originals.
            incoming = [
                IncomingFile("photo.pgm", content_a),   # unique A
                IncomingFile("shot.pgm", content_b),     # unique B
                IncomingFile("other.pgm", content_c),    # unique C
                IncomingFile("photo.pgm", content_a),    # duplicate of A (same name!)
                IncomingFile("shot.pgm", content_b),     # duplicate of B (same name!)
            ]

            report = ingest_files(d, incoming)

            # All 5 files were stored (none lost to collision).
            self.assertEqual(report.scanned, 5)
            self.assertEqual(len(report.ingested), 5)

            # 2 filename collisions were resolved (photo.pgm, shot.pgm each
            # appeared twice with same name).
            self.assertEqual(report.collisions_resolved, 2)

            # 2 duplicate groups found, despite no renaming.
            self.assertEqual(len(report.duplicate_groups), 2)

            # The A pair and the B pair — matched by content, not by name.
            self.assertTrue(all(g.exact for g in report.duplicate_groups))

            # Unique count: 3 distinct contents.
            self.assertEqual(report.unique_count, 3)

    def test_all_files_preserved_despite_collision(self) -> None:
        """No file is overwritten — every incoming file lands on disk."""
        with tempfile.TemporaryDirectory() as d:
            c1 = ramp_bytes(16, 16, seed=0)
            c2 = ramp_bytes(16, 16, seed=120)  # clearly distinct content, same name
            incoming = [
                IncomingFile("same.pgm", c1),
                IncomingFile("same.pgm", c2),  # collision, different content
            ]
            report = ingest_files(d, incoming)
            # Both stored, collision resolved, NO duplicate group (different content).
            self.assertEqual(len(report.ingested), 2)
            self.assertEqual(report.collisions_resolved, 1)
            self.assertEqual(len(report.duplicate_groups), 0)
            self.assertEqual(report.unique_count, 2)
            # Confirm both files on disk have distinct content.
            paths = report.ingested
            with open(paths[0], "rb") as h:
                a = h.read()
            with open(paths[1], "rb") as h:
                b = h.read()
            self.assertNotEqual(a, b)

    def test_exact_duplicates_grouped(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            c = ramp_bytes(16, 16, seed=5)
            incoming = [
                IncomingFile("a.pgm", c),
                IncomingFile("b.pgm", c),  # different name, same content
            ]
            report = ingest_files(d, incoming)
            self.assertEqual(len(report.duplicate_groups), 1)
            self.assertTrue(report.duplicate_groups[0].exact)
            self.assertEqual(len(report.duplicate_groups[0].members), 2)
            self.assertEqual(report.unique_count, 1)

    def test_no_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            incoming = [
                IncomingFile(f"img{i}.pgm", ramp_bytes(16, 16, seed=i * 30))
                for i in range(4)
            ]
            report = ingest_files(d, incoming)
            self.assertEqual(len(report.duplicate_groups), 0)
            self.assertEqual(report.unique_count, 4)
            self.assertEqual(report.collisions_resolved, 0)

    def test_empty_input(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            report = ingest_files(d, [])
            self.assertEqual(report.scanned, 0)
            self.assertEqual(report.ingested, [])
            self.assertEqual(report.duplicate_groups, [])

    def test_store_dir_created(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            store = os.path.join(parent, "nested", "store")
            c = ramp_bytes(16, 16, seed=9)
            report = ingest_files(store, [IncomingFile("a.pgm", c)])
            self.assertTrue(os.path.isdir(store))
            self.assertEqual(len(report.ingested), 1)

    def test_unique_names_have_index_prefix(self) -> None:
        """Stored files use collision-proof generated names, not raw names."""
        with tempfile.TemporaryDirectory() as d:
            incoming = [IncomingFile("collide.pgm", ramp_bytes(16, 16, seed=i)) for i in range(3)]
            report = ingest_files(d, incoming)
            for stored in report.ingested:
                base = os.path.basename(stored)
                self.assertTrue(base.startswith("0"), f"expected index prefix: {base}")
                self.assertNotEqual(base, "collide.pgm")


if __name__ == "__main__":
    unittest.main()
