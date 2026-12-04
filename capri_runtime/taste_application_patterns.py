"""Deterministic pattern rules for the taste-application skill (S643).

Adopts the taste-application ECC skill: generate new video against a
distilled style pack and cut it into a finished piece — plan takes from
the reference's cut rhythm, generate on fal, grade with the pack's
measured LUT, cut at the measured cadence, and verify numerically.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_CONTRACT", "AREA_LABOUR", "AREA_TAKES", "AREA_CUTTING",
    "AREA_GRADING", "AREA_VERIFY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TasteApplicationReview", "review_taste_application_code",
    "format_review",
"taste_application_patterns_execution_contract_decision", "taste_application_patterns_division_of_labour_decision", "taste_application_patterns_takes_not_shots_decision", "taste_application_patterns_cutting_rules_decision", "taste_application_patterns_grading_rules_decision", "taste_application_patterns_verify_believe_decision", "taste_application_patterns_anti_one_gen_per_shot_decision", "taste_application_patterns_anti_colour_in_prompt_decision", "taste_application_patterns_anti_stream_copy_cuts_decision", "taste_application_patterns_anti_contiguous_base_cuts_decision", "taste_application_patterns_anti_compose_overlay_trust_decision", "taste_application_patterns_anti_mae_alone_decision", ]

AREA_CONTRACT = "execution_contract"
AREA_LABOUR = "division_of_labour"
AREA_TAKES = "takes_not_shots"
AREA_CUTTING = "cutting_rules"
AREA_GRADING = "grading_rules"
AREA_VERIFY = "verify_believe"

PATTERN_AREAS: Dict[str, str] = {
    AREA_CONTRACT: "Execution contract: dry-run defaults, duration is best-effort, manifest retains actual duration",
    AREA_LABOUR: "Division of labour: the model supplies content and motion; the pack supplies colour and rhythm",
    AREA_TAKES: "Takes not shots: roll longer takes and cut inside them instead of one generation per shot",
    AREA_CUTTING: "Cutting rules: re-encode never stream-copy, use real shot boundaries, sample the reference distribution",
    AREA_GRADING: "Grading rules: direct measurement beats baked LUT, anchor when histograms differ, small batch sizes",
    AREA_VERIFY: "Verify then believe: check distribution shape, not just moments, before believing a result",
}

IDIOMS: Dict[str, str] = {
    AREA_CONTRACT: "Default to dry-run and treat duration as a best-effort cadence target",
    AREA_LABOUR: "Let the model supply content and motion while the pack supplies colour and rhythm",
    AREA_TAKES: "Generate takes, not shots, and cut inside the longer generation",
    AREA_CUTTING: "Re-encode cuts, use real shot boundaries, and sample the reference's distribution",
    AREA_GRADING: "Measure directly, anchor when histograms differ, and grade in small batches",
    AREA_VERIFY: "Verify distribution shape before believing any stage's claim",
}


def _one_gen_per_shot(code: str) -> bool:
    return bool(re.search(r"(?i)(generation|shot|efficiency)", code)) and bool(
        re.search(r"(?i)(one.*generation.*per.*shot|generation.*per.*shot.*used|shot.*per.*generation)", code)
    ) and not bool(re.search(r"(?i)(takes.*not.*shots|group.*shots.*into.*takes)", code))


def _colour_in_prompt(code: str) -> bool:
    return bool(re.search(r"(?i)(prompt|colour|color)", code)) and bool(
        re.search(r"(?i)(colour.*in.*the.*prompt|color.*words.*in.*prompt|colour.*language.*in.*prompt)", code)
    ) and not bool(re.search(r"(?i)(colour.*none|color.*none.*render)", code))


def _stream_copy_cuts(code: str) -> bool:
    return bool(re.search(r"(?i)(cut|stream.?copy|re-encode)", code)) and bool(
        re.search(r"(?i)(stream.?copy.*cuts|cuts.*stream.?copied|stream.?copy.*instead.*of.*re-encode)", code)
    ) and not bool(re.search(r"(?i)(re-encode.*cuts|never.*stream.?copy)", code))


def _contiguous_base_cuts(code: str) -> bool:
    return bool(re.search(r"(?i)(base.?video|footage|boundary)", code)) and bool(
        re.search(r"(?i)(base.*video.*cut.*contiguously|contiguous.*pieces.*reassembled|contiguous.*slicing)", code)
    ) and not bool(re.search(r"(?i)(real.*boundaries.*detected|discontinuous.*picks)", code))


def _compose_overlay_trust(code: str) -> bool:
    return bool(re.search(r"(?i)(compose|overlay|second.?track)", code)) and bool(
        re.search(r"(?i)(trust.*compose.*to.*overlay|compose.*assumed.*to.*overlay|compose.*second.*track.*accepted)", code)
    ) and not bool(re.search(r"(?i)(compose.*cannot.*overlay|composite.*locally)", code))


def _mae_alone(code: str) -> bool:
    return bool(re.search(r"(?i)(mae|metric|verify)", code)) and bool(
        re.search(r"(?i)(mae.*alone|trust.*mae.*only|ship.*on.*mae.*alone)", code)
    ) and not bool(re.search(r"(?i)(background.*share.*check|distribution.*shape)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "one_gen_per_shot": "One generation is made per shot instead of rolling longer takes",
    "colour_in_prompt": "Colour language is put in the generation prompt instead of rendering neutral",
    "stream_copy_cuts": "Cuts are stream-copied instead of re-encoded, destroying sub-second rhythm",
    "contiguous_base_cuts": "A base video is sliced into contiguous pieces, reassembling the original",
    "compose_overlay_trust": "The compose endpoint is trusted to overlay a second track",
    "mae_alone": "Results are shipped on MAE alone without the background-share check",
}

_ANTI_CHECKS = {
    "one_gen_per_shot": _one_gen_per_shot,
    "colour_in_prompt": _colour_in_prompt,
    "stream_copy_cuts": _stream_copy_cuts,
    "contiguous_base_cuts": _contiguous_base_cuts,
    "compose_overlay_trust": _compose_overlay_trust,
    "mae_alone": _mae_alone,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_CONTRACT: ("contract", "dry-run", "manifest", "duration"),
        AREA_LABOUR: ("division", "labour", "model.*content", "pack.*colour"),
        AREA_TAKES: ("take", "shot", "efficiency"),
        AREA_CUTTING: ("cut", "stream.?copy", "re-encode", "boundary"),
        AREA_GRADING: ("grad", "lut", "histogram", "batch"),
        AREA_VERIFY: ("verify", "believe", "distribution", "metric"),
    }
    for area in (AREA_CONTRACT, AREA_LABOUR, AREA_TAKES, AREA_CUTTING,
                 AREA_GRADING, AREA_VERIFY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_CONTRACT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_CONTRACT])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def taste_application_patterns_execution_contract_decision(ok: bool) -> dict:
    """Decide the execution_contract decision.

    Grounded in the taste_application_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"execution_contract": bool, "reason": str}``.
    """
    if ok:
        return {"execution_contract": True, "reason": "Default to dry-run and treat duration as a best-effort cadence target"}
    return {"execution_contract": False, "reason": "the execution_contract idiom is not satisfied"}
def taste_application_patterns_division_of_labour_decision(ok: bool) -> dict:
    """Decide the division_of_labour decision.

    Grounded in the taste_application_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"division_of_labour": bool, "reason": str}``.
    """
    if ok:
        return {"division_of_labour": True, "reason": "Let the model supply content and motion while the pack supplies colour and rhythm"}
    return {"division_of_labour": False, "reason": "the division_of_labour idiom is not satisfied"}
def taste_application_patterns_takes_not_shots_decision(ok: bool) -> dict:
    """Decide the takes_not_shots decision.

    Grounded in the taste_application_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"takes_not_shots": bool, "reason": str}``.
    """
    if ok:
        return {"takes_not_shots": True, "reason": "Generate takes, not shots, and cut inside the longer generation"}
    return {"takes_not_shots": False, "reason": "the takes_not_shots idiom is not satisfied"}
def taste_application_patterns_cutting_rules_decision(ok: bool) -> dict:
    """Decide the cutting_rules decision.

    Grounded in the taste_application_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cutting_rules": bool, "reason": str}``.
    """
    if ok:
        return {"cutting_rules": True, "reason": "Re-encode cuts, use real shot boundaries, and sample the reference's distribution"}
    return {"cutting_rules": False, "reason": "the cutting_rules idiom is not satisfied"}
def taste_application_patterns_grading_rules_decision(ok: bool) -> dict:
    """Decide the grading_rules decision.

    Grounded in the taste_application_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"grading_rules": bool, "reason": str}``.
    """
    if ok:
        return {"grading_rules": True, "reason": "Measure directly, anchor when histograms differ, and grade in small batches"}
    return {"grading_rules": False, "reason": "the grading_rules idiom is not satisfied"}
def taste_application_patterns_verify_believe_decision(ok: bool) -> dict:
    """Decide the verify_believe decision.

    Grounded in the taste_application_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verify_believe": bool, "reason": str}``.
    """
    if ok:
        return {"verify_believe": True, "reason": "Verify distribution shape before believing any stage's claim"}
    return {"verify_believe": False, "reason": "the verify_believe idiom is not satisfied"}
def taste_application_patterns_anti_one_gen_per_shot_decision(clean: bool) -> dict:
    """Decide the taste_application_patterns anti-one_gen_per_shot decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: One generation is made per shot instead of rolling longer takes"}
    return {"clean": False, "reason": "anti-pattern present: One generation is made per shot instead of rolling longer takes"}
def taste_application_patterns_anti_colour_in_prompt_decision(clean: bool) -> dict:
    """Decide the taste_application_patterns anti-colour_in_prompt decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Colour language is put in the generation prompt instead of rendering neutral"}
    return {"clean": False, "reason": "anti-pattern present: Colour language is put in the generation prompt instead of rendering neutral"}
def taste_application_patterns_anti_stream_copy_cuts_decision(clean: bool) -> dict:
    """Decide the taste_application_patterns anti-stream_copy_cuts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Cuts are stream-copied instead of re-encoded, destroying sub-second rhythm"}
    return {"clean": False, "reason": "anti-pattern present: Cuts are stream-copied instead of re-encoded, destroying sub-second rhythm"}
def taste_application_patterns_anti_contiguous_base_cuts_decision(clean: bool) -> dict:
    """Decide the taste_application_patterns anti-contiguous_base_cuts decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A base video is sliced into contiguous pieces, reassembling the original"}
    return {"clean": False, "reason": "anti-pattern present: A base video is sliced into contiguous pieces, reassembling the original"}
def taste_application_patterns_anti_compose_overlay_trust_decision(clean: bool) -> dict:
    """Decide the taste_application_patterns anti-compose_overlay_trust decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The compose endpoint is trusted to overlay a second track"}
    return {"clean": False, "reason": "anti-pattern present: The compose endpoint is trusted to overlay a second track"}
def taste_application_patterns_anti_mae_alone_decision(clean: bool) -> dict:
    """Decide the taste_application_patterns anti-mae_alone decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Results are shipped on MAE alone without the background-share check"}
    return {"clean": False, "reason": "anti-pattern present: Results are shipped on MAE alone without the background-share check"}


@dataclass(frozen=True)
class TasteApplicationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_taste_application_code(code: str) -> TasteApplicationReview:
    area = classify_pattern_area(code)
    return TasteApplicationReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TasteApplicationReview) -> str:
    lines = [
        "# Taste Application Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
