"""Deterministic pattern rules for the tasteforge-video skill (S645).

Adopts the tasteforge-video ECC skill: ECC's packaged offline engine and
its strict evidence contract — interview taste, distill it into a
structured style pack, validate the pack, apply its measured cadence and
look, export an editable timeline, and audit provenance with fail-closed
provider boundaries.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_INTERVIEW", "AREA_VALIDATE", "AREA_APPLY", "AREA_EXPORT",
    "AREA_AUDIT", "AREA_BOUNDARY",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TasteforgeVideoReview", "review_tasteforge_video_code", "format_review",
"tasteforge_video_patterns_interview_distill_decision", "tasteforge_video_patterns_pack_validation_decision", "tasteforge_video_patterns_apply_plan_decision", "tasteforge_video_patterns_export_timeline_decision", "tasteforge_video_patterns_provenance_audit_decision", "tasteforge_video_patterns_fail_closed_boundary_decision", "tasteforge_video_patterns_anti_live_call_unauthorized_decision", "tasteforge_video_patterns_anti_claim_workflow_saved_decision", "tasteforge_video_patterns_anti_merged_look_content_decision", "tasteforge_video_patterns_anti_boolean_as_number_decision", "tasteforge_video_patterns_anti_missing_manifest_decision", "tasteforge_video_patterns_anti_accept_weakened_validation_decision", ]

AREA_INTERVIEW = "interview_distill"
AREA_VALIDATE = "pack_validation"
AREA_APPLY = "apply_plan"
AREA_EXPORT = "export_timeline"
AREA_AUDIT = "provenance_audit"
AREA_BOUNDARY = "fail_closed_boundary"

PATTERN_AREAS: Dict[str, str] = {
    AREA_INTERVIEW: "Interview and distill: collect the look axes, then map the profile onto the spec schema offline",
    AREA_VALIDATE: "Pack validation: check the pack against its schemas, reporting errors vs warnings",
    AREA_APPLY: "Apply plan: plan shot durations from the pack's measured cadence over local clips",
    AREA_EXPORT: "Export timeline: write CMX3600 EDL and FCPXML 1.9 with frame-exact events",
    AREA_AUDIT: "Provenance audit: report lineage, generation history, and pointer-only provider references",
    AREA_BOUNDARY: "Fail-closed boundary: provider generation requires explicit authorization; offline runs never call it",
}

IDIOMS: Dict[str, str] = {
    AREA_INTERVIEW: "Collect the look axes, then distill the profile onto the spec schema offline",
    AREA_VALIDATE: "Validate the pack against its schemas and report errors vs warnings",
    AREA_APPLY: "Plan shot durations from the pack's measured cadence over local clips",
    AREA_EXPORT: "Export CMX3600 EDL and FCPXML 1.9 with frame-exact timeline events",
    AREA_AUDIT: "Audit provenance with recovered-source digests and pointer-only provider references",
    AREA_BOUNDARY: "Keep provider generation fail-closed behind explicit separate authorization",
}


def _live_call_unauthorized(code: str) -> bool:
    return bool(re.search(r"(?i)(provider|fal|live)", code)) and bool(
        re.search(r"(?i)(live.*call.*without.*authorization|provider.*call.*unauthorized|live.*run.*without.*lane)", code)
    ) and not bool(re.search(r"(?i)(fail.closed|explicit.*authorization|separate.*lane)", code))


def _claim_workflow_saved(code: str) -> bool:
    return bool(re.search(r"(?i)(workflow|saved|fal)", code)) and bool(
        re.search(r"(?i)(claim.*fal.*workflow.*saved|workflow.*assumed.*saved|fal.*workflow.*persisted)", code)
    ) and not bool(re.search(r"(?i)(workflow.*reference.only|dry.run.*semantics)", code))


def _merged_look_content(code: str) -> bool:
    return bool(re.search(r"(?i)(look|content|brief)", code)) and bool(
        re.search(r"(?i)(look.*and.*content.*merged|look.*axes.*merged.*with.*content|content.*and.*look.*combined)", code)
    ) and not bool(re.search(r"(?i)(look.*and.*content.*separate|kept.*separate)", code))


def _boolean_as_number(code: str) -> bool:
    return bool(re.search(r"(?i)(boolean|number|integer|duration)", code)) and bool(
        re.search(r"(?i)(boolean.*as.*number|true.*false.*used.*as.*duration|boolean.*value.*accepted)", code)
    ) and not bool(re.search(r"(?i)(finite.*real.*required|reject.*boolean)", code))


def _missing_manifest(code: str) -> bool:
    return bool(re.search(r"(?i)(manifest|bundle|validation)", code)) and bool(
        re.search(r"(?i)(missing.*manifest.*accepted|manifest.*missing.*not.*rejected|bundle.*validation.*skipped)", code)
    ) and not bool(re.search(r"(?i)(manifest.*required|bundle.*validated)", code))


def _accept_weakened_validation(code: str) -> bool:
    return bool(re.search(r"(?i)(validation|receipt|evidence)", code)) and bool(
        re.search(r"(?i)(validation.*weakened|receipt.*repaired.*by.*deleting|validation.*skipped.*to.*pass)", code)
    ) and not bool(re.search(r"(?i)(validation.*enforced|fail.closed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "live_call_unauthorized": "A provider live call runs without explicit separate authorization",
    "claim_workflow_saved": "A Fal workflow is claimed to be saved from a local endpoint reference",
    "merged_look_content": "The look axes and the content brief are merged instead of kept separate",
    "boolean_as_number": "A boolean is used as a number in timeline, evidence, or duration data",
    "missing_manifest": "A missing image, video, or 3D-asset manifest is accepted instead of failing closed",
    "accept_weakened_validation": "Validation is weakened or evidence deleted to repair a failed receipt",
}

_ANTI_CHECKS = {
    "live_call_unauthorized": _live_call_unauthorized,
    "claim_workflow_saved": _claim_workflow_saved,
    "merged_look_content": _merged_look_content,
    "boolean_as_number": _boolean_as_number,
    "missing_manifest": _missing_manifest,
    "accept_weakened_validation": _accept_weakened_validation,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_INTERVIEW: ("interview", "distill", "profile", "spec"),
        AREA_VALIDATE: ("validat", "inspect", "schema", "pack check"),
        AREA_APPLY: ("apply", "plan", "cadence", "local clip"),
        AREA_EXPORT: ("export", "edl", "fcpxml", "timeline"),
        AREA_AUDIT: ("audit", "provenance", "lineage"),
        AREA_BOUNDARY: ("boundary", "provider", "fail.closed", "authorization"),
    }
    for area in (AREA_INTERVIEW, AREA_VALIDATE, AREA_APPLY, AREA_EXPORT,
                 AREA_AUDIT, AREA_BOUNDARY):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_INTERVIEW


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_INTERVIEW])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def tasteforge_video_patterns_interview_distill_decision(ok: bool) -> dict:
    """Decide the interview_distill decision.

    Grounded in the tasteforge_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"interview_distill": bool, "reason": str}``.
    """
    if ok:
        return {"interview_distill": True, "reason": "Collect the look axes, then distill the profile onto the spec schema offline"}
    return {"interview_distill": False, "reason": "the interview_distill idiom is not satisfied"}
def tasteforge_video_patterns_pack_validation_decision(ok: bool) -> dict:
    """Decide the pack_validation decision.

    Grounded in the tasteforge_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pack_validation": bool, "reason": str}``.
    """
    if ok:
        return {"pack_validation": True, "reason": "Validate the pack against its schemas and report errors vs warnings"}
    return {"pack_validation": False, "reason": "the pack_validation idiom is not satisfied"}
def tasteforge_video_patterns_apply_plan_decision(ok: bool) -> dict:
    """Decide the apply_plan decision.

    Grounded in the tasteforge_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"apply_plan": bool, "reason": str}``.
    """
    if ok:
        return {"apply_plan": True, "reason": "Plan shot durations from the pack's measured cadence over local clips"}
    return {"apply_plan": False, "reason": "the apply_plan idiom is not satisfied"}
def tasteforge_video_patterns_export_timeline_decision(ok: bool) -> dict:
    """Decide the export_timeline decision.

    Grounded in the tasteforge_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"export_timeline": bool, "reason": str}``.
    """
    if ok:
        return {"export_timeline": True, "reason": "Export CMX3600 EDL and FCPXML 1.9 with frame-exact timeline events"}
    return {"export_timeline": False, "reason": "the export_timeline idiom is not satisfied"}
def tasteforge_video_patterns_provenance_audit_decision(ok: bool) -> dict:
    """Decide the provenance_audit decision.

    Grounded in the tasteforge_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"provenance_audit": bool, "reason": str}``.
    """
    if ok:
        return {"provenance_audit": True, "reason": "Audit provenance with recovered-source digests and pointer-only provider references"}
    return {"provenance_audit": False, "reason": "the provenance_audit idiom is not satisfied"}
def tasteforge_video_patterns_fail_closed_boundary_decision(ok: bool) -> dict:
    """Decide the fail_closed_boundary decision.

    Grounded in the tasteforge_video_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"fail_closed_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"fail_closed_boundary": True, "reason": "Keep provider generation fail-closed behind explicit separate authorization"}
    return {"fail_closed_boundary": False, "reason": "the fail_closed_boundary idiom is not satisfied"}
def tasteforge_video_patterns_anti_live_call_unauthorized_decision(clean: bool) -> dict:
    """Decide the tasteforge_video_patterns anti-live_call_unauthorized decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A provider live call runs without explicit separate authorization"}
    return {"clean": False, "reason": "anti-pattern present: A provider live call runs without explicit separate authorization"}
def tasteforge_video_patterns_anti_claim_workflow_saved_decision(clean: bool) -> dict:
    """Decide the tasteforge_video_patterns anti-claim_workflow_saved decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A Fal workflow is claimed to be saved from a local endpoint reference"}
    return {"clean": False, "reason": "anti-pattern present: A Fal workflow is claimed to be saved from a local endpoint reference"}
def tasteforge_video_patterns_anti_merged_look_content_decision(clean: bool) -> dict:
    """Decide the tasteforge_video_patterns anti-merged_look_content decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The look axes and the content brief are merged instead of kept separate"}
    return {"clean": False, "reason": "anti-pattern present: The look axes and the content brief are merged instead of kept separate"}
def tasteforge_video_patterns_anti_boolean_as_number_decision(clean: bool) -> dict:
    """Decide the tasteforge_video_patterns anti-boolean_as_number decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A boolean is used as a number in timeline, evidence, or duration data"}
    return {"clean": False, "reason": "anti-pattern present: A boolean is used as a number in timeline, evidence, or duration data"}
def tasteforge_video_patterns_anti_missing_manifest_decision(clean: bool) -> dict:
    """Decide the tasteforge_video_patterns anti-missing_manifest decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A missing image, video, or 3D-asset manifest is accepted instead of failing closed"}
    return {"clean": False, "reason": "anti-pattern present: A missing image, video, or 3D-asset manifest is accepted instead of failing closed"}
def tasteforge_video_patterns_anti_accept_weakened_validation_decision(clean: bool) -> dict:
    """Decide the tasteforge_video_patterns anti-accept_weakened_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Validation is weakened or evidence deleted to repair a failed receipt"}
    return {"clean": False, "reason": "anti-pattern present: Validation is weakened or evidence deleted to repair a failed receipt"}


@dataclass(frozen=True)
class TasteforgeVideoReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_tasteforge_video_code(code: str) -> TasteforgeVideoReview:
    area = classify_pattern_area(code)
    return TasteforgeVideoReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: TasteforgeVideoReview) -> str:
    lines = [
        "# TasteForge Video Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
