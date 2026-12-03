"""Deterministic pattern rules for the taste-distillation skill (S644).

Adopts the taste-distillation ECC skill: measure a set of reference
videos into a reusable style pack — colour grade as a 3D LUT, cut
rhythm as a shot-length distribution, hero stills, screen-blend overlay
plates, and a text spec for a generative model.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_PACK", "AREA_CHROMA", "AREA_MOMENTS", "AREA_CONTRAST",
    "AREA_BACKGROUND", "AREA_MASK",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TasteDistillationReview", "review_taste_distillation_code",
    "format_review",
]

AREA_PACK = "pack_structure"
AREA_CHROMA = "chroma_by_zone"
AREA_MOMENTS = "median_mad"
AREA_CONTRAST = "contrast_measurement"
AREA_BACKGROUND = "background_share"
AREA_MASK = "interface_masking"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PACK: "Pack structure: a folder of measurements and assets that later stages consume deterministically",
    AREA_CHROMA: "Chroma by zone: measure chroma inside luminance zones, not as a single global offset",
    AREA_MOMENTS: "Median + MAD: robust statistics instead of mean + std for right-skewed chroma",
    AREA_CONTRAST: "Contrast measurement: std of L*, not white minus black",
    AREA_BACKGROUND: "Background share: the share of pixels below L*10 as a first-class statistic",
    AREA_MASK: "Interface masking: mask static interface furniture with temporal variance before measuring",
}

IDIOMS: Dict[str, str] = {
    AREA_PACK: "Build a deterministic style pack that later stages consume",
    AREA_CHROMA: "Measure chroma inside luminance zones and print the whole curve",
    AREA_MOMENTS: "Use median and MAD instead of mean and std for chroma",
    AREA_CONTRAST: "Measure contrast as the std of L*, not the white-minus-black range",
    AREA_BACKGROUND: "Record the share of pixels below L*10 as a first-class statistic",
    AREA_MASK: "Mask static interface furniture with temporal variance before measuring",
}


def _synthetic_tuning(code: str) -> bool:
    return bool(re.search(r"(?i)(tune|synthetic|test.?footage)", code)) and bool(
        re.search(r"(?i)(tuned.*against.*synthetic|synthetic.*test.*footage.*used|tune.*on.*synthetic)", code)
    ) and not bool(re.search(r"(?i)(real.*footage|real.*material)", code))


def _mae_alone_distill(code: str) -> bool:
    return bool(re.search(r"(?i)(mae|metric)", code)) and bool(
        re.search(r"(?i)(mae.*alone|trust.*mae.*only|mae.*looked.*like.*success)", code)
    ) and not bool(re.search(r"(?i)(background.*share|distribution.*shape)", code))


def _mean_std_chroma(code: str) -> bool:
    return bool(re.search(r"(?i)(chroma|mean|std)", code)) and bool(
        re.search(r"(?i)(mean.*std.*for.*chroma|chroma.*mean.*and.*std|mean.*based.*lut)", code)
    ) and not bool(re.search(r"(?i)(median.*mad|median.*based)", code))


def _endpoint_zones_only(code: str) -> bool:
    return bool(re.search(r"(?i)(zone|endpoint)", code)) and bool(
        re.search(r"(?i)(compare.*only.*endpoint.*zones|endpoint.*zones.*only|darkest.*and.*lightest.*only)", code)
    ) and not bool(re.search(r"(?i)(whole.*curve|per.*zone.*measurements)", code))


def _describe_only(code: str) -> bool:
    return bool(re.search(r"(?i)(describe|spec|look)", code)) and bool(
        re.search(r"(?i)(describe.*the.*look.*and.*stop|description.*instead.*of.*measurement|spec.*without.*pack)", code)
    ) and not bool(re.search(r"(?i)(measured.*pack|pack.*built)", code))


def _static_cadence_threshold(code: str) -> bool:
    return bool(re.search(r"(?i)(cadence|threshold)", code)) and bool(
        re.search(r"(?i)(static.*cadence.*threshold|fixed.*threshold.*for.*cadence|threshold.*without.*sweep)", code)
    ) and not bool(re.search(r"(?i)(adaptive.*threshold|threshold.*sweep)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "synthetic_tuning": "Tuning is done against synthetic test footage instead of real material",
    "mae_alone_distill": "Results are trusted on MAE alone while the frame is visibly broken",
    "mean_std_chroma": "Mean and std are used for chroma instead of median and MAD",
    "endpoint_zones_only": "Only the darkest and lightest zones are compared instead of the whole curve",
    "describe_only": "The look is described and stopped instead of measured into a pack",
    "static_cadence_threshold": "A static threshold is used for cadence instead of an adaptive sweep",
}

_ANTI_CHECKS = {
    "synthetic_tuning": _synthetic_tuning,
    "mae_alone_distill": _mae_alone_distill,
    "mean_std_chroma": _mean_std_chroma,
    "endpoint_zones_only": _endpoint_zones_only,
    "describe_only": _describe_only,
    "static_cadence_threshold": _static_cadence_threshold,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PACK: ("pack", "folder", "manifest", "assets"),
        AREA_CHROMA: ("chroma", "zone", "luminance"),
        AREA_MOMENTS: ("median", "mad", "moment", "statistic"),
        AREA_CONTRAST: ("contrast", "std", "l*"),
        AREA_BACKGROUND: ("background", "share", "l*10"),
        AREA_MASK: ("mask", "interface", "furniture"),
    }
    for area in (AREA_PACK, AREA_CHROMA, AREA_MOMENTS, AREA_CONTRAST,
                 AREA_BACKGROUND, AREA_MASK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PACK


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PACK])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class TasteDistillationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_taste_distillation_code(code: str) -> TasteDistillationReview:
    area = classify_pattern_area(code)
    return TasteDistillationReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TasteDistillationReview) -> str:
    lines = [
        "# Taste Distillation Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
