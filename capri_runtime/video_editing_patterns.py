"""Deterministic pattern rules for the video-editing skill (S653).

Adopts the video-editing ECC skill: a deterministic 6-layer editing
pipeline — capture, organization, deterministic cut, composition,
generated assets, and human polish — plus social reframe recipes,
scene detection, and silence removal.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_ORGANIZE", "AREA_CUT", "AREA_COMPOSE", "AREA_GENERATE",
    "AREA_POLISH", "AREA_REFRAME",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "VideoEditingReview", "review_video_editing_code", "format_review",
]

AREA_ORGANIZE = "organization_edl"
AREA_CUT = "deterministic_cut"
AREA_COMPOSE = "remotion_composition"
AREA_GENERATE = "generated_assets"
AREA_POLISH = "human_polish"
AREA_REFRAME = "social_reframe"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ORGANIZE: "Organization layer: EDLs, scene detection, audio waveform, and silence removal before editing",
    AREA_CUT: "Deterministic cut: FFmpeg cuts using real scene boundaries — edit, don't generate",
    AREA_COMPOSE: "Remotion composition: composable compositions and overlay tracks for explainer timelines",
    AREA_GENERATE: "Generated assets: ElevenLabs and fal.ai for assets that regenerate reliably, never for structural cuts",
    AREA_POLISH: "Human polish: Descript and CapCut for captions, music, B-roll, and adjustments",
    AREA_REFRAME: "Social reframe: platform-specific recipes for vertical, square, or multiplex formats",
}

IDIOMS: Dict[str, str] = {
    AREA_ORGANIZE: "Organize first: build EDLs, detect scenes, and find silences before cutting",
    AREA_CUT: "Cut deterministically with FFmpeg on real scene boundaries — edit, don't generate",
    AREA_COMPOSE: "Compose explainer timelines in Remotion with overlay tracks",
    AREA_GENERATE: "Generate assets only where regeneration is reliable, never structural cuts",
    AREA_POLISH: "Polish with captions, music, and B-roll in human-friendly editors",
    AREA_REFRAME: "Reframe to each social platform with its own recipe",
}


def _everything_generated(code: str) -> bool:
    return bool(re.search(r"(?i)(generate|edit|cut)", code)) and bool(
        re.search(r"(?i)(everything.*generated|cuts.*generated.*instead.*of.*edited|generation.*replaces.*editing)", code)
    ) and not bool(re.search(r"(?i)(edit.*don.t.*generate|deterministic.*cuts)", code))


def _generate_then_edit(code: str) -> bool:
    return bool(re.search(r"(?i)(generate|edit)", code)) and bool(
        re.search(r"(?i)(generate.*then.*edit.*unscripted|unscripted.*edit.*on.*generation|edit.*after.*unscripted.*generation)", code)
    ) and not bool(re.search(r"(?i)(scripted.*before.*generation|prompt.*scripted)", code))


def _stream_copy_timeline(code: str) -> bool:
    return bool(re.search(r"(?i)(timeline|stream.?copy|cut)", code)) and bool(
        re.search(r"(?i)(timeline.*stream.?copied|stream.?copy.*on.*timeline|stream.?copy.*cuts.*assembled)", code)
    ) and not bool(re.search(r"(?i)(re-encode.*timeline|re-encode.*cuts)", code))


def _import_over_resize(code: str) -> bool:
    return bool(re.search(r"(?i)(resize|import|reframe)", code)) and bool(
        re.search(r"(?i)(import.*instead.*of.*resize|import.*skipped.*resize|reframe.*skipped)", code)
    ) and not bool(re.search(r"(?i)(proper.*reframe|resize.*applied)", code))


def _one_format_for_all(code: str) -> bool:
    return bool(re.search(r"(?i)(format|platform|aspect)", code)) and bool(
        re.search(r"(?i)(one.*format.*for.*all.*platforms|same.*format.*every.*platform|format.*reused.*across.*platforms)", code)
    ) and not bool(re.search(r"(?i)(per.*platform.*recipe|platform.*specific.*format)", code))


def _silence_removal_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(silence|trailing|silent)", code)) and bool(
        re.search(r"(?i)(silence.*removal.*skipped|trailing.*silence.*left|silence.*not.*removed)", code)
    ) and not bool(re.search(r"(?i)(silence.*removed|audio.*cleaned)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "everything_generated": "Everything is generated instead of edited with the existing footage",
    "generate_then_edit": "An unscripted edit is done on generated material instead of scripting first",
    "stream_copy_timeline": "The timeline is stream-copied instead of re-encoded",
    "import_over_resize": "An import step skips the required resize instead of resizing",
    "one_format_for_all": "One format is used across all social platforms instead of per-platform recipes",
    "silence_removal_skipped": "Trailing silence is left in the final audio instead of being removed",
}

_ANTI_CHECKS = {
    "everything_generated": _everything_generated,
    "generate_then_edit": _generate_then_edit,
    "stream_copy_timeline": _stream_copy_timeline,
    "import_over_resize": _import_over_resize,
    "one_format_for_all": _one_format_for_all,
    "silence_removal_skipped": _silence_removal_skipped,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ORGANIZE: ("organize", "edl", "scene.detect", "silence", "waveform"),
        AREA_CUT: ("cut", "ffmpeg", "deterministic", "scene boundary"),
        AREA_COMPOSE: ("compose", "remotion", "overlay"),
        AREA_GENERATE: ("generate", "asset", "elevenslabs", "fal.ai"),
        AREA_POLISH: ("polish", "descript", "capcut", "caption"),
        AREA_REFRAME: ("reframe", "vertical", "square", "platform"),
    }
    for area in (AREA_ORGANIZE, AREA_CUT, AREA_COMPOSE, AREA_GENERATE,
                 AREA_POLISH, AREA_REFRAME):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ORGANIZE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ORGANIZE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class VideoEditingReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_video_editing_code(code: str) -> VideoEditingReview:
    area = classify_pattern_area(code)
    return VideoEditingReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: VideoEditingReview) -> str:
    lines = [
        "# Video Editing Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
