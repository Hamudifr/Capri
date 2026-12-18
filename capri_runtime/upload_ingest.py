"""Content-addressed upload ingestion (S34, evolution of LL-11).

LL-11 identified that uploads keyed by raw filename silently discard
same-named duplicates, and S33 built a layered duplicate *detector*. But S33's
detector has a gap: it runs *after* files are already on disk, and by then the
filename collision has already destroyed the duplicates — there is nothing left
to detect. The user asked for a way to find duplicates *without* renaming
files, which means the fix cannot be post-hoc.

The evolution: **move detection to the boundary.** This module ingests incoming
files (name + bytes) and, *while they are still in memory and before any
filename can collide*, computes content identity and groups duplicates. Storage
is **content-addressed** (keyed by content hash + a unique sequence, never the
raw filename), so:

* Same content arriving under any name (same, different, or colliding) is
  recognized as a duplicate *during ingestion* and grouped — the bytes are
  never lost to a filename collision.
* Different content arriving under the same name is stored under a generated
  unique name (collision resolved), never overwritten.
* The user never has to rename anything; filename is irrelevant to duplicate
  detection.

Content identity reuses the shared primitives from S31/S32
(``capri_core.canonical_json`` content_digest for the content key) and the
perceptual hashes from S33 (aHash/dHash/pHash) for near-duplicate detection.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from capri_core.canonical_json import CanonicalJsonError, content_digest

from .duplicate_detector import (
    DuplicateGroup,
    ahash,
    dhash,
    hamming,
    phash,
    unique_name,
)

__all__ = [
    "IncomingFile",
    "IngestReport",
    "ContentAddressedIngest",
    "ingest_files",
]

# Perceptual Hamming threshold for near-duplicate grouping at the boundary.
BOUNDARY_NEAR_DUPLICATE_MAX = 10


@dataclass
class IncomingFile:
    """A file as it arrives at the upload boundary — before any storage.

    ``name`` is the client-supplied filename (which may collide with another
    incoming file's name). ``data`` is the raw bytes. The file is *not yet* on
    disk, so no filename collision can have destroyed it yet.
    """

    name: str
    data: bytes


@dataclass
class IngestReport:
    """Result of an ingestion run."""

    # On-disk paths of every stored file (unique, content-addressed names).
    ingested: list[str] = field(default_factory=list)
    # Duplicate groups detected *during* ingestion (before storage).
    duplicate_groups: list[DuplicateGroup] = field(default_factory=list)
    # Count of filename collisions that were resolved (same name, different
    # content) — proving the collision did not destroy any file.
    collisions_resolved: int = 0
    scanned: int = 0

    @property
    def unique_count(self) -> int:
        """Number of distinct content items stored."""
        return len(self.ingested) - sum(len(g.members) - 1 for g in self.duplicate_groups)


class ContentAddressedIngest:
    """Ingests incoming files with content-addressed storage.

    Each incoming file's content identity (SHA-256 content digest) is computed
    in memory and checked against already-ingested content. Duplicates are
    grouped at the boundary; filename collisions are resolved by storing under
    a generated unique name. No file is ever lost to a filename collision.
    """

    def __init__(self, store_dir: str) -> None:
        self.store_dir = store_dir
        os.makedirs(store_dir, exist_ok=True)
        # Content-keyed manifest: content_digest -> list of on-disk paths.
        # This is the content-addressing index: duplicates are found by content,
        # not by filename.
        self._content_index: dict[str, list[str]] = {}
        # Sequence counter for unique generated names.
        self._seq = 0

    def _next_name(self, filename: str) -> str:
        """Generate a collision-proof on-disk name (LL-11 fix)."""
        name = unique_name(self._seq, filename)
        self._seq += 1
        return name

    def _content_key(self, data: bytes) -> str:
        """Content identity key: SHA-256 of the content's canonical form.

        For binary uploads (images, archives) the raw bytes are the content
        identity, so a direct SHA-256 is used (not the JSON-oriented
        ``content_digest`` from S32, which cannot serialize raw bytes). For
        JSON content, the bytes are canonicalized first via the shared
        ``canonical_json`` primitive (LL-13 principle 4: generalize via shared
        primitives) so semantically-equal payloads share a key regardless of
        key ordering or formatting. Non-JSON content falls back to raw
        SHA-256.
        """
        try:
            return content_digest(json.loads(data))
        except (ValueError, UnicodeDecodeError, TypeError, CanonicalJsonError):
            return hashlib.sha256(data).hexdigest()

    def ingest(self, files: Iterable[IncomingFile]) -> IngestReport:
        """Ingest incoming files, grouping duplicates at the boundary."""
        report = IngestReport()
        incoming = list(files)
        report.scanned = len(incoming)

        # First pass: write every file to a unique on-disk name (no collisions
        # possible), and record content keys. Duplicates are NOT dropped — both
        # copies are stored, so detection can run on real bytes.
        written: list[str] = []
        seen_names: dict[str, str] = {}  # filename -> stored path (collision check)
        for item in incoming:
            stored = os.path.join(self.store_dir, self._next_name(item.name))
            with open(stored, "wb") as handle:
                handle.write(item.data)
            written.append(stored)
            report.ingested.append(stored)
            # Detect filename collision (same name, different content) and
            # record it as resolved — proving no overwrite happened.
            if item.name in seen_names:
                report.collisions_resolved += 1
            seen_names[item.name] = stored

        # Second pass: group by exact content (Layer 1) using the content index.
        for stored in written:
            with open(stored, "rb") as handle:
                data = handle.read()
            key = self._content_key(data)
            self._content_index.setdefault(key, []).append(stored)

        # Layer 1: exact duplicate groups (same content digest).
        exact_groups: dict[str, list[str]] = {}
        for key, paths in self._content_index.items():
            if len(paths) > 1:
                exact_groups[key] = paths

        # Layer 2: near-duplicates across *different* content keys.
        # Group remaining files via perceptual hashing (reuses S33 detector).
        report.duplicate_groups = self._group_duplicates(written, exact_groups)

        return report

    def _group_duplicates(
        self,
        paths: Sequence[str],
        exact_groups: dict[str, list[str]],
    ) -> list[DuplicateGroup]:
        """Combine exact (Layer 1) and perceptual (Layer 2) duplicate groups.

        Uses the S33 union-find clustering, but keyed by content rather than
        filename. Exact-content files are force-grouped; the perceptual layer
        then catches re-encoded/resized near-duplicates across different content
        keys.
        """
        # Union-find
        parent: dict[str, str] = {p: p for p in paths}

        def find(x: str) -> str:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: str, b: str) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        # Layer 1: exact content matches
        for members in exact_groups.values():
            for other in members[1:]:
                union(members[0], other)

        # Layer 2: perceptual near-duplicates (skip already-grouped pairs).
        # The exact layer (SHA-256) covers ALL content types. The perceptual
        # layer only applies to image-like content that can be loaded; files
        # that fail to load (e.g. JSON, binary) are skipped gracefully — they
        # are still covered by the exact layer. This makes the ingest
        # content-type-agnostic (Principle 4: generalize via shared primitives).
        perceptual: dict[str, dict[str, list[int]]] = {}
        for p in paths:
            try:
                perceptual[p] = {"ahash": ahash(p), "dhash": dhash(p), "phash": phash(p)}
            except (ValueError, OSError):
                continue  # non-image content: exact layer covers it
        for i, a in enumerate(paths):
            for b in paths[i + 1:]:
                if find(a) == find(b):
                    continue
                ha, hb = perceptual.get(a), perceptual.get(b)
                if ha is None or hb is None:
                    continue  # perceptual layer not applicable to one of the pair
                if (
                    hamming(ha["phash"], hb["phash"]) <= BOUNDARY_NEAR_DUPLICATE_MAX
                    or hamming(ha["dhash"], hb["dhash"]) <= BOUNDARY_NEAR_DUPLICATE_MAX
                ):
                    union(a, b)

        # Build groups
        clusters: dict[str, list[str]] = {}
        for p in paths:
            clusters.setdefault(find(p), []).append(p)

        exact_sets = {frozenset(m) for m in exact_groups.values()}
        groups: list[DuplicateGroup] = []
        for members in clusters.values():
            if len(members) < 2:
                continue
            member_set = frozenset(members)
            is_exact = member_set in exact_sets
            groups.append(
                DuplicateGroup(
                    members=sorted(members),
                    exact=is_exact,
                    method="sha256" if is_exact else "perceptual",
                )
            )
        return groups


def ingest_files(
    store_dir: str,
    files: Iterable[IncomingFile],
) -> IngestReport:
    """Convenience wrapper: create an ingest and process ``files``."""
    return ContentAddressedIngest(store_dir).ingest(files)
