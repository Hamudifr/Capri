"""Deterministic pattern rules for the inherit-legacy-style skill (S604).

Adopts the inherit-legacy-style ECC skill: preventing AI style drift on
legacy projects by scanning implicit conventions, resolving conflicts one
at a time, and writing an enforceable .ai-style-rules.md.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_MODE", "AREA_SCALE", "AREA_SCAN", "AREA_GRILL", "AREA_RULES",
    "AREA_HOOK",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "InheritLegacyStyleReview", "review_inherit_legacy_style_code",
    "format_review",
"inherit_legacy_style_patterns_mode_detection_decision", "inherit_legacy_style_patterns_scale_measurement_decision", "inherit_legacy_style_patterns_dimension_scan_decision", "inherit_legacy_style_patterns_conflict_grilling_decision", "inherit_legacy_style_patterns_rules_generation_decision", "inherit_legacy_style_patterns_enforcement_hook_decision", "inherit_legacy_style_patterns_anti_scale_skipped_decision", "inherit_legacy_style_patterns_anti_questions_stacked_decision", "inherit_legacy_style_patterns_anti_rules_overwritten_decision", "inherit_legacy_style_patterns_anti_hard_hook_default_decision", "inherit_legacy_style_patterns_anti_stack_quality_judged_decision", "inherit_legacy_style_patterns_anti_bugs_copied_decision", ]

AREA_MODE = "mode_detection"
AREA_SCALE = "scale_measurement"
AREA_SCAN = "dimension_scan"
AREA_GRILL = "conflict_grilling"
AREA_RULES = "rules_generation"
AREA_HOOK = "enforcement_hook"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODE: "Mode detection: auto-detect first-time full-scan vs incremental sniff from .ai-style-rules.md",
    AREA_SCALE: "Scale measurement: count source files and pick the scanning tier before scanning",
    AREA_SCAN: "Dimension scan: scan file anatomy, state and control flow, infrastructure, and error handling",
    AREA_GRILL: "Conflict grilling: resolve strong-signal conflicts one at a time with the user",
    AREA_RULES: "Rules generation: write Golden Files, naming rules, and DONTs into .ai-style-rules.md",
    AREA_HOOK: "Enforcement hook: offer soft, hard, or no hook strength as the user's choice",
}

IDIOMS: Dict[str, str] = {
    AREA_MODE: "Announce the detected mode in one line and never ask the user to pick",
    AREA_SCALE: "Measure the source-file count and choose the scanning tier before reading anything",
    AREA_SCAN: "Scan the four meta-architecture dimensions with signal-threshold noise reduction",
    AREA_GRILL: "Present exactly one conflict question at a time and suspend until answered",
    AREA_RULES: "Generate .ai-style-rules.md with Golden Files, naming rules, and DONTs",
    AREA_HOOK: "Ask the user for enforcement strength instead of defaulting to a hard hook",
}


def _scale_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(scan|scale|file)", code)) and bool(
        re.search(r"(?i)(skip.*scale.*measure|no.*file.*count|scan.*without.*tier)", code)
    ) and not bool(re.search(r"(?i)(scale.*measured|tier.*chosen|file.*counted)", code))


def _questions_stacked(code: str) -> bool:
    return bool(re.search(r"(?i)(conflict|question|grill)", code)) and bool(
        re.search(r"(?i)(stack.*question|multiple.*conflicts.*at.*once|questions.*batched)", code)
    ) and not bool(re.search(r"(?i)(one.*at.*a.*time|single.*question)", code))


def _rules_overwritten(code: str) -> bool:
    return bool(re.search(r"(?i)(rules|incremental|evolution)", code)) and bool(
        re.search(r"(?i)(overwrite.*old.*rules|rules.*replaced.*incremental|evolution.*log.*skipped)", code)
    ) and not bool(re.search(r"(?i)(evolution.*log.*appended|old.*rules.*preserved)", code))


def _hard_hook_default(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|enforcement)", code)) and bool(
        re.search(r"(?i)(hard.*hook.*default|enforcement.*without.*asking|hook.*forced)", code)
    ) and not bool(re.search(r"(?i)(hook.*strength.*asked|user.*chooses.*hook)", code))


def _stack_quality_judged(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|style|meta)", code)) and bool(
        re.search(r"(?i)(judge.*syntax.*quality|tech.*stack.*judged|style.*quality.*evaluated)", code)
    ) and not bool(re.search(r"(?i)(meta-architecture.*only|align.*only)", code))


def _bugs_copied(code: str) -> bool:
    return bool(re.search(r"(?i)(exemplar|golden|copy)", code)) and bool(
        re.search(r"(?i)(bugs.*copied.*from.*exemplar|exemplar.*defects.*reused|copy.*bugs)", code)
    ) and not bool(re.search(r"(?i)(defects.*flagged|structure.*reused)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "scale_skipped": "The scale measurement step is skipped, starving small projects or blowing up large ones",
    "questions_stacked": "Multiple conflict questions are stacked at once instead of grilling one at a time",
    "rules_overwritten": "Old rules are overwritten in incremental mode instead of appending evolution logs",
    "hard_hook_default": "A hard hook is applied without asking the user for enforcement strength",
    "stack_quality_judged": "Syntax or tech-stack quality is judged instead of aligning meta-architecture only",
    "bugs_copied": "Bugs from exemplar files are copied instead of reusing structure and flagging defects",
}

_ANTI_CHECKS = {
    "scale_skipped": _scale_skipped,
    "questions_stacked": _questions_stacked,
    "rules_overwritten": _rules_overwritten,
    "hard_hook_default": _hard_hook_default,
    "stack_quality_judged": _stack_quality_judged,
    "bugs_copied": _bugs_copied,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MODE: ("mode", "first-time", "incremental", "detect"),
        AREA_SCALE: ("scale", "tier", "file count", "measure"),
        AREA_SCAN: ("scan", "dimension", "anatomy", "convention"),
        AREA_GRILL: ("conflict", "grill", "question", "resolve"),
        AREA_RULES: ("rules", "golden files", "donts", ".ai-style-rules"),
        AREA_HOOK: ("hook", "enforcement", "claude.md"),
    }
    for area in (AREA_MODE, AREA_SCALE, AREA_SCAN, AREA_GRILL,
                 AREA_RULES, AREA_HOOK):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MODE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def inherit_legacy_style_patterns_mode_detection_decision(ok: bool) -> dict:
    """Decide the mode_detection decision.

    Grounded in the inherit_legacy_style_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mode_detection": bool, "reason": str}``.
    """
    if ok:
        return {"mode_detection": True, "reason": "Announce the detected mode in one line and never ask the user to pick"}
    return {"mode_detection": False, "reason": "the mode_detection idiom is not satisfied"}
def inherit_legacy_style_patterns_scale_measurement_decision(ok: bool) -> dict:
    """Decide the scale_measurement decision.

    Grounded in the inherit_legacy_style_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scale_measurement": bool, "reason": str}``.
    """
    if ok:
        return {"scale_measurement": True, "reason": "Measure the source-file count and choose the scanning tier before reading anything"}
    return {"scale_measurement": False, "reason": "the scale_measurement idiom is not satisfied"}
def inherit_legacy_style_patterns_dimension_scan_decision(ok: bool) -> dict:
    """Decide the dimension_scan decision.

    Grounded in the inherit_legacy_style_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dimension_scan": bool, "reason": str}``.
    """
    if ok:
        return {"dimension_scan": True, "reason": "Scan the four meta-architecture dimensions with signal-threshold noise reduction"}
    return {"dimension_scan": False, "reason": "the dimension_scan idiom is not satisfied"}
def inherit_legacy_style_patterns_conflict_grilling_decision(ok: bool) -> dict:
    """Decide the conflict_grilling decision.

    Grounded in the inherit_legacy_style_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"conflict_grilling": bool, "reason": str}``.
    """
    if ok:
        return {"conflict_grilling": True, "reason": "Present exactly one conflict question at a time and suspend until answered"}
    return {"conflict_grilling": False, "reason": "the conflict_grilling idiom is not satisfied"}
def inherit_legacy_style_patterns_rules_generation_decision(ok: bool) -> dict:
    """Decide the rules_generation decision.

    Grounded in the inherit_legacy_style_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rules_generation": bool, "reason": str}``.
    """
    if ok:
        return {"rules_generation": True, "reason": "Generate .ai-style-rules.md with Golden Files, naming rules, and DONTs"}
    return {"rules_generation": False, "reason": "the rules_generation idiom is not satisfied"}
def inherit_legacy_style_patterns_enforcement_hook_decision(ok: bool) -> dict:
    """Decide the enforcement_hook decision.

    Grounded in the inherit_legacy_style_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"enforcement_hook": bool, "reason": str}``.
    """
    if ok:
        return {"enforcement_hook": True, "reason": "Ask the user for enforcement strength instead of defaulting to a hard hook"}
    return {"enforcement_hook": False, "reason": "the enforcement_hook idiom is not satisfied"}
def inherit_legacy_style_patterns_anti_scale_skipped_decision(clean: bool) -> dict:
    """Decide the inherit_legacy_style_patterns anti-scale_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The scale measurement step is skipped, starving small projects or blowing up large ones"}
    return {"clean": False, "reason": "anti-pattern present: The scale measurement step is skipped, starving small projects or blowing up large ones"}
def inherit_legacy_style_patterns_anti_questions_stacked_decision(clean: bool) -> dict:
    """Decide the inherit_legacy_style_patterns anti-questions_stacked decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Multiple conflict questions are stacked at once instead of grilling one at a time"}
    return {"clean": False, "reason": "anti-pattern present: Multiple conflict questions are stacked at once instead of grilling one at a time"}
def inherit_legacy_style_patterns_anti_rules_overwritten_decision(clean: bool) -> dict:
    """Decide the inherit_legacy_style_patterns anti-rules_overwritten decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Old rules are overwritten in incremental mode instead of appending evolution logs"}
    return {"clean": False, "reason": "anti-pattern present: Old rules are overwritten in incremental mode instead of appending evolution logs"}
def inherit_legacy_style_patterns_anti_hard_hook_default_decision(clean: bool) -> dict:
    """Decide the inherit_legacy_style_patterns anti-hard_hook_default decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A hard hook is applied without asking the user for enforcement strength"}
    return {"clean": False, "reason": "anti-pattern present: A hard hook is applied without asking the user for enforcement strength"}
def inherit_legacy_style_patterns_anti_stack_quality_judged_decision(clean: bool) -> dict:
    """Decide the inherit_legacy_style_patterns anti-stack_quality_judged decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Syntax or tech-stack quality is judged instead of aligning meta-architecture only"}
    return {"clean": False, "reason": "anti-pattern present: Syntax or tech-stack quality is judged instead of aligning meta-architecture only"}
def inherit_legacy_style_patterns_anti_bugs_copied_decision(clean: bool) -> dict:
    """Decide the inherit_legacy_style_patterns anti-bugs_copied decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Bugs from exemplar files are copied instead of reusing structure and flagging defects"}
    return {"clean": False, "reason": "anti-pattern present: Bugs from exemplar files are copied instead of reusing structure and flagging defects"}


@dataclass(frozen=True)
class InheritLegacyStyleReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_inherit_legacy_style_code(code: str) -> InheritLegacyStyleReview:
    area = classify_pattern_area(code)
    return InheritLegacyStyleReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: InheritLegacyStyleReview) -> str:
    lines = [
        "# Inherit Legacy Style Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
