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
"taste_distillation_patterns_pack_structure_decision", "taste_distillation_patterns_chroma_by_zone_decision", "taste_distillation_patterns_median_mad_decision", "taste_distillation_patterns_contrast_measurement_decision", "taste_distillation_patterns_background_share_decision", "taste_distillation_patterns_interface_masking_decision", "taste_distillation_patterns_anti_synthetic_tuning_decision", "taste_distillation_patterns_anti_mae_alone_distill_decision", "taste_distillation_patterns_anti_mean_std_chroma_decision", "taste_distillation_patterns_anti_endpoint_zones_only_decision", "taste_distillation_patterns_anti_describe_only_decision", "taste_distillation_patterns_anti_static_cadence_threshold_decision", ]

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


def taste_distillation_patterns_pack_structure_decision(ok: bool) -> dict:
    """Decide the pack_structure decision.

    Grounded in the taste_distillation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pack_structure": bool, "reason": str}``.
    """
    if ok:
        return {"pack_structure": True, "reason": "Build a deterministic style pack that later stages consume"}
    return {"pack_structure": False, "reason": "the pack_structure idiom is not satisfied"}
def taste_distillation_patterns_chroma_by_zone_decision(ok: bool) -> dict:
    """Decide the chroma_by_zone decision.

    Grounded in the taste_distillation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"chroma_by_zone": bool, "reason": str}``.
    """
    if ok:
        return {"chroma_by_zone": True, "reason": "Measure chroma inside luminance zones and print the whole curve"}
    return {"chroma_by_zone": False, "reason": "the chroma_by_zone idiom is not satisfied"}
def taste_distillation_patterns_median_mad_decision(ok: bool) -> dict:
    """Decide the median_mad decision.

    Grounded in the taste_distillation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"median_mad": bool, "reason": str}``.
    """
    if ok:
        return {"median_mad": True, "reason": "Use median and MAD instead of mean and std for chroma"}
    return {"median_mad": False, "reason": "the median_mad idiom is not satisfied"}
def taste_distillation_patterns_contrast_measurement_decision(ok: bool) -> dict:
    """Decide the contrast_measurement decision.

    Grounded in the taste_distillation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"contrast_measurement": bool, "reason": str}``.
    """
    if ok:
        return {"contrast_measurement": True, "reason": "Measure contrast as the std of L*, not the white-minus-black range"}
    return {"contrast_measurement": False, "reason": "the contrast_measurement idiom is not satisfied"}
def taste_distillation_patterns_background_share_decision(ok: bool) -> dict:
    """Decide the background_share decision.

    Grounded in the taste_distillation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"background_share": bool, "reason": str}``.
    """
    if ok:
        return {"background_share": True, "reason": "Record the share of pixels below L*10 as a first-class statistic"}
    return {"background_share": False, "reason": "the background_share idiom is not satisfied"}
def taste_distillation_patterns_interface_masking_decision(ok: bool) -> dict:
    """Decide the interface_masking decision.

    Grounded in the taste_distillation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"interface_masking": bool, "reason": str}``.
    """
    if ok:
        return {"interface_masking": True, "reason": "Mask static interface furniture with temporal variance before measuring"}
    return {"interface_masking": False, "reason": "the interface_masking idiom is not satisfied"}
def taste_distillation_patterns_anti_synthetic_tuning_decision(clean: bool) -> dict:
    """Decide the taste_distillation_patterns anti-synthetic_tuning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tuning is done against synthetic test footage instead of real material"}
    return {"clean": False, "reason": "anti-pattern present: Tuning is done against synthetic test footage instead of real material"}
def taste_distillation_patterns_anti_mae_alone_distill_decision(clean: bool) -> dict:
    """Decide the taste_distillation_patterns anti-mae_alone_distill decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Results are trusted on MAE alone while the frame is visibly broken"}
    return {"clean": False, "reason": "anti-pattern present: Results are trusted on MAE alone while the frame is visibly broken"}
def taste_distillation_patterns_anti_mean_std_chroma_decision(clean: bool) -> dict:
    """Decide the taste_distillation_patterns anti-mean_std_chroma decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mean and std are used for chroma instead of median and MAD"}
    return {"clean": False, "reason": "anti-pattern present: Mean and std are used for chroma instead of median and MAD"}
def taste_distillation_patterns_anti_endpoint_zones_only_decision(clean: bool) -> dict:
    """Decide the taste_distillation_patterns anti-endpoint_zones_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only the darkest and lightest zones are compared instead of the whole curve"}
    return {"clean": False, "reason": "anti-pattern present: Only the darkest and lightest zones are compared instead of the whole curve"}
def taste_distillation_patterns_anti_describe_only_decision(clean: bool) -> dict:
    """Decide the taste_distillation_patterns anti-describe_only decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The look is described and stopped instead of measured into a pack"}
    return {"clean": False, "reason": "anti-pattern present: The look is described and stopped instead of measured into a pack"}
def taste_distillation_patterns_anti_static_cadence_threshold_decision(clean: bool) -> dict:
    """Decide the taste_distillation_patterns anti-static_cadence_threshold decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A static threshold is used for cadence instead of an adaptive sweep"}
    return {"clean": False, "reason": "anti-pattern present: A static threshold is used for cadence instead of an adaptive sweep"}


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
