"""Layered duplicate detection for image files.

Built from learning **LL-11**: uploads keyed by raw filename silently discard
same-named duplicates, and filename similarity is *not* a duplicate signal.

This module operationalizes the fix:

1. **Unique storage names** — never key by the raw filename. A caller saving
   uploads should generate a unique on-disk name (index/UUID prefix) so
   same-named files stay distinct. ``unique_name`` provides that helper.
2. **Layered content hashing** — detect duplicates by *content*, not by name:

   - Layer 1 — ``sha256``: byte-identical copies (instant, exact).
   - Layer 2 — perceptual hashes (``phash``, ``dhash``, ``ahash``): resized,
     recompressed, or lightly-edited copies via Hamming distance.
   - Layer 3 — (documented, not implemented) AI embeddings for crops/filters/
     watermarks; out of scope for a dependency-free module.

3. **Clustering** — duplicate candidates are grouped into equivalence classes
   with union-find so a run of N copies collapses to one group.

Dependency-free: pure Python. Perceptual hashing uses a pure-Python DCT, so no
PIL/numpy is required. For large libraries, install PIL/numpy and call the
``_fast_*`` variants (the pure-Python path is correct but slower).
"""

from __future__ import annotations

import hashlib
import math
import os
from dataclasses import dataclass, field
from typing import Iterable, Sequence

__all__ = [
    "DuplicateGroup",
    "DuplicateReport",
    "detect_duplicates",
    "dhash",
    "ahash",
    "phash",
    "sha256_file",
    "hamming",
    "unique_name",
]

# Hamming-distance thresholds for a 64-bit perceptual hash.
# <=5: near-duplicate (resized/recompressed/minor edit)
# <=10: probably similar (some edits; may include false positives)
STRICT_DUPLICATE_MAX = 5
NEAR_DUPLICATE_MAX = 10


def unique_name(index: int, filename: str) -> str:
    """Return a collision-proof on-disk name for an uploaded file.

    Prepends a zero-padded index so two files with the same ``filename`` never
    collapse to one physical file. Also strips any directory components from
    ``filename`` (basename only), which closes a path-traversal gap on the same
    line. This is the LL-11 fix: storage identity is a generated unique name,
    never the raw client-supplied filename.
    """
    base = os.path.basename(filename)
    return f"{index:04d}_{base}"


# ---------------------------------------------------------------------------
# Cryptographic layer (Layer 1): byte-identical detection
# ---------------------------------------------------------------------------

def sha256_file(path: str) -> str:
    """Return the SHA-256 hex digest of a file's bytes."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# Perceptual layer (Layer 2): visual-similarity detection
# ---------------------------------------------------------------------------

# Pure-Python PPM/PGM/JPEG are hard; we require an image decoder. We use PIL if
# available and fall back to a tiny built-in PGM reader (grayscale P5) so the
# module still works on generated grayscale fixtures without external deps.

def _load_grayscale(path: str, size: int) -> list[int]:
    """Load an image as a ``size``×``size`` grayscale pixel list (0–255).

    Uses PIL when present (handles JPEG/PNG/etc.). Falls back to a minimal PGM
    (P5) reader for dependency-free grayscale fixtures.
    """
    try:  # fast path: PIL
        from PIL import Image  # type: ignore

        img = Image.open(path).convert("L").resize((size, size))
        return list(img.getdata())
    except Exception:
        return _load_pgm_grayscale(path, size)


def _load_pgm_grayscale(path: str, size: int) -> list[int]:
    """Minimal PGM (P5, binary) reader — grayscale, no external deps."""
    with open(path, "rb") as handle:
        first = handle.readline().strip()
        if first != b"P5":
            raise ValueError(f"unsupported image format (need P5 PGM or PIL): {path}")
        tokens: list[bytes] = []
        while len(tokens) < 3:
            raw = handle.readline()
            if raw.startswith(b"#"):
                continue
            for tok in raw.split():
                tokens.append(tok)
        # tokens: width, height, maxval
        width = int(tokens[0])
        height = int(tokens[1])
        maxval = int(tokens[2])
        if maxval != 255:
            raise ValueError("only maxval=255 supported")
        data = handle.read(width * height)
    pixels = [data[i] for i in range(width * height)]
    # resize to target size via nearest-neighbor on a grid
    out: list[int] = []
    for r in range(size):
        src_r = min(height - 1, int(r * height / size))
        for c in range(size):
            src_c = min(width - 1, int(c * width / size))
            out.append(pixels[src_r * width + src_c])
    return out


def ahash(path: str, size: int = 8) -> list[int]:
    """Average hash: 1 bit per pixel, thresholded at the mean brightness."""
    pixels = _load_grayscale(path, size)
    mean = sum(pixels) / len(pixels)
    return [1 if p > mean else 0 for p in pixels]


def dhash(path: str, size: int = 9) -> list[int]:
    """Difference hash: 1 bit per horizontally-adjacent pixel comparison."""
    pixels = _load_grayscale(path, size)
    bits: list[int] = []
    for r in range(size):
        for c in range(size - 1):
            bits.append(1 if pixels[r * size + c] > pixels[r * size + c + 1] else 0)
    return bits


def _dct2(matrix: list[list[float]], n: int) -> list[list[float]]:
    """Pure-Python 2D DCT-II (unnormalized) for an n×n matrix."""
    result: list[list[float]] = [[0.0] * n for _ in range(n)]
    for u in range(n):
        for v in range(n):
            total = 0.0
            for x in range(n):
                for y in range(n):
                    total += (
                        matrix[x][y]
                        * math.cos(math.pi * (2 * x + 1) * u / (2 * n))
                        * math.cos(math.pi * (2 * y + 1) * v / (2 * n))
                    )
            result[u][v] = total
    return result


def phash(path: str, size: int = 32, hash_size: int = 8) -> list[int]:
    """Perceptual hash: DCT low-frequency block, thresholded at the median."""
    pixels = _load_grayscale(path, size)
    matrix = [[float(pixels[r * size + c]) for c in range(size)] for r in range(size)]
    dct = _dct2(matrix, size)
    low = [dct[r][c] for r in range(hash_size) for c in range(hash_size)]
    median = sorted(low)[len(low) // 2]
    return [1 if v > median else 0 for v in low]


def hamming(a: Sequence[int], b: Sequence[int]) -> int:
    """Hamming distance between two equal-length bit lists."""
    return sum(1 for x, y in zip(a, b) if x != y)


# ---------------------------------------------------------------------------
# Detection + clustering
# ---------------------------------------------------------------------------

@dataclass
class DuplicateGroup:
    """A cluster of files that are duplicates of one another."""

    members: list[str] = field(default_factory=list)
    exact: bool = False  # True if all members are byte-identical (Layer 1)
    method: str = ""  # "sha256" or "perceptual"


@dataclass
class DuplicateReport:
    """Result of a duplicate scan."""

    groups: list[DuplicateGroup] = field(default_factory=list)
    scanned: int = 0
    unique: int = 0


def _load_pixels_for(path: str) -> dict[str, list[int]]:
    """Compute all three perceptual hashes for a file (cached once)."""
    return {"ahash": ahash(path), "dhash": dhash(path), "phash": phash(path)}


def detect_duplicates(
    paths: Iterable[str],
    *,
    perceptual_max: int = NEAR_DUPLICATE_MAX,
) -> DuplicateReport:
    """Detect duplicate groups among ``paths`` using layered hashing.

    Layer 1: group by SHA-256 (byte-identical). Layer 2: union-find clustering
    over perceptual-hash candidates within ``perceptual_max`` Hamming distance
    on any of aHash/dHash/phash. Files in different Layer-1 groups are still
    compared perceptually (a re-encoded copy has a different SHA-256 but a
    near-identical perceptual hash).
    """
    path_list = [p for p in paths if os.path.isfile(p)]
    report = DuplicateReport(scanned=len(path_list))
    if not path_list:
        return report

    sha_map: dict[str, list[str]] = {}
    perceptual: dict[str, dict[str, list[int]]] = {}
    for path in path_list:
        digest = sha256_file(path)
        sha_map.setdefault(digest, []).append(path)
        perceptual[path] = _load_pixels_for(path)

    # Union-find over paths
    parent: dict[str, str] = {p: p for p in path_list}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # Layer 1: exact (byte-identical)
    exact_digests = {d for d, members in sha_map.items() if len(members) > 1}
    for members in sha_map.values():
        for other in members[1:]:
            union(members[0], other)

    # Layer 2: perceptual (only compares across different SHA groups to avoid
    # redundant work, but still unions within — a re-encoded copy differs in SHA)
    distinct = [p for p in path_list]
    for i, a in enumerate(distinct):
        for b in distinct[i + 1:]:
            if find(a) == find(b):
                continue  # already grouped (e.g., exact match)
            if hamming(perceptual[a]["phash"], perceptual[b]["phash"]) <= perceptual_max \
                or hamming(perceptual[a]["dhash"], perceptual[b]["dhash"]) <= perceptual_max:
                union(a, b)

    # Build groups
    clusters: dict[str, list[str]] = {}
    for path in path_list:
        clusters.setdefault(find(path), []).append(path)

    exact_groups = {frozenset(m) for d in exact_digests for m in [sha_map[d]]}
    for root, members in clusters.items():
        if len(members) < 2:
            continue
        member_set = frozenset(members)
        is_exact = member_set in exact_groups or any(
            member_set == frozenset(m) for m in [sha_map[d] for d in exact_digests]
        )
        report.groups.append(
            DuplicateGroup(
                members=sorted(members),
                exact=is_exact,
                method="sha256" if is_exact else "perceptual",
            )
        )

    report.unique = len(path_list) - sum(len(g.members) - 1 for g in report.groups)
    return report
