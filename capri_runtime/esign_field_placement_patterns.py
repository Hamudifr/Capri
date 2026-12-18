"""Esign field placement patterns core (S590).

Deterministic, stdlib-only model of ECC's `esign-field-placement`
skill: a deterministic method for placing signature, date, and text
fields in a web e-signature composer through a browser automation
session, using a fixed signature page, numeric Location panel
coordinates, and a save-as-draft default with a hard gate before send.
The adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> placement area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (unverified origin, degenerate calibration, drag
  positioning, field wrong owner, evidence missing, draft skipped);
* ``EsignFieldPlacementReview`` / ``review_esign_field_placement_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_TARGET_GATE", "AREA_RECIPIENTS", "AREA_CALIBRATION",
    "AREA_PLACEMENT", "AREA_EVIDENCE", "AREA_HARD_GATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "EsignFieldPlacementReview", "review_esign_field_placement_code",
    "format_review",
"esign_field_placement_patterns_trusted_target_gate_decision", "esign_field_placement_patterns_recipient_setup_decision", "esign_field_placement_patterns_coordinate_calibration_decision", "esign_field_placement_patterns_field_placement_decision", "esign_field_placement_patterns_evidence_capture_decision", "esign_field_placement_patterns_send_hard_gate_decision", "esign_field_placement_patterns_anti_unverified_origin_decision", "esign_field_placement_patterns_anti_degenerate_calibration_decision", "esign_field_placement_patterns_anti_drag_positioning_decision", "esign_field_placement_patterns_anti_field_wrong_owner_decision", "esign_field_placement_patterns_anti_evidence_missing_decision", "esign_field_placement_patterns_anti_draft_skipped_decision", ]

AREA_TARGET_GATE = "trusted_target_gate"
AREA_RECIPIENTS = "recipient_setup"
AREA_CALIBRATION = "coordinate_calibration"
AREA_PLACEMENT = "field_placement"
AREA_EVIDENCE = "evidence_capture"
AREA_HARD_GATE = "send_hard_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_TARGET_GATE: "Target gate: validate the browser context against trusted operator configuration before reads or mutations",
    AREA_RECIPIENTS: "Recipient setup: signing order, our signer first, counterparty second, cc as copy only",
    AREA_CALIBRATION: "Coordinate calibration: solve scale and origin from independent references per axis",
    AREA_PLACEMENT: "Field placement: select the owning recipient, drop to a neutral spot, set numeric x/y, deselect",
    AREA_EVIDENCE: "Evidence capture: screenshot the signature page with an opaque evidence identifier before send",
    AREA_HARD_GATE: "Hard gate: default to save-as-draft; send only with explicit operator approval and composer confirmation",
}

IDIOMS: Dict[str, str] = {
    AREA_TARGET_GATE: "Revalidate the trusted origin and identity immediately before every read and mutation",
    AREA_RECIPIENTS: "Enable signing order and assign fields to the owning recipient before placing them",
    AREA_CALIBRATION: "Solve origin and scale from independent references on each axis, never guess",
    AREA_PLACEMENT: "Enter coordinates through numeric inputs — never nudge by drag",
    AREA_EVIDENCE: "Capture an operator-reviewed screenshot bound to the envelope before any send decision",
    AREA_HARD_GATE: "Save as draft by default and treat send as an explicit, bound, expiring approval",
}


def _unverified_origin(code: str) -> bool:
    return bool(re.search(r"(?i)(origin|target|gate|browser|composer)", code)) and bool(
        re.search(r"(?i)(action.*without.*trusted.*origin|origin.*gate.*skipped|target.*unverified|mutate.*without.*trusted.*origin)", code)
    ) and not bool(re.search(r"(?i)(origin.*validated|trusted.*gate.*passed)", code))


def _degenerate_calibration(code: str) -> bool:
    return bool(re.search(r"(?i)(calibration|scale|origin|coordinate)", code)) and bool(
        re.search(r"(?i)(degenerate.*calibration|one.*point.*calibration|calibration.*without.*two.*points)", code)
    ) and not bool(re.search(r"(?i)(two.*points.*used|calibration.*verified)", code))


def _drag_positioning(code: str) -> bool:
    return bool(re.search(r"(?i)(position|drag|location|coordinate)", code)) and bool(
        re.search(r"(?i)(position.*by.*drag|drag.*used.*for.*positioning|nudge.*by.*drag)", code)
    ) and not bool(re.search(r"(?i)(numeric.*input.*used|location.*panel.*used)", code))


def _field_wrong_owner(code: str) -> bool:
    return bool(re.search(r"(?i)(field|recipient|owner|placement)", code)) and bool(
        re.search(r"(?i)(field.*wrong.*recipient|field.*owner.*mismatch|field.*placed.*wrong.*recipient)", code)
    ) and not bool(re.search(r"(?i)(field.*owner.*verified|recipient.*matched.*to.*field)", code))


def _evidence_missing(code: str) -> bool:
    return bool(re.search(r"(?i)(evidence|screenshot|send|gate)", code)) and bool(
        re.search(r"(?i)(send.*without.*evidence|no.*screenshot.*captured|evidence.*missing.*before.*send|send.*without.*screenshot)", code)
    ) and not bool(re.search(r"(?i)(screenshot.*captured|evidence.*bound.*to.*envelope)", code))


def _draft_skipped(code: str) -> bool:
    return bool(re.search(r"(?i)(send|draft|approval|gate)", code)) and bool(
        re.search(r"(?i)(send.*without.*draft.*default|draft.*skipped|send.*without.*operator.*approval)", code)
    ) and not bool(re.search(r"(?i)(save.*as.*draft|draft.*saved.*by.*default)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "unverified_origin": "Performing reads or mutations without validating the trusted browser origin and identity",
    "degenerate_calibration": "Calibrating coordinates from a degenerate or single-point reference",
    "drag_positioning": "Positioning fields by drag instead of numeric Location panel inputs",
    "field_wrong_owner": "Placing a field while the wrong recipient is selected, misassigning ownership",
    "evidence_missing": "Making a send decision without an operator-reviewed screenshot",
    "draft_skipped": "Sending an envelope without the save-as-draft default and explicit operator approval",
}

_ANTI_CHECKS = {
    "unverified_origin": _unverified_origin,
    "degenerate_calibration": _degenerate_calibration,
    "drag_positioning": _drag_positioning,
    "field_wrong_owner": _field_wrong_owner,
    "evidence_missing": _evidence_missing,
    "draft_skipped": _draft_skipped,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_TARGET_GATE: ("trusted", "target", "identity"),
        AREA_RECIPIENTS: ("recipient", "signing order", "signer", "cc"),
        AREA_CALIBRATION: ("calibration", "scale", "origin", "coordinate", "transform"),
        AREA_PLACEMENT: ("placement", "field", "location", "position", "drop"),
        AREA_EVIDENCE: ("evidence", "screenshot", "capture", "digest"),
        AREA_HARD_GATE: ("gate", "send", "draft", "approval", "provenance"),
    }
    for area in (AREA_TARGET_GATE, AREA_RECIPIENTS, AREA_CALIBRATION,
                 AREA_PLACEMENT, AREA_EVIDENCE, AREA_HARD_GATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_TARGET_GATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_TARGET_GATE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


def esign_field_placement_patterns_trusted_target_gate_decision(ok: bool) -> dict:
    """Decide the trusted_target_gate decision.

    Grounded in the esign_field_placement_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"trusted_target_gate": bool, "reason": str}``.
    """
    if ok:
        return {"trusted_target_gate": True, "reason": "Revalidate the trusted origin and identity immediately before every read and mutation"}
    return {"trusted_target_gate": False, "reason": "the trusted_target_gate idiom is not satisfied"}
def esign_field_placement_patterns_recipient_setup_decision(ok: bool) -> dict:
    """Decide the recipient_setup decision.

    Grounded in the esign_field_placement_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"recipient_setup": bool, "reason": str}``.
    """
    if ok:
        return {"recipient_setup": True, "reason": "Enable signing order and assign fields to the owning recipient before placing them"}
    return {"recipient_setup": False, "reason": "the recipient_setup idiom is not satisfied"}
def esign_field_placement_patterns_coordinate_calibration_decision(ok: bool) -> dict:
    """Decide the coordinate_calibration decision.

    Grounded in the esign_field_placement_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"coordinate_calibration": bool, "reason": str}``.
    """
    if ok:
        return {"coordinate_calibration": True, "reason": "Solve origin and scale from independent references on each axis, never guess"}
    return {"coordinate_calibration": False, "reason": "the coordinate_calibration idiom is not satisfied"}
def esign_field_placement_patterns_field_placement_decision(ok: bool) -> dict:
    """Decide the field_placement decision.

    Grounded in the esign_field_placement_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"field_placement": bool, "reason": str}``.
    """
    if ok:
        return {"field_placement": True, "reason": "Enter coordinates through numeric inputs \u2014 never nudge by drag"}
    return {"field_placement": False, "reason": "the field_placement idiom is not satisfied"}
def esign_field_placement_patterns_evidence_capture_decision(ok: bool) -> dict:
    """Decide the evidence_capture decision.

    Grounded in the esign_field_placement_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_capture": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_capture": True, "reason": "Capture an operator-reviewed screenshot bound to the envelope before any send decision"}
    return {"evidence_capture": False, "reason": "the evidence_capture idiom is not satisfied"}
def esign_field_placement_patterns_send_hard_gate_decision(ok: bool) -> dict:
    """Decide the send_hard_gate decision.

    Grounded in the esign_field_placement_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"send_hard_gate": bool, "reason": str}``.
    """
    if ok:
        return {"send_hard_gate": True, "reason": "Save as draft by default and treat send as an explicit, bound, expiring approval"}
    return {"send_hard_gate": False, "reason": "the send_hard_gate idiom is not satisfied"}
def esign_field_placement_patterns_anti_unverified_origin_decision(clean: bool) -> dict:
    """Decide the esign_field_placement_patterns anti-unverified_origin decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Performing reads or mutations without validating the trusted browser origin and identity"}
    return {"clean": False, "reason": "anti-pattern present: Performing reads or mutations without validating the trusted browser origin and identity"}
def esign_field_placement_patterns_anti_degenerate_calibration_decision(clean: bool) -> dict:
    """Decide the esign_field_placement_patterns anti-degenerate_calibration decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Calibrating coordinates from a degenerate or single-point reference"}
    return {"clean": False, "reason": "anti-pattern present: Calibrating coordinates from a degenerate or single-point reference"}
def esign_field_placement_patterns_anti_drag_positioning_decision(clean: bool) -> dict:
    """Decide the esign_field_placement_patterns anti-drag_positioning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Positioning fields by drag instead of numeric Location panel inputs"}
    return {"clean": False, "reason": "anti-pattern present: Positioning fields by drag instead of numeric Location panel inputs"}
def esign_field_placement_patterns_anti_field_wrong_owner_decision(clean: bool) -> dict:
    """Decide the esign_field_placement_patterns anti-field_wrong_owner decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Placing a field while the wrong recipient is selected, misassigning ownership"}
    return {"clean": False, "reason": "anti-pattern present: Placing a field while the wrong recipient is selected, misassigning ownership"}
def esign_field_placement_patterns_anti_evidence_missing_decision(clean: bool) -> dict:
    """Decide the esign_field_placement_patterns anti-evidence_missing decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Making a send decision without an operator-reviewed screenshot"}
    return {"clean": False, "reason": "anti-pattern present: Making a send decision without an operator-reviewed screenshot"}
def esign_field_placement_patterns_anti_draft_skipped_decision(clean: bool) -> dict:
    """Decide the esign_field_placement_patterns anti-draft_skipped decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Sending an envelope without the save-as-draft default and explicit operator approval"}
    return {"clean": False, "reason": "anti-pattern present: Sending an envelope without the save-as-draft default and explicit operator approval"}


@dataclass(frozen=True)
class EsignFieldPlacementReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_esign_field_placement_code(code: str) -> EsignFieldPlacementReview:
    area = classify_pattern_area(code)
    return EsignFieldPlacementReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: EsignFieldPlacementReview) -> str:
    lines = [
        "# Esign Field Placement Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
