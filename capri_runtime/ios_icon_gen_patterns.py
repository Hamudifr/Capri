"""Deterministic pattern rules for the ios-icon-gen skill (S607).

Adopts the ios-icon-gen ECC skill: generating iOS app icons as PNG
imagesets for Xcode asset catalogs from SF Symbols or the Iconify API.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_SOURCE", "AREA_STYLE", "AREA_SEARCH", "AREA_GENERATION",
    "AREA_VERIFICATION", "AREA_INTEGRATION",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "IosIconGenReview", "review_ios_icon_gen_code", "format_review",
"ios_icon_gen_patterns_source_selection_decision", "ios_icon_gen_patterns_style_match_decision", "ios_icon_gen_patterns_icon_search_decision", "ios_icon_gen_patterns_generation_decision", "ios_icon_gen_patterns_verification_decision", "ios_icon_gen_patterns_integration_decision", "ios_icon_gen_patterns_anti_style_unchecked_decision", "ios_icon_gen_patterns_anti_default_colors_decision", "ios_icon_gen_patterns_anti_wrong_sizes_decision", "ios_icon_gen_patterns_anti_verification_skipped_decision", "ios_icon_gen_patterns_anti_search_skipped_decision", "ios_icon_gen_patterns_anti_output_misplaced_decision", ]

AREA_SOURCE = "source_selection"
AREA_STYLE = "style_match"
AREA_SEARCH = "icon_search"
AREA_GENERATION = "generation"
AREA_VERIFICATION = "verification"
AREA_INTEGRATION = "integration"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SOURCE: "Source selection: choose SF Symbols for Apple-native style or Iconify for variety",
    AREA_STYLE: "Style match: check existing project icons for size, color, and weight consistency",
    AREA_SEARCH: "Icon search: browse and search icons before generating",
    AREA_GENERATION: "Generation: produce 1x/2x/3x PNGs in a complete Xcode imageset with Contents.json",
    AREA_VERIFICATION: "Verification: preview the generated @2x PNG visually before committing",
    AREA_INTEGRATION: "Integration: copy the imageset into the asset catalog and build to verify",
}

IDIOMS: Dict[str, str] = {
    AREA_SOURCE: "Pick Iconify for variety or SF Symbols for system consistency",
    AREA_STYLE: "Check existing icon dimensions, color, and weight before generating",
    AREA_SEARCH: "Search and preview candidate icons before generating",
    AREA_GENERATION: "Generate the full imageset with Contents.json and all scale variants",
    AREA_VERIFICATION: "Visually verify the @2x PNG before committing anything",
    AREA_INTEGRATION: "Generate into the asset catalog directly and build to verify Xcode picks it up",
}


def _style_unchecked(code: str) -> bool:
    return bool(re.search(r"(?i)(icon|style|project)", code)) and bool(
        re.search(r"(?i)(generate.*without.*checking.*style|style.*not.*checked|skip.*style.*match)", code)
    ) and not bool(re.search(r"(?i)(existing.*style.*checked|style.*matched)", code))


def _default_colors(code: str) -> bool:
    return bool(re.search(r"(?i)(color|tint|palette)", code)) and bool(
        re.search(r"(?i)(default.*color.*used|color.*palette.*ignored|default.*tint)", code)
    ) and not bool(re.search(r"(?i)(palette.*used|color.*from.*project)", code))


def _wrong_sizes(code: str) -> bool:
    return bool(re.search(r"(?i)(size|scale|pixel)", code)) and bool(
        re.search(r"(?i)(wrong.*sizes?|size.*not.*checked|scale.*mismatch)", code)
    ) and not bool(re.search(r"(?i)(sizes.*verified|scale.*matched)", code))


def _verification_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(commit|verify|preview)", code)) and bool(
        re.search(r"(?i)(commit.*without.*visual.*verification|verification.*skipped|no.*preview)", code)
    ) and not bool(re.search(r"(?i)(visual.*verified|@2x.*previewed)", code))


def _search_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(search|browse|icon)", code)) and bool(
        re.search(r"(?i)(generate.*without.*search|search.*skipped|no.*browsing)", code)
    ) and not bool(re.search(r"(?i)(searched|browsed.*first)", code))


def _output_misplaced(code: str) -> bool:
    return bool(re.search(r"(?i)(output|asset|catalog)", code)) and bool(
        re.search(r"(?i)(wrong.*output.*location|asset.*catalog.*skipped|manual.*copy.*only)", code)
    ) and not bool(re.search(r"(?i)(asset.*catalog.*target|generated.*directly.*catalog)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "style_unchecked": "Icons are generated without checking the project's existing icon style",
    "default_colors": "Default colors are used when the project has a defined color palette",
    "wrong_sizes": "Icons are generated at wrong sizes without checking existing icons first",
    "verification_skipped": "Generated icons are committed without visual verification",
    "search_skipped": "Icons are generated without searching or browsing candidates first",
    "output_misplaced": "Icons are generated outside the asset catalog instead of directly into it",
}

_ANTI_CHECKS = {
    "style_unchecked": _style_unchecked,
    "default_colors": _default_colors,
    "wrong_sizes": _wrong_sizes,
    "verification_skipped": _verification_skipped,
    "search_skipped": _search_skipped,
    "output_misplaced": _output_misplaced,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SOURCE: ("source", "iconify", "sf symbols", "collection"),
        AREA_STYLE: ("style", "match", "existing icon"),
        AREA_SEARCH: ("search", "browse", "find icon"),
        AREA_GENERATION: ("generate", "imageset", "png", "contents.json"),
        AREA_VERIFICATION: ("verify", "preview", "visual"),
        AREA_INTEGRATION: ("integrate", "asset catalog", "build", "xcode"),
    }
    for area in (AREA_SOURCE, AREA_STYLE, AREA_SEARCH,
                 AREA_GENERATION, AREA_VERIFICATION, AREA_INTEGRATION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SOURCE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SOURCE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def ios_icon_gen_patterns_source_selection_decision(ok: bool) -> dict:
    """Decide the source_selection decision.

    Grounded in the ios_icon_gen_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"source_selection": bool, "reason": str}``.
    """
    if ok:
        return {"source_selection": True, "reason": "Pick Iconify for variety or SF Symbols for system consistency"}
    return {"source_selection": False, "reason": "the source_selection idiom is not satisfied"}
def ios_icon_gen_patterns_style_match_decision(ok: bool) -> dict:
    """Decide the style_match decision.

    Grounded in the ios_icon_gen_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"style_match": bool, "reason": str}``.
    """
    if ok:
        return {"style_match": True, "reason": "Check existing icon dimensions, color, and weight before generating"}
    return {"style_match": False, "reason": "the style_match idiom is not satisfied"}
def ios_icon_gen_patterns_icon_search_decision(ok: bool) -> dict:
    """Decide the icon_search decision.

    Grounded in the ios_icon_gen_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"icon_search": bool, "reason": str}``.
    """
    if ok:
        return {"icon_search": True, "reason": "Search and preview candidate icons before generating"}
    return {"icon_search": False, "reason": "the icon_search idiom is not satisfied"}
def ios_icon_gen_patterns_generation_decision(ok: bool) -> dict:
    """Decide the generation decision.

    Grounded in the ios_icon_gen_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"generation": bool, "reason": str}``.
    """
    if ok:
        return {"generation": True, "reason": "Generate the full imageset with Contents.json and all scale variants"}
    return {"generation": False, "reason": "the generation idiom is not satisfied"}
def ios_icon_gen_patterns_verification_decision(ok: bool) -> dict:
    """Decide the verification decision.

    Grounded in the ios_icon_gen_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verification": bool, "reason": str}``.
    """
    if ok:
        return {"verification": True, "reason": "Visually verify the @2x PNG before committing anything"}
    return {"verification": False, "reason": "the verification idiom is not satisfied"}
def ios_icon_gen_patterns_integration_decision(ok: bool) -> dict:
    """Decide the integration decision.

    Grounded in the ios_icon_gen_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"integration": bool, "reason": str}``.
    """
    if ok:
        return {"integration": True, "reason": "Generate into the asset catalog directly and build to verify Xcode picks it up"}
    return {"integration": False, "reason": "the integration idiom is not satisfied"}
def ios_icon_gen_patterns_anti_style_unchecked_decision(clean: bool) -> dict:
    """Decide the ios_icon_gen_patterns anti-style_unchecked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Icons are generated without checking the project's existing icon style"}
    return {"clean": False, "reason": "anti-pattern present: Icons are generated without checking the project's existing icon style"}
def ios_icon_gen_patterns_anti_default_colors_decision(clean: bool) -> dict:
    """Decide the ios_icon_gen_patterns anti-default_colors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Default colors are used when the project has a defined color palette"}
    return {"clean": False, "reason": "anti-pattern present: Default colors are used when the project has a defined color palette"}
def ios_icon_gen_patterns_anti_wrong_sizes_decision(clean: bool) -> dict:
    """Decide the ios_icon_gen_patterns anti-wrong_sizes decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Icons are generated at wrong sizes without checking existing icons first"}
    return {"clean": False, "reason": "anti-pattern present: Icons are generated at wrong sizes without checking existing icons first"}
def ios_icon_gen_patterns_anti_verification_skipped_decision(clean: bool) -> dict:
    """Decide the ios_icon_gen_patterns anti-verification_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Generated icons are committed without visual verification"}
    return {"clean": False, "reason": "anti-pattern present: Generated icons are committed without visual verification"}
def ios_icon_gen_patterns_anti_search_skipped_decision(clean: bool) -> dict:
    """Decide the ios_icon_gen_patterns anti-search_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Icons are generated without searching or browsing candidates first"}
    return {"clean": False, "reason": "anti-pattern present: Icons are generated without searching or browsing candidates first"}
def ios_icon_gen_patterns_anti_output_misplaced_decision(clean: bool) -> dict:
    """Decide the ios_icon_gen_patterns anti-output_misplaced decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Icons are generated outside the asset catalog instead of directly into it"}
    return {"clean": False, "reason": "anti-pattern present: Icons are generated outside the asset catalog instead of directly into it"}


@dataclass(frozen=True)
class IosIconGenReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ios_icon_gen_code(code: str) -> IosIconGenReview:
    area = classify_pattern_area(code)
    return IosIconGenReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: IosIconGenReview) -> str:
    lines = [
        "# iOS Icon Gen Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
