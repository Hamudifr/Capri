"""Fal AI media patterns core (S592).

Deterministic, stdlib-only model of ECC's `fal-ai-media` skill:
unified media generation via fal.ai MCP — image, video, and audio,
covering text-to-image, text/image-to-video, text-to-speech, and
video-to-audio. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> media area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no cost check, stale model id, no seed, missing
  upload, aspect mismatch, drift unchecked);
* ``FalAiMediaReview`` / ``review_fal_ai_media_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_IMAGE", "AREA_VIDEO", "AREA_AUDIO", "AREA_DISCOVERY",
    "AREA_COST", "AREA_DRIFT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "FalAiMediaReview", "review_fal_ai_media_code", "format_review",
]

AREA_IMAGE = "image_generation"
AREA_VIDEO = "video_generation"
AREA_AUDIO = "audio_generation"
AREA_DISCOVERY = "model_discovery"
AREA_COST = "cost_estimation"
AREA_DRIFT = "drift_awareness"

PATTERN_AREAS: Dict[str, str] = {
    AREA_IMAGE: "Image generation: text-to-image and image editing with prompt, size, and guidance parameters",
    AREA_VIDEO: "Video generation: text-to-video and image-to-video with duration, aspect ratio, and seed",
    AREA_AUDIO: "Audio generation: text-to-speech, video-to-audio, and music generation",
    AREA_DISCOVERY: "Model discovery: search, find, and models calls to locate the right endpoint",
    AREA_COST: "Cost estimation: estimate_cost before running expensive generations",
    AREA_DRIFT: "Drift awareness: verify current model IDs, parameters, and limits before promising them",
}

IDIOMS: Dict[str, str] = {
    AREA_IMAGE: "Iterate with lower-cost models and move to Pro for finals",
    AREA_VIDEO: "Keep video prompts descriptive but concise, focused on motion and scene",
    AREA_AUDIO: "Match the audio model to the task — speech, music, or sound effects",
    AREA_DISCOVERY: "Discover the endpoint with search and find before generating",
    AREA_COST: "Estimate cost before running expensive generations",
    AREA_DRIFT: "Confirm current model metadata before relying on a specific model or parameter",
}


def _no_cost_check(code: str) -> bool:
    return bool(re.search(r"(?i)(generate|cost|expensive|run)", code)) and bool(
        re.search(r"(?i)(generate.*without.*cost.*check|no.*cost.*estimate|expensive.*generation.*unchecked|expensive.*generation.*without.*cost.*check)", code)
    ) and not bool(re.search(r"(?i)(cost.*estimated|estimate_cost.*called)", code))


def _stale_model_id(code: str) -> bool:
    return bool(re.search(r"(?i)(model|app_id|endpoint|id)", code)) and bool(
        re.search(r"(?i)(stale.*model.*id|model.*id.*hardcoded.*without.*verification|endpoint.*id.*unverified)", code)
    ) and not bool(re.search(r"(?i)(model.*id.*verified|endpoint.*confirmed)", code))


def _no_seed(code: str) -> bool:
    return bool(re.search(r"(?i)(seed|iterate|reproduc)", code)) and bool(
        re.search(r"(?i)(no.*seed.*used|seed.*omitted.*for.*iteration|generation.*non.?reproducible|no.*seed\b|with.*no.*seed)", code)
    ) and not bool(re.search(r"(?i)(seed.*set|reproducible.*seed.*used)", code))


def _missing_upload(code: str) -> bool:
    return bool(re.search(r"(?i)(image|input|upload|edit)", code)) and bool(
        re.search(r"(?i)(image.*input.*without.*upload|input.*image.*missing.*upload|edit.*without.*upload)", code)
    ) and not bool(re.search(r"(?i)(upload.*first|image.*uploaded)", code))


def _aspect_mismatch(code: str) -> bool:
    return bool(re.search(r"(?i)(aspect|size|ratio|video)", code)) and bool(
        re.search(r"(?i)(aspect.*mismatch|size.*does.*not.*match.*target|ratio.*incorrect)", code)
    ) and not bool(re.search(r"(?i)(aspect.*matched|size.*matches.*target)", code))


def _drift_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(drift|model|metadata|param)", code)) and bool(
        re.search(r"(?i)(drift.*unchecked|model.*metadata.*not.*fetched|params.*not.*verified.*current)", code)
    ) and not bool(re.search(r"(?i)(metadata.*fetched|drift.*verified)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_cost_check": "Running an expensive generation without an estimate_cost check",
    "stale_model_id": "Hardcoding a model or endpoint ID without verifying it is current",
    "no_seed": "Iterating on prompts without a seed, preventing reproducible results",
    "missing_upload": "Editing or generating from an image input without uploading it first",
    "aspect_mismatch": "Generating at an aspect ratio or size that does not match the target",
    "drift_unchecked": "Relying on drift-prone model metadata without fetching current docs",
}

_ANTI_CHECKS = {
    "no_cost_check": _no_cost_check,
    "stale_model_id": _stale_model_id,
    "no_seed": _no_seed,
    "missing_upload": _missing_upload,
    "aspect_mismatch": _aspect_mismatch,
    "drift_unchecked": _drift_unchecked,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_IMAGE: ("image", "picture", "thumbnail", "edit", "inpaint"),
        AREA_VIDEO: ("video", "motion", "clip", "flyover"),
        AREA_AUDIO: ("audio", "speech", "music", "sound", "tts"),
        AREA_DISCOVERY: ("discover", "find", "models", "endpoint", "search"),
        AREA_COST: ("cost", "estimate", "price", "budget"),
        AREA_DRIFT: ("drift", "metadata", "param", "current", "verify"),
    }
    for area in (AREA_IMAGE, AREA_VIDEO, AREA_AUDIO,
                 AREA_DISCOVERY, AREA_COST, AREA_DRIFT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_IMAGE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_IMAGE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class FalAiMediaReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_fal_ai_media_code(code: str) -> FalAiMediaReview:
    area = classify_pattern_area(code)
    return FalAiMediaReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: FalAiMediaReview) -> str:
    lines = [
        "# Fal AI Media Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
