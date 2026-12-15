"""Brownfield Retrospective patterns core (S568).

Deterministic, stdlib-only model of ECC's `brownfield-retrospective`
skill: running the ECC engineering process retroactively against an
existing project slice — present-state audit, backward reconstruction,
a four-axis gap register (thinking, coding practice, missing features,
technology selection), then forward fixes through the plan-TDD-review
pipeline. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> retro area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (whole-repo onboarding, fixes during baseline,
  decisions backfilled silently, gaps without evidence, wont-fix
  without reason, register not updated);
* ``BrownfieldRetrospectiveReview`` / ``review_brownfield_retrospective_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ENTRY", "AREA_AUDIT", "AREA_RECON", "AREA_GAPS", "AREA_REDESIGN", "AREA_EXECUTION",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "BrownfieldRetrospectiveReview", "review_brownfield_retrospective_code", "format_review",
"brownfield_retrospective_patterns_entry_point_decision", "brownfield_retrospective_patterns_present_state_audit_decision", "brownfield_retrospective_patterns_backward_reconstruction_decision", "brownfield_retrospective_patterns_gap_analysis_decision", "brownfield_retrospective_patterns_redesign_rethink_decision", "brownfield_retrospective_patterns_forward_execution_decision", "brownfield_retrospective_patterns_anti_whole_repo_onboarding_decision", "brownfield_retrospective_patterns_anti_fixes_during_baseline_decision", "brownfield_retrospective_patterns_anti_decisions_backfilled_silently_decision", "brownfield_retrospective_patterns_anti_gaps_without_evidence_decision", "brownfield_retrospective_patterns_anti_wontfix_without_reason_decision", "brownfield_retrospective_patterns_anti_register_not_updated_decision", ]

AREA_ENTRY = "entry_point"
AREA_AUDIT = "present_state_audit"
AREA_RECON = "backward_reconstruction"
AREA_GAPS = "gap_analysis"
AREA_REDESIGN = "redesign_rethink"
AREA_EXECUTION = "forward_execution"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ENTRY: "Entry point: pick the slice from the user signal and record the perimeter",
    AREA_AUDIT: "Present-state audit: recon, reviewers, and a baseline snapshot with file:line evidence",
    AREA_RECON: "Backward reconstruction: spec mining, git archaeology, and decision inventory",
    AREA_GAPS: "Gap analysis: four-axis register (thinking, practice, features, technology)",
    AREA_REDESIGN: "Redesign: target design, retro-ADRs, and fix-forward/rewrite/leave triage",
    AREA_EXECUTION: "Forward execution: work the register through plan-TDD-review per row",
}

IDIOMS: Dict[str, str] = {
    AREA_ENTRY: "Pick the slice from the user signal and budget it before auditing",
    AREA_AUDIT: "Audit with evidence and file:line pointers; hold fixes for the register",
    AREA_RECON: "Reconstruct decisions and behavior from git and spec mining",
    AREA_GAPS: "Register gaps on four axes with evidence pointers",
    AREA_REDESIGN: "Redesign with retro-ADRs and explicit triage decisions",
    AREA_EXECUTION: "Execute rows through the plan-TDD-review pipeline and update the register",
}


def _whole_repo_onboarding(code: str) -> bool:
    return bool(re.search(r"(?i)(retro|audit|slice|onboarding|repo)", code)) and bool(
        re.search(r"(?i)(whole.*repo.*onboarding.*first|map.*entire.*repo.*before.*slice|full.*repo.*audit.*first)", code)
    ) and not bool(re.search(r"(?i)(slice.*first|perimeter.*recorded)", code))


def _fixes_during_baseline(code: str) -> bool:
    return bool(re.search(r"(?i)(baseline|audit|fix)", code)) and bool(
        re.search(r"(?i)(fix.*during.*baseline|fixes.*applied.*during.*audit|baseline.*findings.*fixed.*immediately)", code)
    ) and not bool(re.search(r"(?i)(fixes.*held.*for.*register|findings.*held)", code))


def _decisions_backfilled_silently(code: str) -> bool:
    return bool(re.search(r"(?i)(decision|adr|backfill)", code)) and bool(
        re.search(r"(?i)(backfilled.*silently|decision.*backfilled.*no.*record|adr.*written.*as.*if.*then)", code)
    ) and not bool(re.search(r"(?i)(reconstructed.*marked|status.*proposed.*reconstructed|owner.*confirmed)", code))


def _gaps_without_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(gap|register|evidence)", code)) and bool(
        re.search(r"(?i)(gap.*without.*evidence|register.*row.*no.*pointer|gap.*no.*file.*line)", code)
    ) and not bool(re.search(r"(?i)(evidence.*pointer|file.*line.*recorded)", code))


def _wontfix_without_reason(code: str) -> bool:
    return bool(re.search(r"(?i)(wont.?fix|triage|reason)", code)) and bool(
        re.search(r"(?i)(wont.?fix.*without.*reason|wont.?fix.*silent|triage.*no.*reason)", code)
    ) and not bool(re.search(r"(?i)(reason.*recorded|wont.?fix.*reason.*logged)", code))


def _register_not_updated(code: str) -> bool:
    return bool(re.search(r"(?i)(register|status|done)", code)) and bool(
        re.search(r"(?i)(register.*not.*updated|status.*not.*marked|rows.*closed.*not.*recorded)", code)
    ) and not bool(re.search(r"(?i)(register.*updated.*with.*status|status.*marked.*and.*done)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "whole_repo_onboarding": "Mapping or onboarding the whole repo before auditing the chosen slice",
    "fixes_during_baseline": "Applying fixes during the baseline audit, corrupting the baseline",
    "decisions_backfilled_silently": "Backfilling decisions as if written at decision time",
    "gaps_without_evidence": "Registering gaps without file:line evidence pointers",
    "wontfix_without_reason": "Marking wont-fix without recording its reason",
    "register_not_updated": "Closing rows without updating the gap register status",
}
_ANTI_CHECKS = {
    "whole_repo_onboarding": _whole_repo_onboarding,
    "fixes_during_baseline": _fixes_during_baseline,
    "decisions_backfilled_silently": _decisions_backfilled_silently,
    "gaps_without_evidence": _gaps_without_evidence,
    "wontfix_without_reason": _wontfix_without_reason,
    "register_not_updated": _register_not_updated,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ENTRY: ("entry", "slice", "perimeter", "scope"),
        AREA_AUDIT: ("audit", "baseline", "present state"),
        AREA_RECON: ("reconstruction", "reconstruct", "git archaeology", "decision inventory"),
        AREA_GAPS: ("gap", "register", "four.?axis"),
        AREA_REDESIGN: ("redesign", "rethink", "target design", "adr"),
        AREA_EXECUTION: ("execution", "forward", "tdd", "pipeline"),
    }
    for area in (AREA_ENTRY, AREA_AUDIT, AREA_RECON, AREA_GAPS, AREA_REDESIGN, AREA_EXECUTION):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ENTRY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ENTRY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def brownfield_retrospective_patterns_entry_point_decision(ok: bool) -> dict:
    """Decide the entry_point decision.

    Grounded in the brownfield_retrospective_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"entry_point": bool, "reason": str}``.
    """
    if ok:
        return {"entry_point": True, "reason": "Pick the slice from the user signal and budget it before auditing"}
    return {"entry_point": False, "reason": "the entry_point idiom is not satisfied"}
def brownfield_retrospective_patterns_present_state_audit_decision(ok: bool) -> dict:
    """Decide the present_state_audit decision.

    Grounded in the brownfield_retrospective_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"present_state_audit": bool, "reason": str}``.
    """
    if ok:
        return {"present_state_audit": True, "reason": "Audit with evidence and file:line pointers; hold fixes for the register"}
    return {"present_state_audit": False, "reason": "the present_state_audit idiom is not satisfied"}
def brownfield_retrospective_patterns_backward_reconstruction_decision(ok: bool) -> dict:
    """Decide the backward_reconstruction decision.

    Grounded in the brownfield_retrospective_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"backward_reconstruction": bool, "reason": str}``.
    """
    if ok:
        return {"backward_reconstruction": True, "reason": "Reconstruct decisions and behavior from git and spec mining"}
    return {"backward_reconstruction": False, "reason": "the backward_reconstruction idiom is not satisfied"}
def brownfield_retrospective_patterns_gap_analysis_decision(ok: bool) -> dict:
    """Decide the gap_analysis decision.

    Grounded in the brownfield_retrospective_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"gap_analysis": bool, "reason": str}``.
    """
    if ok:
        return {"gap_analysis": True, "reason": "Register gaps on four axes with evidence pointers"}
    return {"gap_analysis": False, "reason": "the gap_analysis idiom is not satisfied"}
def brownfield_retrospective_patterns_redesign_rethink_decision(ok: bool) -> dict:
    """Decide the redesign_rethink decision.

    Grounded in the brownfield_retrospective_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"redesign_rethink": bool, "reason": str}``.
    """
    if ok:
        return {"redesign_rethink": True, "reason": "Redesign with retro-ADRs and explicit triage decisions"}
    return {"redesign_rethink": False, "reason": "the redesign_rethink idiom is not satisfied"}
def brownfield_retrospective_patterns_forward_execution_decision(ok: bool) -> dict:
    """Decide the forward_execution decision.

    Grounded in the brownfield_retrospective_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"forward_execution": bool, "reason": str}``.
    """
    if ok:
        return {"forward_execution": True, "reason": "Execute rows through the plan-TDD-review pipeline and update the register"}
    return {"forward_execution": False, "reason": "the forward_execution idiom is not satisfied"}
def brownfield_retrospective_patterns_anti_whole_repo_onboarding_decision(clean: bool) -> dict:
    """Decide the brownfield_retrospective_patterns anti-whole_repo_onboarding decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mapping or onboarding the whole repo before auditing the chosen slice"}
    return {"clean": False, "reason": "anti-pattern present: Mapping or onboarding the whole repo before auditing the chosen slice"}
def brownfield_retrospective_patterns_anti_fixes_during_baseline_decision(clean: bool) -> dict:
    """Decide the brownfield_retrospective_patterns anti-fixes_during_baseline decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Applying fixes during the baseline audit, corrupting the baseline"}
    return {"clean": False, "reason": "anti-pattern present: Applying fixes during the baseline audit, corrupting the baseline"}
def brownfield_retrospective_patterns_anti_decisions_backfilled_silently_decision(clean: bool) -> dict:
    """Decide the brownfield_retrospective_patterns anti-decisions_backfilled_silently decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Backfilling decisions as if written at decision time"}
    return {"clean": False, "reason": "anti-pattern present: Backfilling decisions as if written at decision time"}
def brownfield_retrospective_patterns_anti_gaps_without_evidence_decision(clean: bool) -> dict:
    """Decide the brownfield_retrospective_patterns anti-gaps_without_evidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Registering gaps without file:line evidence pointers"}
    return {"clean": False, "reason": "anti-pattern present: Registering gaps without file:line evidence pointers"}
def brownfield_retrospective_patterns_anti_wontfix_without_reason_decision(clean: bool) -> dict:
    """Decide the brownfield_retrospective_patterns anti-wontfix_without_reason decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Marking wont-fix without recording its reason"}
    return {"clean": False, "reason": "anti-pattern present: Marking wont-fix without recording its reason"}
def brownfield_retrospective_patterns_anti_register_not_updated_decision(clean: bool) -> dict:
    """Decide the brownfield_retrospective_patterns anti-register_not_updated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Closing rows without updating the gap register status"}
    return {"clean": False, "reason": "anti-pattern present: Closing rows without updating the gap register status"}


@dataclass(frozen=True)
class BrownfieldRetrospectiveReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_brownfield_retrospective_code(code: str) -> BrownfieldRetrospectiveReview:
    area = classify_pattern_area(code)
    return BrownfieldRetrospectiveReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: BrownfieldRetrospectiveReview) -> str:
    lines = ["# Brownfield Retrospective Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
