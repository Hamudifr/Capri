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
"video_editing_patterns_organization_edl_decision", "video_editing_patterns_deterministic_cut_decision", "video_editing_patterns_remotion_composition_decision", "video_editing_patterns_generated_assets_decision", "video_editing_patterns_human_polish_decision", "video_editing_patterns_social_reframe_decision", "video_editing_patterns_anti_everything_generated_decision", "video_editing_patterns_anti_generate_then_edit_decision", "video_editing_patterns_anti_stream_copy_timeline_decision", "video_editing_patterns_anti_import_over_resize_decision", "video_editing_patterns_anti_one_format_for_all_decision", "video_editing_patterns_anti_silence_removal_skipped_decision", ]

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


def video_editing_patterns_organization_edl_decision(ok: bool) -> dict:
    """Decide the organization_edl decision.

    Grounded in the video_editing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"organization_edl": bool, "reason": str}``.
    """
    if ok:
        return {"organization_edl": True, "reason": "Organize first: build EDLs, detect scenes, and find silences before cutting"}
    return {"organization_edl": False, "reason": "the organization_edl idiom is not satisfied"}
def video_editing_patterns_deterministic_cut_decision(ok: bool) -> dict:
    """Decide the deterministic_cut decision.

    Grounded in the video_editing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"deterministic_cut": bool, "reason": str}``.
    """
    if ok:
        return {"deterministic_cut": True, "reason": "Cut deterministically with FFmpeg on real scene boundaries \u2014 edit, don't generate"}
    return {"deterministic_cut": False, "reason": "the deterministic_cut idiom is not satisfied"}
def video_editing_patterns_remotion_composition_decision(ok: bool) -> dict:
    """Decide the remotion_composition decision.

    Grounded in the video_editing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"remotion_composition": bool, "reason": str}``.
    """
    if ok:
        return {"remotion_composition": True, "reason": "Compose explainer timelines in Remotion with overlay tracks"}
    return {"remotion_composition": False, "reason": "the remotion_composition idiom is not satisfied"}
def video_editing_patterns_generated_assets_decision(ok: bool) -> dict:
    """Decide the generated_assets decision.

    Grounded in the video_editing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"generated_assets": bool, "reason": str}``.
    """
    if ok:
        return {"generated_assets": True, "reason": "Generate assets only where regeneration is reliable, never structural cuts"}
    return {"generated_assets": False, "reason": "the generated_assets idiom is not satisfied"}
def video_editing_patterns_human_polish_decision(ok: bool) -> dict:
    """Decide the human_polish decision.

    Grounded in the video_editing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"human_polish": bool, "reason": str}``.
    """
    if ok:
        return {"human_polish": True, "reason": "Polish with captions, music, and B-roll in human-friendly editors"}
    return {"human_polish": False, "reason": "the human_polish idiom is not satisfied"}
def video_editing_patterns_social_reframe_decision(ok: bool) -> dict:
    """Decide the social_reframe decision.

    Grounded in the video_editing_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"social_reframe": bool, "reason": str}``.
    """
    if ok:
        return {"social_reframe": True, "reason": "Reframe to each social platform with its own recipe"}
    return {"social_reframe": False, "reason": "the social_reframe idiom is not satisfied"}
def video_editing_patterns_anti_everything_generated_decision(clean: bool) -> dict:
    """Decide the video_editing_patterns anti-everything_generated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Everything is generated instead of edited with the existing footage"}
    return {"clean": False, "reason": "anti-pattern present: Everything is generated instead of edited with the existing footage"}
def video_editing_patterns_anti_generate_then_edit_decision(clean: bool) -> dict:
    """Decide the video_editing_patterns anti-generate_then_edit decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An unscripted edit is done on generated material instead of scripting first"}
    return {"clean": False, "reason": "anti-pattern present: An unscripted edit is done on generated material instead of scripting first"}
def video_editing_patterns_anti_stream_copy_timeline_decision(clean: bool) -> dict:
    """Decide the video_editing_patterns anti-stream_copy_timeline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The timeline is stream-copied instead of re-encoded"}
    return {"clean": False, "reason": "anti-pattern present: The timeline is stream-copied instead of re-encoded"}
def video_editing_patterns_anti_import_over_resize_decision(clean: bool) -> dict:
    """Decide the video_editing_patterns anti-import_over_resize decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: An import step skips the required resize instead of resizing"}
    return {"clean": False, "reason": "anti-pattern present: An import step skips the required resize instead of resizing"}
def video_editing_patterns_anti_one_format_for_all_decision(clean: bool) -> dict:
    """Decide the video_editing_patterns anti-one_format_for_all decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: One format is used across all social platforms instead of per-platform recipes"}
    return {"clean": False, "reason": "anti-pattern present: One format is used across all social platforms instead of per-platform recipes"}
def video_editing_patterns_anti_silence_removal_skipped_decision(clean: bool) -> dict:
    """Decide the video_editing_patterns anti-silence_removal_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Trailing silence is left in the final audio instead of being removed"}
    return {"clean": False, "reason": "anti-pattern present: Trailing silence is left in the final audio instead of being removed"}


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
