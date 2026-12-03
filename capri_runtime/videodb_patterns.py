"""Deterministic pattern rules for the videodb skill (S654).

Adopts the videodb ECC skill: VideoDB — the video database for AI
applications — a Video Intelligence Platform that indexes, searches, and
compiles video with scene-based search, generation, timeline
manipulation, and prebuilt UI components.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_CONNECT", "AREA_UPLOAD", "AREA_SEARCH", "AREA_COMPILE",
    "AREA_TIMELINE", "AREA_PLATFORM",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VideodbReview", "review_videodb_code", "format_review",
]

AREA_CONNECT = "client_connect"
AREA_UPLOAD = "upload_index"
AREA_SEARCH = "scene_search"
AREA_COMPILE = "compilation"
AREA_TIMELINE = "timeline_manipulation"
AREA_PLATFORM = "platform_pipeline"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONNECT: "Client connect: create a VideoDB client from the API key in the environment",
    AREA_UPLOAD: "Upload and index: upload with a collection and wait for scene indexing to complete",
    AREA_SEARCH: "Scene search: search over indexed scenes, extract scene IDs from error messages",
    AREA_COMPILE: "Compilation: build or compile videos from scene segments with per-collection sources",
    AREA_TIMELINE: "Timeline manipulation: insert, remove, and trim with validated start, end, and duration",
    AREA_PLATFORM: "Platform pipeline: use the Python SDK, API endpoints, and prebuilt UI components",
}

IDIOMS: Dict[str, str] = {
    AREA_CONNECT: "Create a VideoDB client from the API key in the environment",
    AREA_UPLOAD: "Upload with a collection and wait for scene indexing to complete",
    AREA_SEARCH: "Search over indexed scenes and extract scene IDs from error messages",
    AREA_COMPILE: "Build or compile videos from scene segments with per-collection sources",
    AREA_TIMELINE: "Insert, remove, and trim with validated start, end, and duration values",
    AREA_PLATFORM: "Use the Python SDK, API endpoints, and prebuilt UI components",
}


def _embedded_api_key(code: str) -> bool:
    return bool(re.search(r"(?i)(api.?key|secret|environment)", code)) and bool(
        re.search(r"(?i)(api.?key.*embedded.*in.*code|api.?key.*hardcoded|secret.*in.*source)", code)
    ) and not bool(re.search(r"(?i)(env.*variable|environment.*loaded)", code))


def _index_ignored(code: str) -> bool:
    return bool(re.search(r"(?i)(index|upload|scene)", code)) and bool(
        re.search(r"(?i)(indexing.*ignored|index.*not.*checked|scene.*index.*ignored)", code)
    ) and not bool(re.search(r"(?i)(index.*complete|scene.*index.*verified)", code))


def _force_overuse(code: str) -> bool:
    return bool(re.search(r"(?i)(force|delete|operation)", code)) and bool(
        re.search(r"(?i)(force.*true.*overused|force.*used.*without.*check|force.*skipped.*checks)", code)
    ) and not bool(re.search(r"(?i)(force.*avoided|normal.*flow)", code))


def _invalid_timestamp(code: str) -> bool:
    return bool(re.search(r"(?i)(timestamp|start|end|duration)", code)) and bool(
        re.search(r"(?i)(invalid.*timestamp|timestamp.*unvalidated|end.*exceeding.*length.*accepted)", code)
    ) and not bool(re.search(r"(?i)(timestamp.*validated|end.*length.*checked)", code))


def _assume_direct_access(code: str) -> bool:
    return bool(re.search(r"(?i)(storage|download|asset)", code)) and bool(
        re.search(r"(?i)(assume.*direct.*storage.*access|storage.*direct.*access.*assumed|storage.*handled.*directly)", code)
    ) and not bool(re.search(r"(?i)(platform.*manages|managed.*storage)", code))


def _timeout_not_handled(code: str) -> bool:
    return bool(re.search(r"(?i)(timeout|reframe|compile)", code)) and bool(
        re.search(r"(?i)(timeout.*not.*handled|timeout.*ignored|reframe.*timeout.*unhandled)", code)
    ) and not bool(re.search(r"(?i)(timeout.*caught|segment.*on.*timeout)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "embedded_api_key": "The API key is embedded in source code instead of read from the environment",
    "index_ignored": "Scene indexing is not checked after upload",
    "force_overuse": "force=True is used to skip normal operation checks",
    "invalid_timestamp": "Timeline timestamps are invalid or unvalidated",
    "assume_direct_access": "Direct storage access is assumed instead of letting the platform manage it",
    "timeout_not_handled": "A reframe or compile timeout is not handled",
}

_ANTI_CHECKS = {
    "embedded_api_key": _embedded_api_key,
    "index_ignored": _index_ignored,
    "force_overuse": _force_overuse,
    "invalid_timestamp": _invalid_timestamp,
    "assume_direct_access": _assume_direct_access,
    "timeout_not_handled": _timeout_not_handled,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONNECT: ("connect", "client", "api.?key"),
        AREA_UPLOAD: ("upload", "index", "collection"),
        AREA_SEARCH: ("search", "scene", "query"),
        AREA_COMPILE: ("compile", "compilation", "segment"),
        AREA_TIMELINE: ("timeline", "timestamp", "trim", "duration"),
        AREA_PLATFORM: ("sdk", "api.?endpoint", "ui.?component", "platform"),
    }
    for area in (AREA_CONNECT, AREA_UPLOAD, AREA_SEARCH, AREA_COMPILE,
                 AREA_TIMELINE, AREA_PLATFORM):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONNECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONNECT])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class VideodbReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_videodb_code(code: str) -> VideodbReview:
    area = classify_pattern_area(code)
    return VideodbReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: VideodbReview) -> str:
    lines = [
        "# VideoDB Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
