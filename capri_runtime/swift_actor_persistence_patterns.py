"""Deterministic pattern rules for the swift-actor-persistence skill (S640).

Adopts the swift-actor-persistence ECC skill: thread-safe data persistence
in Swift using actors — in-memory cache with file-backed storage,
eliminating data races by design.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_REPOSITORY", "AREA_CACHE", "AREA_FILE", "AREA_ASYNC",
    "AREA_VM", "AREA_SENDABLE",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SwiftActorPersistenceReview", "review_swift_actor_persistence_code",
    "format_review",
]

AREA_REPOSITORY = "actor_repository"
AREA_CACHE = "in_memory_cache"
AREA_FILE = "file_persistence"
AREA_ASYNC = "async_api"
AREA_VM = "observable_viewmodel"
AREA_SENDABLE = "sendable_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_REPOSITORY: "Actor repository: an actor-based repository serializing access with a minimal public API",
    AREA_CACHE: "In-memory cache: dictionary keyed by ID for O(1) lookups behind the actor",
    AREA_FILE: "File persistence: atomic file-backed storage with synchronous init loading",
    AREA_ASYNC: "Async API: every public method is awaitable and callers handle the async context",
    AREA_VM: "Observable ViewModel: combining with @Observable ViewModels for reactive UI updates",
    AREA_SENDABLE: "Sendable boundary: Sendable types for all data crossing actor boundaries",
}

IDIOMS: Dict[str, str] = {
    AREA_REPOSITORY: "Build an actor repository with a minimal public API of domain operations",
    AREA_CACHE: "Keep an in-memory cache keyed by ID behind the actor",
    AREA_FILE: "Persist to file with atomic writes and synchronous init loading",
    AREA_ASYNC: "Expose an async API and make callers handle the await context",
    AREA_VM: "Combine with @Observable ViewModels for reactive UI updates",
    AREA_SENDABLE: "Use Sendable types for every value crossing actor boundaries",
}


def _dispatch_queue_instead(code: str) -> bool:
    return bool(re.search(r"(?i)(actor|concurrency|lock)", code)) and bool(
        re.search(r"(?i)(dispatchqueue.*instead|nslock.*instead|manual.*lock.*instead)", code)
    ) and not bool(re.search(r"(?i)(actor.*used|actor.*repository)", code))


def _cache_exposed(code: str) -> bool:
    return bool(re.search(r"(?i)(cache|dictionary)", code)) and bool(
        re.search(r"(?i)(cache.*exposed|internal.*cache.*visible|cache.*dictionary.*exposed)", code)
    ) and not bool(re.search(r"(?i)(cache.*private|cache.*encapsulated)", code))


def _unvalidated_file_url(code: str) -> bool:
    return bool(re.search(r"(?i)(file.?url|path|directory)", code)) and bool(
        re.search(r"(?i)(file.?url.*without.*validation|path.*unvalidated|directory.*unchecked)", code)
    ) and not bool(re.search(r"(?i)(file.?url.*validated|path.*checked)", code))


def _forget_await(code: str) -> bool:
    return bool(re.search(r"(?i)(actor|method|call)", code)) and bool(
        re.search(r"(?i)(forget.*await|await.*missing.*on.*calls|callers.*not.*awaiting)", code)
    ) and not bool(re.search(r"(?i)(callers.*await|await.*handled)", code))


def _nonisolated_bypass(code: str) -> bool:
    return bool(re.search(r"(?i)(nonisolated|isolation)", code)) and bool(
        re.search(r"(?i)(nonisolated.*bypass|isolation.*bypassed|nonisolated.*defeats)", code)
    ) and not bool(re.search(r"(?i)(isolation.*preserved|nonisolated.*avoided)", code))


def _partial_write(code: str) -> bool:
    return bool(re.search(r"(?i)(write|persist|atomic)", code)) and bool(
        re.search(r"(?i)(partial.*write|write.*without.*atomic|non.?atomic.*write)", code)
    ) and not bool(re.search(r"(?i)(atomic.*write|.atomic.*option)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "dispatch_queue_instead": "DispatchQueue or NSLock is used instead of actors for new Swift concurrency code",
    "cache_exposed": "The internal cache dictionary is exposed to external callers",
    "unvalidated_file_url": "The file URL or directory is configurable without validation",
    "forget_await": "Actor method calls forget that callers must await and handle async context",
    "nonisolated_bypass": "nonisolated is used to bypass actor isolation, defeating its purpose",
    "partial_write": "File writes are not atomic and can be corrupted by a mid-write crash",
}

_ANTI_CHECKS = {
    "dispatch_queue_instead": _dispatch_queue_instead,
    "cache_exposed": _cache_exposed,
    "unvalidated_file_url": _unvalidated_file_url,
    "forget_await": _forget_await,
    "nonisolated_bypass": _nonisolated_bypass,
    "partial_write": _partial_write,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_REPOSITORY: ("actor", "repository", "serializ"),
        AREA_CACHE: ("cache", "dictionary", "lookup"),
        AREA_FILE: ("file", "persist", "atomic", "init load"),
        AREA_ASYNC: ("async", "await", "caller"),
        AREA_VM: ("viewmodel", "observable", "reactive"),
        AREA_SENDABLE: ("sendable", "boundary", "crossing"),
    }
    for area in (AREA_REPOSITORY, AREA_CACHE, AREA_FILE, AREA_ASYNC,
                 AREA_VM, AREA_SENDABLE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_REPOSITORY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_REPOSITORY])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class SwiftActorPersistenceReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_swift_actor_persistence_code(code: str) -> SwiftActorPersistenceReview:
    area = classify_pattern_area(code)
    return SwiftActorPersistenceReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: SwiftActorPersistenceReview) -> str:
    lines = [
        "# Swift Actor Persistence Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
