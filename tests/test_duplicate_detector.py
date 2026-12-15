"""Tests for the layered duplicate detector (S33, LL-11).

Uses generated grayscale PGM fixtures so no external image library is required:
byte-identical copies, resized copies (same content, different bytes), and
genuinely distinct images. Verifies all three layers (exact SHA-256, perceptual
hashes, union-find clustering) and the ``unique_name`` collision-proof helper.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from capri_runtime.duplicate_detector import (
    DuplicateReport,
    ahash,
    dhash,
    detect_duplicates,
    hamming,
    phash,
    sha256_file,
    unique_name,
)


def write_pgm(path: str, width: int, height: int, pixels: list[int]) -> None:
    """Write a binary PGM (P5, maxval 255) file."""
    data = bytes(pixels[: width * height])
    with open(path, "wb") as handle:
        handle.write(f"P5\n{width} {height}\n255\n".encode())
        handle.write(data)


def ramp_pixels(width: int, height: int, seed: int = 0) -> list[int]:
    """A smooth grayscale ramp — visually structured, not random noise."""
    return [
        (r * 255 // max(height - 1, 1) + c * 255 // max(width - 1, 1) + seed) % 256
        for r in range(height)
        for c in range(width)
    ]


class TestUniqueName(unittest.TestCase):
    def test_same_filename_gets_unique_prefix(self) -> None:
        a = unique_name(0, "photo.jpg")
        b = unique_name(1, "photo.jpg")
        self.assertEqual(a, "0000_photo.jpg")
        self.assertEqual(b, "0001_photo.jpg")
        self.assertNotEqual(a, b)

    def test_strips_directory_components(self) -> None:
        name = unique_name(2, "../../etc/passwd")
        self.assertEqual(name, "0002_passwd")
        self.assertNotIn("/", name)
        self.assertNotIn("..", name)

    def test_different_names_stay_distinct(self) -> None:
        self.assertNotEqual(
            unique_name(0, "a.jpg"), unique_name(0, "b.jpg")
        )


class TestSha256Layer(unittest.TestCase):
    def test_byte_identical_files_share_digest(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "a.pgm")
            p2 = os.path.join(d, "b.pgm")
            write_pgm(p1, 16, 16, ramp_pixels(16, 16))
            write_pgm(p2, 16, 16, ramp_pixels(16, 16))
            self.assertEqual(sha256_file(p1), sha256_file(p2))

    def test_different_bytes_differ(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "a.pgm")
            p2 = os.path.join(d, "b.pgm")
            write_pgm(p1, 16, 16, ramp_pixels(16, 16, seed=0))
            write_pgm(p2, 16, 16, ramp_pixels(16, 16, seed=100))
            self.assertNotEqual(sha256_file(p1), sha256_file(p2))


class TestPerceptualHashes(unittest.TestCase):
    def test_identical_images_have_zero_hamming(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "a.pgm")
            p2 = os.path.join(d, "b.pgm")
            write_pgm(p1, 32, 32, ramp_pixels(32, 32))
            write_pgm(p2, 32, 32, ramp_pixels(32, 32))
            for h in (ahash, dhash, phash):
                self.assertEqual(hamming(h(p1), h(p2)), 0, h.__name__)

    def test_resized_copy_has_low_phash_distance(self) -> None:
        """A resized version of the same content should be a near-duplicate."""
        with tempfile.TemporaryDirectory() as d:
            big = os.path.join(d, "big.pgm")
            small = os.path.join(d, "small.pgm")
            pix = ramp_pixels(64, 64)
            write_pgm(big, 64, 64, pix)
            # True downscale: sample every other pixel (2x2 block -> 1 pixel)
            small_pix = [pix[r * 64 + c] for r in range(0, 64, 2) for c in range(0, 64, 2)]
            write_pgm(small, 32, 32, small_pix)
            # pHash normalizes to 32x32 internally, so these should be close
            self.assertLessEqual(hamming(phash(big), phash(small)), 10)

    def test_distinct_images_have_high_distance(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "a.pgm")
            p2 = os.path.join(d, "b.pgm")
            write_pgm(p1, 32, 32, ramp_pixels(32, 32, seed=0))
            write_pgm(p2, 32, 32, ramp_pixels(32, 32, seed=128))
            self.assertGreater(hamming(phash(p1), phash(p2)), 10)


class TestDetectDuplicates(unittest.TestCase):
    def test_exact_duplicates_grouped(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, "a.pgm")
            b = os.path.join(d, "b.pgm")  # byte-identical copy
            c = os.path.join(d, "c.pgm")  # distinct
            pix = ramp_pixels(32, 32, seed=0)
            write_pgm(a, 32, 32, pix)
            write_pgm(b, 32, 32, pix)
            write_pgm(c, 32, 32, ramp_pixels(32, 32, seed=200))
            report = detect_duplicates([a, b, c])
            self.assertEqual(len(report.groups), 1)
            self.assertEqual(sorted(report.groups[0].members), sorted([a, b]))
            self.assertTrue(report.groups[0].exact)
            self.assertEqual(report.groups[0].method, "sha256")
            self.assertEqual(report.scanned, 3)
            self.assertEqual(report.unique, 2)

    def test_two_duplicate_pairs(self) -> None:
        """The LL-11 scenario: 2 uniques + 2 duplicates = 2 duplicate pairs."""
        with tempfile.TemporaryDirectory() as d:
            # pair 1: a1 == a2
            a1 = os.path.join(d, "a1.pgm")
            a2 = os.path.join(d, "a2.pgm")
            # pair 2: b1 == b2
            b1 = os.path.join(d, "b1.pgm")
            b2 = os.path.join(d, "b2.pgm")
            pix_a = ramp_pixels(32, 32, seed=0)
            pix_b = ramp_pixels(32, 32, seed=120)
            write_pgm(a1, 32, 32, pix_a)
            write_pgm(a2, 32, 32, pix_a)
            write_pgm(b1, 32, 32, pix_b)
            write_pgm(b2, 32, 32, pix_b)
            report = detect_duplicates([a1, a2, b1, b2])
            self.assertEqual(len(report.groups), 2)
            all_members = {m for g in report.groups for m in g.members}
            self.assertEqual(all_members, {a1, a2, b1, b2})
            for group in report.groups:
                self.assertTrue(group.exact)

    def test_no_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i in range(4):
                p = os.path.join(d, f"img{i}.pgm")
                write_pgm(p, 32, 32, ramp_pixels(32, 32, seed=i * 50))
                paths.append(p)
            report = detect_duplicates(paths)
            self.assertEqual(len(report.groups), 0)
            self.assertEqual(report.unique, 4)

    def test_empty_input(self) -> None:
        report = detect_duplicates([])
        self.assertIsInstance(report, DuplicateReport)
        self.assertEqual(report.scanned, 0)
        self.assertEqual(report.groups, [])


if __name__ == "__main__":
    unittest.main()
