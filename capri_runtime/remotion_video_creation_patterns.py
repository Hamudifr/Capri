"""Deterministic pattern rules for the remotion-video-creation skill (S632).

Adopts the remotion-video-creation ECC skill: domain-specific rules for
building video in React with Remotion — compositions, animations, audio,
captions, charts, transitions, and 3D content.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_RULES", "AREA_COMPOSITION", "AREA_ANIMATION", "AREA_MEDIA",
    "AREA_CAPTIONS", "AREA_ADVANCED",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RemotionVideoCreationReview", "review_remotion_video_creation_code",
    "format_review",
]

AREA_RULES = "rule_lookup"
AREA_COMPOSITION = "composition_setup"
AREA_ANIMATION = "animation_timing"
AREA_MEDIA = "media_handling"
AREA_CAPTIONS = "captions_charts"
AREA_ADVANCED = "3d_advanced"

PATTERN_AREAS: Dict[str, str] = {
    AREA_RULES: "Rule lookup: read the relevant domain rule files before writing Remotion code",
    AREA_COMPOSITION: "Composition setup: define compositions, stills, folders, default props, and metadata",
    AREA_ANIMATION: "Animation timing: timing curves, sequencing, and trimming for Remotion animations",
    AREA_MEDIA: "Media handling: assets, audio, video, images, and fonts imported correctly",
    AREA_CAPTIONS: "Captions and charts: captions with word highlighting, chart patterns, and text animations",
    AREA_ADVANCED: "3D and advanced: Three.js / React Three Fiber, Lottie, and Tailwind integration",
}

IDIOMS: Dict[str, str] = {
    AREA_RULES: "Read the domain rule files before writing any Remotion code",
    AREA_COMPOSITION: "Define compositions with explicit default props and metadata",
    AREA_ANIMATION: "Use timing curves and sequencing rather than hand-rolled timing guesses",
    AREA_MEDIA: "Import media through the supported Remotion mechanisms",
    AREA_CAPTIONS: "Render captions with proper highlighting and fit text to containers",
    AREA_ADVANCED: "Use the dedicated 3D, Lottie, and styling integrations for advanced content",
}


def _unread_rules(code: str) -> bool:
    return bool(re.search(r"(?i)(rule|remotion|code)", code)) and bool(
        re.search(r"(?i)(rules.*not.*read|domain.*rule.*skipped|remotion.*code.*without.*rules)", code)
    ) and not bool(re.search(r"(?i)(rules.*read|domain.*rule.*loaded)", code))


def _manual_timing_guesses(code: str) -> bool:
    return bool(re.search(r"(?i)(timing|animation|delay)", code)) and bool(
        re.search(r"(?i)(manual.*timing.*guesses|hardcoded.*timing.*values|timing.*not.*from.*curves)", code)
    ) and not bool(re.search(r"(?i)(timing.*curve|sequencing.*used)", code))


def _unencoded_assets(code: str) -> bool:
    return bool(re.search(r"(?i)(asset|media|image)", code)) and bool(
        re.search(r"(?i)(asset.*not.*encoded|media.*import.*failed.*ignored|asset.*format.*unchecked)", code)
    ) and not bool(re.search(r"(?i)(asset.*encoded|media.*imported.*correctly)", code))


def _caption_overflow(code: str) -> bool:
    return bool(re.search(r"(?i)(caption|text|overflow)", code)) and bool(
        re.search(r"(?i)(caption.*overflow|text.*overflowing.*container|caption.*clipped)", code)
    ) and not bool(re.search(r"(?i)(caption.*fits|overflow.*checked)", code))


def _unsupported_media(code: str) -> bool:
    return bool(re.search(r"(?i)(media|video|audio)", code)) and bool(
        re.search(r"(?i)(unsupported.*media.*used|media.*not.*decodable|video.*format.*unsupported)", code)
    ) and not bool(re.search(r"(?i)(decodable.*checked|supported.*format)", code))


def _missing_font_handling(code: str) -> bool:
    return bool(re.search(r"(?i)(font|text|typography)", code)) and bool(
        re.search(r"(?i)(font.*handling.*missing|font.*not.*loaded|typography.*skipped)", code)
    ) and not bool(re.search(r"(?i)(font.*loaded|typography.*handled)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unread_rules": "Remotion code is written without reading the domain rule files",
    "manual_timing_guesses": "Animation timing is hardcoded instead of using timing curves",
    "unencoded_assets": "Assets or media are not encoded or imported correctly",
    "caption_overflow": "Captions or text overflow their containers",
    "unsupported_media": "Unsupported or undecodable media is used without checking",
    "missing_font_handling": "Font loading and typography handling are skipped",
}

_ANTI_CHECKS = {
    "unread_rules": _unread_rules,
    "manual_timing_guesses": _manual_timing_guesses,
    "unencoded_assets": _unencoded_assets,
    "caption_overflow": _caption_overflow,
    "unsupported_media": _unsupported_media,
    "missing_font_handling": _missing_font_handling,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_RULES: ("rule", "lookup", "domain knowledge"),
        AREA_COMPOSITION: ("composition", "still", "props", "metadata"),
        AREA_ANIMATION: ("animation", "timing", "curve", "sequenc", "trim"),
        AREA_MEDIA: ("media", "asset", "audio", "video", "image", "font"),
        AREA_CAPTIONS: ("caption", "chart", "text.?animation", "srt"),
        AREA_ADVANCED: ("3d", "three.?js", "lottie", "tailwind"),
    }
    for area in (AREA_RULES, AREA_COMPOSITION, AREA_ANIMATION, AREA_MEDIA,
                 AREA_CAPTIONS, AREA_ADVANCED):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_RULES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_RULES])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class RemotionVideoCreationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_remotion_video_creation_code(code: str) -> RemotionVideoCreationReview:
    area = classify_pattern_area(code)
    return RemotionVideoCreationReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: RemotionVideoCreationReview) -> str:
    lines = [
        "# Remotion Video Creation Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
