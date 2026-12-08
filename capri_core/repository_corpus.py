"""Provenance-bound corpus validation for repository-derived knowledge examples.

Repository documentation is a distinct source class from verified task outcomes.
This module validates that class without inserting it into LearningStore or
claiming that repository facts are successful user-task outcomes. It performs
no training, review attestation, or model authorization.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Mapping, Sequence

REPOSITORY_CORPUS_SCHEMA = "capri.repository-knowledge.v1"
REPOSITORY_SPLIT_ALGORITHM = "sha256-task-id-bucket-80-10-10-v1"
MAX_EXAMPLES = 50_000
MAX_SOURCE_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_SOURCE_BYTES = 25 * 1024 * 1024
MAX_CORPUS_TEXT_BYTES = 64 * 1024 * 1024
MAX_EXAMPLE_ID_CHARS = 128
MAX_TASK_ID_CHARS = 128
MAX_CAPABILITY_CHARS = 64
MAX_PROMPT_CHARS = 16_000
MAX_COMPLETION_CHARS = 64_000
MAX_SOURCE_FILES = 10_000
_REVISION_RE = re.compile(r"^[0-9a-f]{40,64}$")
_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\b(?:api[_-]?key|client[_-]?secret|password)\s*[:=]\s*['\"][^'\"\s]{16,}"),
)
_ALLOWED_SOURCE_PREFIXES = ("docs/", "capri_core/", "tests/")
_ALLOWED_ROOT_FILES = frozenset({"README.md", "AGENTS.md", "CONTRIBUTING.md"})


class RepositoryCorpusError(ValueError):
    """Raised when a repository-derived corpus violates its provenance contract."""


@dataclass(frozen=True)
class RepositoryCorpusArtifact:
    """Canonical JSONL and manifest generated from immutable source snapshots."""

    examples_jsonl: str
    manifest_json: str
    examples_sha256: str
    manifest_sha256: str
    example_count: int
    split_counts: Mapping[str, int]


def _bounded_text(value: object, limit: int, label: str) -> str:
    if not isinstance(value, str) or not value or len(value) > limit:
        raise RepositoryCorpusError(f"{label} must be non-empty text of at most {limit} characters")
    if value != value.strip() or any(ord(char) < 32 and char not in "\n\t" for char in value):
        raise RepositoryCorpusError(f"{label} contains invalid whitespace or control characters")
    if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise RepositoryCorpusError(f"{label} contains an invalid Unicode surrogate")
    return value


def _safe_source_path(value: object) -> str:
    path = _bounded_text(value, 512, "source path")
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", path):
        raise RepositoryCorpusError("source path contains unsupported characters")
    if (
        path.startswith("/")
        or "\\" in path
        or any(part in {"", ".", ".."} for part in path.split("/"))
        or ":" in path
    ):
        raise RepositoryCorpusError("source path must be a normalized repository-relative path")
    if path not in _ALLOWED_ROOT_FILES and not path.startswith(_ALLOWED_SOURCE_PREFIXES):
        raise RepositoryCorpusError("source path is outside the repository corpus allowlist")
    if path.lower().endswith((".env", ".pem", ".key", ".p12", ".pfx")):
        raise RepositoryCorpusError("secret-bearing file types are not permitted as corpus sources")
    return path


def _contains_secret_material(value: str) -> bool:
    return any(pattern.search(value) for pattern in _SECRET_PATTERNS)


def split_for_repository_task(task_id: str) -> str:
    """Assign a task group deterministically; related examples never cross splits."""
    digest = hashlib.sha256(task_id.encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:8], "big") % 100
    if bucket < 80:
        return "train"
    if bucket < 90:
        return "validation"
    return "test"


def build_repository_corpus(
    examples: Sequence[Mapping[str, object]],
    source_blobs: Mapping[str, bytes],
    *,
    source_revision: str,
) -> RepositoryCorpusArtifact:
    """Validate candidate examples against exact source bytes and build a manifest.

    The caller must supply a full immutable commit SHA and source file bytes
    fetched from that revision. No example is considered semantically reviewed
    or authorized for training merely because this function accepts it.
    """
    if not isinstance(source_revision, str) or not _REVISION_RE.fullmatch(source_revision):
        raise RepositoryCorpusError("source_revision must be a full Git commit SHA")
    if not isinstance(source_blobs, Mapping) or not 1 <= len(source_blobs) <= MAX_SOURCE_FILES:
        raise RepositoryCorpusError("source_blobs must contain a bounded set of source files")
    if not isinstance(examples, Sequence) or isinstance(examples, (str, bytes)):
        raise RepositoryCorpusError("examples must be a sequence of structured records")
    if not 1 <= len(examples) <= MAX_EXAMPLES:
        raise RepositoryCorpusError("examples must contain between 1 and 100000 records")

    source_hashes: dict[str, str] = {}
    total_source_bytes = 0
    for raw_path, raw_content in source_blobs.items():
        path = _safe_source_path(raw_path)
        if path in source_hashes:
            raise RepositoryCorpusError("duplicate normalized source path")
        if not isinstance(raw_content, bytes):
            raise RepositoryCorpusError("source snapshots must be supplied as exact bytes")
        if len(raw_content) > MAX_SOURCE_FILE_BYTES:
            raise RepositoryCorpusError("source snapshot exceeds the per-file size limit")
        total_source_bytes += len(raw_content)
        if total_source_bytes > MAX_TOTAL_SOURCE_BYTES:
            raise RepositoryCorpusError("source snapshots exceed the total size limit")
        try:
            decoded_content = raw_content.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise RepositoryCorpusError("source snapshots must be valid UTF-8 text") from exc
        if _contains_secret_material(decoded_content):
            raise RepositoryCorpusError("source snapshot contains material matching a secret pattern")
        source_hashes[path] = hashlib.sha256(raw_content).hexdigest()

    normalized: list[dict[str, object]] = []
    seen_ids: set[str] = set()
    seen_pairs: set[str] = set()
    split_counts = {"train": 0, "validation": 0, "test": 0}
    task_splits: dict[str, str] = {}
    total_example_text_bytes = 0
    required_fields = {
        "example_id", "task_id", "capability", "prompt", "completion", "source_paths",
    }
    for raw in examples:
        if not isinstance(raw, Mapping) or set(raw) != required_fields:
            raise RepositoryCorpusError("each example must contain exactly the documented fields")
        example_id = _bounded_text(raw["example_id"], MAX_EXAMPLE_ID_CHARS, "example_id")
        task_id = _bounded_text(raw["task_id"], MAX_TASK_ID_CHARS, "task_id")
        capability = _bounded_text(raw["capability"], MAX_CAPABILITY_CHARS, "capability")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", example_id):
            raise RepositoryCorpusError("example_id contains unsupported characters")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]*", task_id):
            raise RepositoryCorpusError("task_id contains unsupported characters")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", capability):
            raise RepositoryCorpusError("capability contains unsupported characters")
        if any(_contains_secret_material(value) for value in (example_id, task_id, capability)):
            raise RepositoryCorpusError("example metadata contains material matching a secret pattern")
        prompt = _bounded_text(raw["prompt"], MAX_PROMPT_CHARS, "prompt")
        completion = _bounded_text(raw["completion"], MAX_COMPLETION_CHARS, "completion")
        total_example_text_bytes += len(prompt.encode("utf-8")) + len(completion.encode("utf-8"))
        if total_example_text_bytes > MAX_CORPUS_TEXT_BYTES:
            raise RepositoryCorpusError("candidate examples exceed the total text size limit")
        if example_id in seen_ids:
            raise RepositoryCorpusError("duplicate example_id")
        seen_ids.add(example_id)
        if _contains_secret_material(prompt) or _contains_secret_material(completion):
            raise RepositoryCorpusError("example contains material matching a secret pattern")
        if not isinstance(raw["source_paths"], (list, tuple)) or not raw["source_paths"]:
            raise RepositoryCorpusError("every example must reference at least one source file")
        paths = tuple(sorted({_safe_source_path(path) for path in raw["source_paths"]}))
        if len(paths) != len(raw["source_paths"]):
            raise RepositoryCorpusError("source_paths must not contain duplicates")
        if any(path not in source_hashes for path in paths):
            raise RepositoryCorpusError("example references a source absent from the immutable snapshot")
        split = split_for_repository_task(task_id)
        previous_split = task_splits.setdefault(task_id, split)
        if previous_split != split:
            raise RepositoryCorpusError("task group was assigned to inconsistent partitions")
        split_counts[split] += 1
        pair_digest = hashlib.sha256(
            (prompt.strip().casefold() + "\0" + completion.strip().casefold()).encode("utf-8")
        ).hexdigest()
        if pair_digest in seen_pairs:
            raise RepositoryCorpusError("duplicate normalized prompt/completion pair")
        seen_pairs.add(pair_digest)
        normalized.append({
            "schema_version": REPOSITORY_CORPUS_SCHEMA,
            "example_id": example_id,
            "task_id": task_id,
            "capability": capability,
            "prompt": prompt,
            "completion": completion,
            "source_paths": list(paths),
            "source_hashes": {path: source_hashes[path] for path in paths},
            "source_revision": source_revision,
            "split": split,
        })

    normalized.sort(key=lambda item: str(item["example_id"]))
    examples_jsonl = "".join(
        json.dumps(item, sort_keys=True, ensure_ascii=True, separators=(",", ":")) + "\n"
        for item in normalized
    )
    examples_sha256 = hashlib.sha256(examples_jsonl.encode("utf-8")).hexdigest()
    manifest = {
        "schema_version": REPOSITORY_CORPUS_SCHEMA,
        "source_revision": source_revision,
        "source_hashes": dict(sorted(source_hashes.items())),
        "split_algorithm": REPOSITORY_SPLIT_ALGORITHM,
        "example_count": len(normalized),
        "task_group_count": len(task_splits),
        "split_counts": split_counts,
        "examples_sha256": examples_sha256,
        "training_status": "candidate_unreviewed_not_authorized",
    }
    manifest_json = json.dumps(manifest, sort_keys=True, ensure_ascii=True, indent=2) + "\n"
    manifest_sha256 = hashlib.sha256(manifest_json.encode("utf-8")).hexdigest()
    return RepositoryCorpusArtifact(
        examples_jsonl=examples_jsonl,
        manifest_json=manifest_json,
        examples_sha256=examples_sha256,
        manifest_sha256=manifest_sha256,
        example_count=len(normalized),
        split_counts=dict(split_counts),
    )
