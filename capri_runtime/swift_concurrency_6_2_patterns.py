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
]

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
