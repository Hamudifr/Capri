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
"swift_actor_persistence_patterns_actor_repository_decision", "swift_actor_persistence_patterns_in_memory_cache_decision", "swift_actor_persistence_patterns_file_persistence_decision", "swift_actor_persistence_patterns_async_api_decision", "swift_actor_persistence_patterns_observable_viewmodel_decision", "swift_actor_persistence_patterns_sendable_boundary_decision", "swift_actor_persistence_patterns_anti_dispatch_queue_instead_decision", "swift_actor_persistence_patterns_anti_cache_exposed_decision", "swift_actor_persistence_patterns_anti_unvalidated_file_url_decision", "swift_actor_persistence_patterns_anti_forget_await_decision", "swift_actor_persistence_patterns_anti_nonisolated_bypass_decision", "swift_actor_persistence_patterns_anti_partial_write_decision", ]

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


def swift_actor_persistence_patterns_actor_repository_decision(ok: bool) -> dict:
    """Decide the actor_repository decision.

    Grounded in the swift_actor_persistence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"actor_repository": bool, "reason": str}``.
    """
    if ok:
        return {"actor_repository": True, "reason": "Build an actor repository with a minimal public API of domain operations"}
    return {"actor_repository": False, "reason": "the actor_repository idiom is not satisfied"}
def swift_actor_persistence_patterns_in_memory_cache_decision(ok: bool) -> dict:
    """Decide the in_memory_cache decision.

    Grounded in the swift_actor_persistence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"in_memory_cache": bool, "reason": str}``.
    """
    if ok:
        return {"in_memory_cache": True, "reason": "Keep an in-memory cache keyed by ID behind the actor"}
    return {"in_memory_cache": False, "reason": "the in_memory_cache idiom is not satisfied"}
def swift_actor_persistence_patterns_file_persistence_decision(ok: bool) -> dict:
    """Decide the file_persistence decision.

    Grounded in the swift_actor_persistence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"file_persistence": bool, "reason": str}``.
    """
    if ok:
        return {"file_persistence": True, "reason": "Persist to file with atomic writes and synchronous init loading"}
    return {"file_persistence": False, "reason": "the file_persistence idiom is not satisfied"}
def swift_actor_persistence_patterns_async_api_decision(ok: bool) -> dict:
    """Decide the async_api decision.

    Grounded in the swift_actor_persistence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_api": bool, "reason": str}``.
    """
    if ok:
        return {"async_api": True, "reason": "Expose an async API and make callers handle the await context"}
    return {"async_api": False, "reason": "the async_api idiom is not satisfied"}
def swift_actor_persistence_patterns_observable_viewmodel_decision(ok: bool) -> dict:
    """Decide the observable_viewmodel decision.

    Grounded in the swift_actor_persistence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"observable_viewmodel": bool, "reason": str}``.
    """
    if ok:
        return {"observable_viewmodel": True, "reason": "Combine with @Observable ViewModels for reactive UI updates"}
    return {"observable_viewmodel": False, "reason": "the observable_viewmodel idiom is not satisfied"}
def swift_actor_persistence_patterns_sendable_boundary_decision(ok: bool) -> dict:
    """Decide the sendable_boundary decision.

    Grounded in the swift_actor_persistence_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"sendable_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"sendable_boundary": True, "reason": "Use Sendable types for every value crossing actor boundaries"}
    return {"sendable_boundary": False, "reason": "the sendable_boundary idiom is not satisfied"}
def swift_actor_persistence_patterns_anti_dispatch_queue_instead_decision(clean: bool) -> dict:
    """Decide the swift_actor_persistence_patterns anti-dispatch_queue_instead decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: DispatchQueue or NSLock is used instead of actors for new Swift concurrency code"}
    return {"clean": False, "reason": "anti-pattern present: DispatchQueue or NSLock is used instead of actors for new Swift concurrency code"}
def swift_actor_persistence_patterns_anti_cache_exposed_decision(clean: bool) -> dict:
    """Decide the swift_actor_persistence_patterns anti-cache_exposed decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The internal cache dictionary is exposed to external callers"}
    return {"clean": False, "reason": "anti-pattern present: The internal cache dictionary is exposed to external callers"}
def swift_actor_persistence_patterns_anti_unvalidated_file_url_decision(clean: bool) -> dict:
    """Decide the swift_actor_persistence_patterns anti-unvalidated_file_url decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The file URL or directory is configurable without validation"}
    return {"clean": False, "reason": "anti-pattern present: The file URL or directory is configurable without validation"}
def swift_actor_persistence_patterns_anti_forget_await_decision(clean: bool) -> dict:
    """Decide the swift_actor_persistence_patterns anti-forget_await decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Actor method calls forget that callers must await and handle async context"}
    return {"clean": False, "reason": "anti-pattern present: Actor method calls forget that callers must await and handle async context"}
def swift_actor_persistence_patterns_anti_nonisolated_bypass_decision(clean: bool) -> dict:
    """Decide the swift_actor_persistence_patterns anti-nonisolated_bypass decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: nonisolated is used to bypass actor isolation, defeating its purpose"}
    return {"clean": False, "reason": "anti-pattern present: nonisolated is used to bypass actor isolation, defeating its purpose"}
def swift_actor_persistence_patterns_anti_partial_write_decision(clean: bool) -> dict:
    """Decide the swift_actor_persistence_patterns anti-partial_write decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: File writes are not atomic and can be corrupted by a mid-write crash"}
    return {"clean": False, "reason": "anti-pattern present: File writes are not atomic and can be corrupted by a mid-write crash"}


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
