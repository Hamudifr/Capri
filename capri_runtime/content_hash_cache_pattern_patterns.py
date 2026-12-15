"""Content-Hash Cache Pattern patterns core (S576).

Deterministic, stdlib-only model of ECC's
`content-hash-cache-pattern` skill: caching expensive file processing
results using SHA-256 content hashes — path-independent,
auto-invalidating, with service layer separation. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> cache area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (path-based cache key, whole-file hash in memory,
  no chunking for large files, no corruption handling, no service
  layer, cache disabled without flag);
* ``ContentHashCachePatternReview`` /
  ``review_content_hash_cache_pattern_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_KEY", "AREA_HASH", "AREA_ENTRY", "AREA_STORAGE", "AREA_SERVICE", "AREA_FLAG",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContentHashCachePatternReview", "review_content_hash_cache_pattern_code", "format_review",
"content_hash_cache_pattern_patterns_cache_key_decision", "content_hash_cache_pattern_patterns_hash_computation_decision", "content_hash_cache_pattern_patterns_cache_entry_decision", "content_hash_cache_pattern_patterns_cache_storage_decision", "content_hash_cache_pattern_patterns_service_layer_decision", "content_hash_cache_pattern_patterns_cache_flag_decision", "content_hash_cache_pattern_patterns_anti_path_based_key_decision", "content_hash_cache_pattern_patterns_anti_whole_file_hash_decision", "content_hash_cache_pattern_patterns_anti_no_chunking_decision", "content_hash_cache_pattern_patterns_anti_no_corruption_handling_decision", "content_hash_cache_pattern_patterns_anti_no_service_layer_decision", "content_hash_cache_pattern_patterns_anti_no_cache_flag_decision", ]

AREA_KEY = "cache_key"
AREA_HASH = "hash_computation"
AREA_ENTRY = "cache_entry"
AREA_STORAGE = "cache_storage"
AREA_SERVICE = "service_layer"
AREA_FLAG = "cache_flag"

PATTERN_AREAS: Dict[str, str] = {
    AREA_KEY: "Cache key: file content (SHA-256) as key, not the path — rename/move stays a hit",
    AREA_HASH: "Hash computation: chunked SHA-256 reads for large files with FileNotFoundError",
    AREA_ENTRY: "Cache entry: frozen dataclass of file_hash, source_path, and the document",
    AREA_STORAGE: "Cache storage: {hash}.json per entry, O(1) lookup, corruption treated as a miss",
    AREA_SERVICE: "Service layer: cache check -> extract -> cache write around a pure function",
    AREA_FLAG: "Cache flag: --cache/--no-cache CLI option that bypasses the cache entirely",
}

IDIOMS: Dict[str, str] = {
    AREA_KEY: "Key the cache on content hash so moves and renames stay cache hits",
    AREA_HASH: "Hash in chunks so large files never load fully into memory",
    AREA_ENTRY: "Keep the cached result in a frozen dataclass",
    AREA_STORAGE: "Store one JSON per hash and treat corruption as a cache miss",
    AREA_SERVICE: "Wrap the pure processing function with a separate cache service layer",
    AREA_FLAG: "Expose a cache flag that disables caching explicitly",
}


def _path_based_key(code: str) -> bool:
    return bool(re.search(r"(?i)(cache.*key|key)", code)) and bool(
        re.search(r"(?i)(path.*based.*cache.*key|key.*from.*path|path.*as.*cache.*key)", code)
    ) and not bool(re.search(r"(?i)(content.*hash.*key|hash.*as.*key)", code))


def _whole_file_hash(code: str) -> bool:
    return bool(re.search(r"(?i)(hash|sha)", code)) and bool(
        re.search(r"(?i)(hash.*whole.*file.*memory|read.*all.*hash|whole.*file.*in.*memory.*hash)", code)
    ) and not bool(re.search(r"(?i)(chunked|chunk.*hash|65536|64kb)", code))


def _no_chunking(code: str) -> bool:
    return bool(re.search(r"(?i)(chunk|read|large)", code)) and bool(
        re.search(r"(?i)(no.*chunking|chunk.*skipped|large.*file.*no.*chunk)", code)
    ) and not bool(re.search(r"(?i)(chunked.*read|chunk.*size)", code))


def _no_corruption_handling(code: str) -> bool:
    return bool(re.search(r"(?i)(corrupt|json|miss)", code)) and bool(
        re.search(r"(?i)(no.*corruption.*handling|corruption.*raises|corrupt.*cache.*raises)", code)
    ) and not bool(re.search(r"(?i)(corruption.*as.*miss|corrupt.*returns.*none)", code))


def _no_service_layer(code: str) -> bool:
    return bool(re.search(r"(?i)(service|layer|wrap|function)", code)) and bool(
        re.search(r"(?i)(no.*service.*layer|cache.*inside.*function|cache.*logic.*mixed)", code)
    ) and not bool(re.search(r"(?i)(service.*layer.*used|pure.*function.*wrapped)", code))


def _no_cache_flag(code: str) -> bool:
    return bool(re.search(r"(?i)(flag|cli|option)", code)) and bool(
        re.search(r"(?i)(no.*cache.*flag|flag.*missing|no.*--cache.*option)", code)
    ) and not bool(re.search(r"(?i)(cache.*flag.*added|--cache.*option)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "path_based_key": "Using the file path as the cache key instead of content hash",
    "whole_file_hash": "Hashing whole files loaded into memory instead of chunked reads",
    "no_chunking": "Skipping chunked reads for large files",
    "no_corruption_handling": "Raising on corrupt cache entries instead of treating them as misses",
    "no_service_layer": "Mixing cache logic into the processing function instead of a service layer",
    "no_cache_flag": "Omitting the --cache/--no-cache option",
}
_ANTI_CHECKS = {
    "path_based_key": _path_based_key,
    "whole_file_hash": _whole_file_hash,
    "no_chunking": _no_chunking,
    "no_corruption_handling": _no_corruption_handling,
    "no_service_layer": _no_service_layer,
    "no_cache_flag": _no_cache_flag,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_KEY: ("cache key", "key", "path-independent"),
        AREA_HASH: ("hash", "sha-256", "sha256", "chunk"),
        AREA_ENTRY: ("entry", "dataclass", "frozen"),
        AREA_STORAGE: ("storage", "json", "cache file", "lookup"),
        AREA_SERVICE: ("service", "layer", "wrapper", "pure"),
        AREA_FLAG: ("flag", "cli", "option", "--cache"),
    }
    for area in (AREA_KEY, AREA_HASH, AREA_ENTRY, AREA_STORAGE, AREA_SERVICE, AREA_FLAG):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_KEY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_KEY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def content_hash_cache_pattern_patterns_cache_key_decision(ok: bool) -> dict:
    """Decide the cache_key decision.

    Grounded in the content_hash_cache_pattern_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cache_key": bool, "reason": str}``.
    """
    if ok:
        return {"cache_key": True, "reason": "Key the cache on content hash so moves and renames stay cache hits"}
    return {"cache_key": False, "reason": "the cache_key idiom is not satisfied"}
def content_hash_cache_pattern_patterns_hash_computation_decision(ok: bool) -> dict:
    """Decide the hash_computation decision.

    Grounded in the content_hash_cache_pattern_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"hash_computation": bool, "reason": str}``.
    """
    if ok:
        return {"hash_computation": True, "reason": "Hash in chunks so large files never load fully into memory"}
    return {"hash_computation": False, "reason": "the hash_computation idiom is not satisfied"}
def content_hash_cache_pattern_patterns_cache_entry_decision(ok: bool) -> dict:
    """Decide the cache_entry decision.

    Grounded in the content_hash_cache_pattern_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cache_entry": bool, "reason": str}``.
    """
    if ok:
        return {"cache_entry": True, "reason": "Keep the cached result in a frozen dataclass"}
    return {"cache_entry": False, "reason": "the cache_entry idiom is not satisfied"}
def content_hash_cache_pattern_patterns_cache_storage_decision(ok: bool) -> dict:
    """Decide the cache_storage decision.

    Grounded in the content_hash_cache_pattern_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cache_storage": bool, "reason": str}``.
    """
    if ok:
        return {"cache_storage": True, "reason": "Store one JSON per hash and treat corruption as a cache miss"}
    return {"cache_storage": False, "reason": "the cache_storage idiom is not satisfied"}
def content_hash_cache_pattern_patterns_service_layer_decision(ok: bool) -> dict:
    """Decide the service_layer decision.

    Grounded in the content_hash_cache_pattern_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"service_layer": bool, "reason": str}``.
    """
    if ok:
        return {"service_layer": True, "reason": "Wrap the pure processing function with a separate cache service layer"}
    return {"service_layer": False, "reason": "the service_layer idiom is not satisfied"}
def content_hash_cache_pattern_patterns_cache_flag_decision(ok: bool) -> dict:
    """Decide the cache_flag decision.

    Grounded in the content_hash_cache_pattern_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cache_flag": bool, "reason": str}``.
    """
    if ok:
        return {"cache_flag": True, "reason": "Expose a cache flag that disables caching explicitly"}
    return {"cache_flag": False, "reason": "the cache_flag idiom is not satisfied"}
def content_hash_cache_pattern_patterns_anti_path_based_key_decision(clean: bool) -> dict:
    """Decide the content_hash_cache_pattern_patterns anti-path_based_key decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using the file path as the cache key instead of content hash"}
    return {"clean": False, "reason": "anti-pattern present: Using the file path as the cache key instead of content hash"}
def content_hash_cache_pattern_patterns_anti_whole_file_hash_decision(clean: bool) -> dict:
    """Decide the content_hash_cache_pattern_patterns anti-whole_file_hash decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hashing whole files loaded into memory instead of chunked reads"}
    return {"clean": False, "reason": "anti-pattern present: Hashing whole files loaded into memory instead of chunked reads"}
def content_hash_cache_pattern_patterns_anti_no_chunking_decision(clean: bool) -> dict:
    """Decide the content_hash_cache_pattern_patterns anti-no_chunking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping chunked reads for large files"}
    return {"clean": False, "reason": "anti-pattern present: Skipping chunked reads for large files"}
def content_hash_cache_pattern_patterns_anti_no_corruption_handling_decision(clean: bool) -> dict:
    """Decide the content_hash_cache_pattern_patterns anti-no_corruption_handling decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Raising on corrupt cache entries instead of treating them as misses"}
    return {"clean": False, "reason": "anti-pattern present: Raising on corrupt cache entries instead of treating them as misses"}
def content_hash_cache_pattern_patterns_anti_no_service_layer_decision(clean: bool) -> dict:
    """Decide the content_hash_cache_pattern_patterns anti-no_service_layer decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mixing cache logic into the processing function instead of a service layer"}
    return {"clean": False, "reason": "anti-pattern present: Mixing cache logic into the processing function instead of a service layer"}
def content_hash_cache_pattern_patterns_anti_no_cache_flag_decision(clean: bool) -> dict:
    """Decide the content_hash_cache_pattern_patterns anti-no_cache_flag decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting the --cache/--no-cache option"}
    return {"clean": False, "reason": "anti-pattern present: Omitting the --cache/--no-cache option"}


@dataclass(frozen=True)
class ContentHashCachePatternReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_content_hash_cache_pattern_code(code: str) -> ContentHashCachePatternReview:
    area = classify_pattern_area(code)
    return ContentHashCachePatternReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ContentHashCachePatternReview) -> str:
    lines = ["# Content-Hash Cache Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
