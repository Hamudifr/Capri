"""Deterministic pattern rules for the swift-concurrency-6-2 skill (S641).

Adopts the swift-concurrency-6-2 ECC skill: Swift 6.2 Approachable
Concurrency — single-threaded by default, @concurrent for explicit
background offloading, and isolated conformances for main actor types.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_DEFAULT", "AREA_STAYS", "AREA_CONFORMANCE", "AREA_GLOBALS",
    "AREA_OFFLOAD", "AREA_MIGRATION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SwiftConcurrency62Review", "review_swift_concurrency_6_2_code",
    "format_review",
"swift_concurrency_6_2_patterns_single_threaded_default_decision", "swift_concurrency_6_2_patterns_async_stays_on_actor_decision", "swift_concurrency_6_2_patterns_isolated_conformance_decision", "swift_concurrency_6_2_patterns_main_actor_globals_decision", "swift_concurrency_6_2_patterns_concurrent_offload_decision", "swift_concurrency_6_2_patterns_incremental_migration_decision", "swift_concurrency_6_2_patterns_anti_concurrent_everything_decision", "swift_concurrency_6_2_patterns_anti_nonisolated_suppress_decision", "swift_concurrency_6_2_patterns_anti_legacy_dispatchqueue_decision", "swift_concurrency_6_2_patterns_anti_skip_availability_check_decision", "swift_concurrency_6_2_patterns_anti_fight_compiler_decision", "swift_concurrency_6_2_patterns_anti_assume_background_decision", ]

AREA_DEFAULT = "single_threaded_default"
AREA_STAYS = "async_stays_on_actor"
AREA_CONFORMANCE = "isolated_conformance"
AREA_GLOBALS = "main_actor_globals"
AREA_OFFLOAD = "concurrent_offload"
AREA_MIGRATION = "incremental_migration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DEFAULT: "Single-threaded default: code runs on one thread by default and concurrency is opt-in",
    AREA_STAYS: "Async stays on actor: async functions stay on the calling actor without implicit offloading",
    AREA_CONFORMANCE: "Isolated conformances: MainActor types conform to non-isolated protocols safely",
    AREA_GLOBALS: "MainActor globals: global and static mutable state is protected with MainActor",
    AREA_OFFLOAD: "Concurrent offload: @concurrent explicitly offloads CPU-intensive work to the pool",
    AREA_MIGRATION: "Incremental migration: enabling features one at a time in build settings",
}

IDIOMS: Dict[str, str] = {
    AREA_DEFAULT: "Write single-threaded code first and make concurrency an explicit choice",
    AREA_STAYS: "Let async functions stay on the calling actor instead of implicitly offloading",
    AREA_CONFORMANCE: "Use isolated conformances instead of nonisolated workarounds",
    AREA_GLOBALS: "Protect global and static state with MainActor annotations",
    AREA_OFFLOAD: "Offload only CPU-intensive work with @concurrent after profiling",
    AREA_MIGRATION: "Migrate incrementally, enabling one concurrency feature at a time",
}


def _concurrent_everything(code: str) -> bool:
    return bool(re.search(r"(?i)(concurrent|offload)", code)) and bool(
        re.search(r"(?i)(concurrent.*every.*async|offload.*every.*function|concurrent.*applied.*to.*all)", code)
    ) and not bool(re.search(r"(?i)(concurrent.*only.*cpu|offload.*hot.*paths)", code))


def _nonisolated_suppress(code: str) -> bool:
    return bool(re.search(r"(?i)(nonisolated|compiler.?error)", code)) and bool(
        re.search(r"(?i)(nonisolated.*suppress.*error|suppress.*without.*understanding|nonisolated.*workaround)", code)
    ) and not bool(re.search(r"(?i)(isolated.*conformance|understanding.*isolation)", code))


def _legacy_dispatchqueue(code: str) -> bool:
    return bool(re.search(r"(?i)(dispatchqueue|actor)", code)) and bool(
        re.search(r"(?i)(legacy.*dispatchqueue.*kept|dispatchqueue.*when.*actors.*provide)", code)
    ) and not bool(re.search(r"(?i)(actor.*adopted|dispatchqueue.*replaced)", code))


def _skip_availability_check(code: str) -> bool:
    return bool(re.search(r"(?i)(availability|foundation.?model)", code)) and bool(
        re.search(r"(?i)(skipping.*availability.*check|availability.*check.*skipped|model.availability.*ignored)", code)
    ) and not bool(re.search(r"(?i)(availability.*checked|model.availability.*verified)", code))


def _fight_compiler(code: str) -> bool:
    return bool(re.search(r"(?i)(compiler|data.?race)", code)) and bool(
        re.search(r"(?i)(fighting.*the.*compiler|ignore.*data.?race.*error|compiler.*error.*suppressed)", code)
    ) and not bool(re.search(r"(?i)(data.?race.*fixed|compiler.*satisfied)", code))


def _assume_background(code: str) -> bool:
    return bool(re.search(r"(?i)(async|background|thread)", code)) and bool(
        re.search(r"(?i)(assuming.*async.*runs.*background|async.*assumed.*background|all.*async.*background)", code)
    ) and not bool(re.search(r"(?i)(stays.*on.*calling.*actor|async.*on.*caller)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "concurrent_everything": "@concurrent is applied to every async function instead of hot paths",
    "nonisolated_suppress": "nonisolated suppresses compiler errors without understanding isolation",
    "legacy_dispatchqueue": "Legacy DispatchQueue patterns are kept when actors provide the same safety",
    "skip_availability_check": "model.availability checks are skipped in concurrency-related Foundation Models code",
    "fight_compiler": "Compiler data-race errors are fought or suppressed instead of fixed",
    "assume_background": "All async code is assumed to run in the background instead of staying on the calling actor",
}

_ANTI_CHECKS = {
    "concurrent_everything": _concurrent_everything,
    "nonisolated_suppress": _nonisolated_suppress,
    "legacy_dispatchqueue": _legacy_dispatchqueue,
    "skip_availability_check": _skip_availability_check,
    "fight_compiler": _fight_compiler,
    "assume_background": _assume_background,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DEFAULT: ("default", "single.threaded", "opt-in"),
        AREA_STAYS: ("stays on actor", "calling actor", "implicit offload"),
        AREA_CONFORMANCE: ("conformance", "protocol", "isolated"),
        AREA_GLOBALS: ("global", "static", "mainactor"),
        AREA_OFFLOAD: ("concurrent", "offload", "background work"),
        AREA_MIGRATION: ("migration", "incremental", "build settings"),
    }
    for area in (AREA_DEFAULT, AREA_STAYS, AREA_CONFORMANCE, AREA_GLOBALS,
                 AREA_OFFLOAD, AREA_MIGRATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DEFAULT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DEFAULT])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def swift_concurrency_6_2_patterns_single_threaded_default_decision(ok: bool) -> dict:
    """Decide the single_threaded_default decision.

    Grounded in the swift_concurrency_6_2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"single_threaded_default": bool, "reason": str}``.
    """
    if ok:
        return {"single_threaded_default": True, "reason": "Write single-threaded code first and make concurrency an explicit choice"}
    return {"single_threaded_default": False, "reason": "the single_threaded_default idiom is not satisfied"}
def swift_concurrency_6_2_patterns_async_stays_on_actor_decision(ok: bool) -> dict:
    """Decide the async_stays_on_actor decision.

    Grounded in the swift_concurrency_6_2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"async_stays_on_actor": bool, "reason": str}``.
    """
    if ok:
        return {"async_stays_on_actor": True, "reason": "Let async functions stay on the calling actor instead of implicitly offloading"}
    return {"async_stays_on_actor": False, "reason": "the async_stays_on_actor idiom is not satisfied"}
def swift_concurrency_6_2_patterns_isolated_conformance_decision(ok: bool) -> dict:
    """Decide the isolated_conformance decision.

    Grounded in the swift_concurrency_6_2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"isolated_conformance": bool, "reason": str}``.
    """
    if ok:
        return {"isolated_conformance": True, "reason": "Use isolated conformances instead of nonisolated workarounds"}
    return {"isolated_conformance": False, "reason": "the isolated_conformance idiom is not satisfied"}
def swift_concurrency_6_2_patterns_main_actor_globals_decision(ok: bool) -> dict:
    """Decide the main_actor_globals decision.

    Grounded in the swift_concurrency_6_2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"main_actor_globals": bool, "reason": str}``.
    """
    if ok:
        return {"main_actor_globals": True, "reason": "Protect global and static state with MainActor annotations"}
    return {"main_actor_globals": False, "reason": "the main_actor_globals idiom is not satisfied"}
def swift_concurrency_6_2_patterns_concurrent_offload_decision(ok: bool) -> dict:
    """Decide the concurrent_offload decision.

    Grounded in the swift_concurrency_6_2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"concurrent_offload": bool, "reason": str}``.
    """
    if ok:
        return {"concurrent_offload": True, "reason": "Offload only CPU-intensive work with @concurrent after profiling"}
    return {"concurrent_offload": False, "reason": "the concurrent_offload idiom is not satisfied"}
def swift_concurrency_6_2_patterns_incremental_migration_decision(ok: bool) -> dict:
    """Decide the incremental_migration decision.

    Grounded in the swift_concurrency_6_2_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"incremental_migration": bool, "reason": str}``.
    """
    if ok:
        return {"incremental_migration": True, "reason": "Migrate incrementally, enabling one concurrency feature at a time"}
    return {"incremental_migration": False, "reason": "the incremental_migration idiom is not satisfied"}
def swift_concurrency_6_2_patterns_anti_concurrent_everything_decision(clean: bool) -> dict:
    """Decide the swift_concurrency_6_2_patterns anti-concurrent_everything decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: @concurrent is applied to every async function instead of hot paths"}
    return {"clean": False, "reason": "anti-pattern present: @concurrent is applied to every async function instead of hot paths"}
def swift_concurrency_6_2_patterns_anti_nonisolated_suppress_decision(clean: bool) -> dict:
    """Decide the swift_concurrency_6_2_patterns anti-nonisolated_suppress decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: nonisolated suppresses compiler errors without understanding isolation"}
    return {"clean": False, "reason": "anti-pattern present: nonisolated suppresses compiler errors without understanding isolation"}
def swift_concurrency_6_2_patterns_anti_legacy_dispatchqueue_decision(clean: bool) -> dict:
    """Decide the swift_concurrency_6_2_patterns anti-legacy_dispatchqueue decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Legacy DispatchQueue patterns are kept when actors provide the same safety"}
    return {"clean": False, "reason": "anti-pattern present: Legacy DispatchQueue patterns are kept when actors provide the same safety"}
def swift_concurrency_6_2_patterns_anti_skip_availability_check_decision(clean: bool) -> dict:
    """Decide the swift_concurrency_6_2_patterns anti-skip_availability_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: model.availability checks are skipped in concurrency-related Foundation Models code"}
    return {"clean": False, "reason": "anti-pattern present: model.availability checks are skipped in concurrency-related Foundation Models code"}
def swift_concurrency_6_2_patterns_anti_fight_compiler_decision(clean: bool) -> dict:
    """Decide the swift_concurrency_6_2_patterns anti-fight_compiler decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Compiler data-race errors are fought or suppressed instead of fixed"}
    return {"clean": False, "reason": "anti-pattern present: Compiler data-race errors are fought or suppressed instead of fixed"}
def swift_concurrency_6_2_patterns_anti_assume_background_decision(clean: bool) -> dict:
    """Decide the swift_concurrency_6_2_patterns anti-assume_background decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: All async code is assumed to run in the background instead of staying on the calling actor"}
    return {"clean": False, "reason": "anti-pattern present: All async code is assumed to run in the background instead of staying on the calling actor"}


@dataclass(frozen=True)
class SwiftConcurrency62Review:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_swift_concurrency_6_2_code(code: str) -> SwiftConcurrency62Review:
    area = classify_pattern_area(code)
    return SwiftConcurrency62Review(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: SwiftConcurrency62Review) -> str:
    lines = [
        "# Swift 6.2 Concurrency Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
