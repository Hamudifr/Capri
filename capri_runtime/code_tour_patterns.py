"""Code Tour patterns core (S500).

Deterministic, stdlib-only model of ECC's `code-tour` skill: creating
CodeTour `.tour` files — persona-targeted, step-by-step walkthroughs
with real file and line anchors, validated against the codebase. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> tour area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (flat listing, generic description, guessed anchors,
  wrong ref for PR, wrong step depth, content-only first step,
  persona mismatch, wrong output format);
* ``CodeTourReview`` / ``review_code_tour_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DISCOVER", "AREA_PERSONA", "AREA_ANCHORS", "AREA_REF", "AREA_STEPS",
    "AREA_NARRATIVE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CodeTourReview", "review_code_tour_code", "format_review",
"code_tour_patterns_discover_decision", "code_tour_patterns_persona_depth_decision", "code_tour_patterns_anchor_verification_decision", "code_tour_patterns_ref_field_decision", "code_tour_patterns_step_types_decision", "code_tour_patterns_narrative_shape_decision", "code_tour_patterns_anti_flat_listing_decision", "code_tour_patterns_anti_generic_description_decision", "code_tour_patterns_anti_guessed_anchors_decision", "code_tour_patterns_anti_wrong_ref_for_pr_decision", "code_tour_patterns_anti_wrong_step_depth_decision", "code_tour_patterns_anti_content_only_first_step_decision", "code_tour_patterns_anti_persona_mismatch_decision", "code_tour_patterns_anti_wrong_output_format_decision", ]

AREA_DISCOVER = "discover"
AREA_PERSONA = "persona_depth"
AREA_ANCHORS = "anchor_verification"
AREA_REF = "ref_field"
AREA_STEPS = "step_types"
AREA_NARRATIVE = "narrative_shape"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DISCOVER: "Discover the repo shape before writing any steps",
    AREA_PERSONA: "Infer reader persona and suggested step depth",
    AREA_ANCHORS: "Every file path and line anchor verified to exist",
    AREA_REF: "ref ties the tour to a branch/commit that has every file",
    AREA_STEPS: "Step types: content, directory, file+line, selection, pattern, URI",
    AREA_NARRATIVE: "Narrative arc: orientation, map, path, gotcha, next move",
}

IDIOMS: Dict[str, str] = {
    AREA_DISCOVER: "Read README, entry points, and configs before writing",
    AREA_PERSONA: "Pick the persona and depth from the request shape",
    AREA_ANCHORS: "Confirm every path exists and line range is in bounds",
    AREA_REF: "Set ref to the PR branch for PR tours; leave out when unsure",
    AREA_STEPS: "Use directory steps for orientation, file steps for substance",
    AREA_NARRATIVE: "Tell a path with dependency between steps, not an inventory",
}


def _flat_listing(code: str) -> bool:
    return bool(re.search(r"(?i)(tour|step)", code)) and bool(
        re.search(r"(?i)(flat|listing|inventory|list.*files)", code)
    ) and not bool(re.search(r"(?i)(story|dependency|arc)", code))


def _generic_description(code: str) -> bool:
    return bool(re.search(r"(?i)(description|step)", code)) and bool(
        re.search(r"(?i)(generic|vague|unclear|no.?concrete)", code)
    ) and not bool(re.search(r"(?i)(concrete|specific|code path|pattern)", code))


def _guessed_anchors(code: str) -> bool:
    return bool(re.search(r"(?i)(anchor|line|file)", code)) and bool(
        re.search(r"(?i)(guess|guessed|unverified|assumed)", code)
    ) and not bool(re.search(r"(?i)(verify|confirm|in.?range)", code))


def _wrong_ref_for_pr(code: str) -> bool:
    return bool(re.search(r"(?i)(ref|pr.?tour|branch)", code)) and bool(
        re.search(r"(?i)(base.?branch|develop|base)", code)
    ) and not bool(re.search(r"(?i)(pr.?branch|head.?branch|never.?base)", code))


def _wrong_step_depth(code: str) -> bool:
    return bool(re.search(r"(?i)(step|depth)", code)) and bool(
        re.search(r"(?i)(too.?many|too.?few|wrong.?count|excessive)", code)
    ) and not bool(re.search(r"(?i)(proportional|cut|reduce)", code))


def _content_only_first_step(code: str) -> bool:
    return bool(re.search(r"(?i)(first.?step|step.*first)", code)) and bool(
        re.search(r"(?i)(content.?only|no.?anchor)", code)
    ) and not bool(re.search(r"(?i)(anchor|directory|file)", code))


def _persona_mismatch(code: str) -> bool:
    return bool(re.search(r"(?i)(persona|reader)", code)) and bool(
        re.search(r"(?i)(mismatch|generic|wrong.*reader)", code)
    ) and not bool(re.search(r"(?i)(new.?joiner|architect|security|rca|specific)", code))


def _wrong_output_format(code: str) -> bool:
    return bool(re.search(r"(?i)(tour|tour.?file|output)", code)) and bool(
        re.search(r"(?i)(markdown|md.?note|ad.?hoc|prose)", code)
    ) and not bool(re.search(r"(?i)(json|tour|codetour)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "flat_listing": "Steps that list files without narrative dependency",
    "generic_description": "Descriptions that do not name a concrete code path",
    "guessed_anchors": "Anchors guessed instead of verified",
    "wrong_ref_for_pr": "PR tour pointed at the base branch",
    "wrong_step_depth": "Step count mismatched for the persona/repo size",
    "content_only_first_step": "First step is content-only without an anchor",
    "persona_mismatch": "Tour written for a generic engineer, not the reader",
    "wrong_output_format": "Ad-hoc markdown instead of a .tour JSON file",
}
_ANTI_CHECKS = {
    "flat_listing": _flat_listing,
    "generic_description": _generic_description,
    "guessed_anchors": _guessed_anchors,
    "wrong_ref_for_pr": _wrong_ref_for_pr,
    "wrong_step_depth": _wrong_step_depth,
    "content_only_first_step": _content_only_first_step,
    "persona_mismatch": _persona_mismatch,
    "wrong_output_format": _wrong_output_format,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DISCOVER: ("discover", "repo shape", "explore the repo"),
        AREA_PERSONA: ("persona depth", "persona", "reader"),
        AREA_ANCHORS: ("anchor verification", "anchors", "verify anchors"),
        AREA_REF: ("ref field", "ref", "branch commit"),
        AREA_STEPS: ("step types", "step type", "directory step", "selection step"),
        AREA_NARRATIVE: ("narrative shape", "narrative", "story arc", "arc"),
    }
    for area in (AREA_DISCOVER, AREA_PERSONA, AREA_ANCHORS, AREA_REF, AREA_STEPS, AREA_NARRATIVE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DISCOVER


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DISCOVER])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def code_tour_patterns_discover_decision(ok: bool) -> dict:
    """Decide the discover decision.

    Grounded in the code_tour_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"discover": bool, "reason": str}``.
    """
    if ok:
        return {"discover": True, "reason": "Read README, entry points, and configs before writing"}
    return {"discover": False, "reason": "the discover idiom is not satisfied"}
def code_tour_patterns_persona_depth_decision(ok: bool) -> dict:
    """Decide the persona_depth decision.

    Grounded in the code_tour_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"persona_depth": bool, "reason": str}``.
    """
    if ok:
        return {"persona_depth": True, "reason": "Pick the persona and depth from the request shape"}
    return {"persona_depth": False, "reason": "the persona_depth idiom is not satisfied"}
def code_tour_patterns_anchor_verification_decision(ok: bool) -> dict:
    """Decide the anchor_verification decision.

    Grounded in the code_tour_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"anchor_verification": bool, "reason": str}``.
    """
    if ok:
        return {"anchor_verification": True, "reason": "Confirm every path exists and line range is in bounds"}
    return {"anchor_verification": False, "reason": "the anchor_verification idiom is not satisfied"}
def code_tour_patterns_ref_field_decision(ok: bool) -> dict:
    """Decide the ref_field decision.

    Grounded in the code_tour_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"ref_field": bool, "reason": str}``.
    """
    if ok:
        return {"ref_field": True, "reason": "Set ref to the PR branch for PR tours; leave out when unsure"}
    return {"ref_field": False, "reason": "the ref_field idiom is not satisfied"}
def code_tour_patterns_step_types_decision(ok: bool) -> dict:
    """Decide the step_types decision.

    Grounded in the code_tour_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"step_types": bool, "reason": str}``.
    """
    if ok:
        return {"step_types": True, "reason": "Use directory steps for orientation, file steps for substance"}
    return {"step_types": False, "reason": "the step_types idiom is not satisfied"}
def code_tour_patterns_narrative_shape_decision(ok: bool) -> dict:
    """Decide the narrative_shape decision.

    Grounded in the code_tour_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"narrative_shape": bool, "reason": str}``.
    """
    if ok:
        return {"narrative_shape": True, "reason": "Tell a path with dependency between steps, not an inventory"}
    return {"narrative_shape": False, "reason": "the narrative_shape idiom is not satisfied"}
def code_tour_patterns_anti_flat_listing_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-flat_listing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Steps that list files without narrative dependency"}
    return {"clean": False, "reason": "anti-pattern present: Steps that list files without narrative dependency"}
def code_tour_patterns_anti_generic_description_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-generic_description decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Descriptions that do not name a concrete code path"}
    return {"clean": False, "reason": "anti-pattern present: Descriptions that do not name a concrete code path"}
def code_tour_patterns_anti_guessed_anchors_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-guessed_anchors decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Anchors guessed instead of verified"}
    return {"clean": False, "reason": "anti-pattern present: Anchors guessed instead of verified"}
def code_tour_patterns_anti_wrong_ref_for_pr_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-wrong_ref_for_pr decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: PR tour pointed at the base branch"}
    return {"clean": False, "reason": "anti-pattern present: PR tour pointed at the base branch"}
def code_tour_patterns_anti_wrong_step_depth_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-wrong_step_depth decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Step count mismatched for the persona/repo size"}
    return {"clean": False, "reason": "anti-pattern present: Step count mismatched for the persona/repo size"}
def code_tour_patterns_anti_content_only_first_step_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-content_only_first_step decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: First step is content-only without an anchor"}
    return {"clean": False, "reason": "anti-pattern present: First step is content-only without an anchor"}
def code_tour_patterns_anti_persona_mismatch_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-persona_mismatch decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Tour written for a generic engineer, not the reader"}
    return {"clean": False, "reason": "anti-pattern present: Tour written for a generic engineer, not the reader"}
def code_tour_patterns_anti_wrong_output_format_decision(clean: bool) -> dict:
    """Decide the code_tour_patterns anti-wrong_output_format decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ad-hoc markdown instead of a .tour JSON file"}
    return {"clean": False, "reason": "anti-pattern present: Ad-hoc markdown instead of a .tour JSON file"}


@dataclass(frozen=True)
class CodeTourReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_code_tour_code(code: str) -> CodeTourReview:
    area = classify_pattern_area(code)
    return CodeTourReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CodeTourReview) -> str:
    lines = ["# Code Tour Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
