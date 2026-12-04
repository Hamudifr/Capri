"""Cisco IOS / IOS-XE review patterns core (S386).

Deterministic, stdlib-only model of ECC's `cisco-ios-patterns` skill: review
of IOS / IOS-XE configuration, show commands, wildcard masks, ACL placement,
interface hygiene, and change-window verification. The skill ships a mode
reference, read-only command lists, and anti-patterns; the adoptable
deterministic core is the **classification, idiom (safe-practice) selection,
anti-pattern detection, and review machinery**:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> the IOS review
  area a concern or config snippet belongs to;
* ``IDIOMS`` / ``select_idiom(area)`` -> the recommended safe practice for
  an area;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> detect documented
  anti-patterns (saving before validation, subnet mask used as a wildcard
  mask, ACL applied to the wrong direction, troubleshooting by disabling
  protections, pasting full configs unsanitized);
* ``IOSReview`` / ``review_ios_code(code)`` -> a deterministic review
  combining area classification, detected anti-patterns, and idiom
  recommendations;
* ``format_review(review)`` -> render the review report.

The device interaction is external; classification and detection are fully
deterministic and testable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_MODES", "AREA_READONLY", "AREA_WILDCARDS", "AREA_ACL",
    "AREA_INTERFACE", "AREA_CHANGE_WINDOW",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "IOSReview", "review_ios_code", "format_review",
"cisco_ios_patterns_mode_reference_decision", "cisco_ios_patterns_read_only_collection_decision", "cisco_ios_patterns_wildcard_masks_decision", "cisco_ios_patterns_acl_placement_decision", "cisco_ios_patterns_interface_hygiene_decision", "cisco_ios_patterns_change_window_verification_decision", "cisco_ios_patterns_anti_save_before_validation_decision", "cisco_ios_patterns_anti_subnet_mask_as_wildcard_decision", "cisco_ios_patterns_anti_wrong_acl_direction_decision", "cisco_ios_patterns_anti_disable_acl_troubleshoot_decision", "cisco_ios_patterns_anti_paste_full_config_decision", "cisco_ios_patterns_area_classify_decision", ]

AREA_MODES = "mode_reference"
AREA_READONLY = "read_only_collection"
AREA_WILDCARDS = "wildcard_masks"
AREA_ACL = "acl_placement"
AREA_INTERFACE = "interface_hygiene"
AREA_CHANGE_WINDOW = "change_window_verification"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODES: "enable/config/interface modes, running-config vs startup-config",
    AREA_READONLY: "read-only show commands for evidence collection",
    AREA_WILDCARDS: "wildcard masks vs subnet masks in ACLs and routing",
    AREA_ACL: "ACL placement, direction, permits, hit counters, rollback",
    AREA_INTERFACE: "interface descriptions, switchport mode, native VLAN",
    AREA_CHANGE_WINDOW: "before/after verification before saving config",
}

# Recommended safe practice per area.
IDIOMS: Dict[str, str] = {
    AREA_MODES: "Treat running-config as active memory; validate before copy running-config startup-config",
    AREA_READONLY: "Collect the specific section needed instead of dumping full config; prefer read-only show commands",
    AREA_WILDCARDS: "Review wildcard masks before deployment; a subnet mask as a wildcard matches far more traffic than intended",
    AREA_ACL: "Confirm in/out direction, explicit permits, hit counters from a safe test source, and a rollback path",
    AREA_INTERFACE: "Use clear descriptions, explicit switchport mode, and documented native VLANs",
    AREA_CHANGE_WINDOW: "Re-read state, compare to baseline, and save only after post-change validation passes",
}

# Anti-pattern -> detection predicate over code text.
def _save_before_validation(code: str) -> bool:
    return bool(re.search(r"copy\s+running-config\s+startup-config", code, re.IGNORECASE)) and bool(
        re.search(r"(?m)^\s*(no|copy|configure)\b", code, re.IGNORECASE)
    ) and "show" not in code.lower()


def _subnet_mask_as_wildcard(code: str) -> bool:
    # An ACL/routing line using a 255.x subnet mask in wildcard position.
    return bool(re.search(r"\b\d{1,3}\.\d{1,3}\.255\.\d{1,3}\b", code)) and bool(
        re.search(r"(?i)(access-list|permit|deny|prefix-list|route-map)", code)
    )


def _wrong_acl_direction(code: str) -> bool:
    # An ACL applied with only "out" where management/inbound intent is implied,
    # or a direction keyword attached to an interface that filters the wrong way.
    return bool(re.search(r"(?i)ip\s+access-group\s+\S+\s+out\b", code)) and bool(
        re.search(r"(?i)(management|jump|ssh|telnet|console)", code)
    )


def _disable_acl_troubleshoot(code: str) -> bool:
    return bool(re.search(r"(?i)(no\s+ip\s+access-group|no\s+access-list|disable\s+acl|no\s+route-map)", code))


def _paste_full_config(code: str) -> bool:
    return bool(re.search(r"(?i)(paste|dump|upload|post).{0,20}(full\s+config|running-config|startup-config)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "save_before_validation": "saving configuration before post-change checks pass",
    "subnet_mask_as_wildcard": "subnet mask used where IOS expects a wildcard mask",
    "wrong_acl_direction": "ACL applied to the wrong interface direction",
    "disable_acl_troubleshoot": "troubleshooting by disabling ACLs/route policies/authentication",
    "paste_full_config": "pasting full configs into public tools without sanitizing",
}
_ANTI_CHECKS = {
    "save_before_validation": _save_before_validation,
    "subnet_mask_as_wildcard": _subnet_mask_as_wildcard,
    "wrong_acl_direction": _wrong_acl_direction,
    "disable_acl_troubleshoot": _disable_acl_troubleshoot,
    "paste_full_config": _paste_full_config,
}


def classify_pattern_area(concern: str) -> str:
    """Classify a concern or config snippet into an IOS review area.

    Matches keyword signals; defaults to mode_reference for unrecognized
    input.
    """
    c = concern.strip().lower()
    signals = {
        AREA_MODES: ("mode", "running-config", "startup-config", "configure terminal", "config-if", "enable"),
        AREA_READONLY: ("show", "read-only", "evidence", "collection", "troubleshoot"),
        AREA_WILDCARDS: ("wildcard", "subnet mask", "wildcard mask", "mask"),
        AREA_ACL: ("acl", "access-list", "access-group", "permit", "deny", "hit counter", "direction"),
        AREA_INTERFACE: ("interface", "switchport", "description", "native vlan", "trunk"),
        AREA_CHANGE_WINDOW: ("change window", "change-window", "before/after", "baseline", "save", "copy running-config"),
    }
    for area in (AREA_MODES, AREA_READONLY, AREA_WILDCARDS, AREA_ACL,
                 AREA_INTERFACE, AREA_CHANGE_WINDOW):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODES


def select_idiom(area: str) -> str:
    """Return the recommended safe practice for a review area."""
    return IDIOMS.get(area, IDIOMS[AREA_MODES])


def detect_anti_pattern(code: str) -> List[str]:
    """Detect documented IOS anti-patterns in config/command text."""
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def cisco_ios_patterns_mode_reference_decision(ok: bool) -> dict:
    """Decide the mode_reference decision.

    Grounded in the cisco_ios_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mode_reference": bool, "reason": str}``.
    """
    if ok:
        return {"mode_reference": True, "reason": "Treat running-config as active memory; validate before copy running-config startup-config"}
    return {"mode_reference": False, "reason": "the mode_reference idiom is not satisfied"}
def cisco_ios_patterns_read_only_collection_decision(ok: bool) -> dict:
    """Decide the read_only_collection decision.

    Grounded in the cisco_ios_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"read_only_collection": bool, "reason": str}``.
    """
    if ok:
        return {"read_only_collection": True, "reason": "Collect the specific section needed instead of dumping full config; prefer read-only show commands"}
    return {"read_only_collection": False, "reason": "the read_only_collection idiom is not satisfied"}
def cisco_ios_patterns_wildcard_masks_decision(ok: bool) -> dict:
    """Decide the wildcard_masks decision.

    Grounded in the cisco_ios_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"wildcard_masks": bool, "reason": str}``.
    """
    if ok:
        return {"wildcard_masks": True, "reason": "Review wildcard masks before deployment; a subnet mask as a wildcard matches far more traffic than intended"}
    return {"wildcard_masks": False, "reason": "the wildcard_masks idiom is not satisfied"}
def cisco_ios_patterns_acl_placement_decision(ok: bool) -> dict:
    """Decide the acl_placement decision.

    Grounded in the cisco_ios_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"acl_placement": bool, "reason": str}``.
    """
    if ok:
        return {"acl_placement": True, "reason": "Confirm in/out direction, explicit permits, hit counters from a safe test source, and a rollback path"}
    return {"acl_placement": False, "reason": "the acl_placement idiom is not satisfied"}
def cisco_ios_patterns_interface_hygiene_decision(ok: bool) -> dict:
    """Decide the interface_hygiene decision.

    Grounded in the cisco_ios_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"interface_hygiene": bool, "reason": str}``.
    """
    if ok:
        return {"interface_hygiene": True, "reason": "Use clear descriptions, explicit switchport mode, and documented native VLANs"}
    return {"interface_hygiene": False, "reason": "the interface_hygiene idiom is not satisfied"}
def cisco_ios_patterns_change_window_verification_decision(ok: bool) -> dict:
    """Decide the change_window_verification decision.

    Grounded in the cisco_ios_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"change_window_verification": bool, "reason": str}``.
    """
    if ok:
        return {"change_window_verification": True, "reason": "Re-read state, compare to baseline, and save only after post-change validation passes"}
    return {"change_window_verification": False, "reason": "the change_window_verification idiom is not satisfied"}
def cisco_ios_patterns_anti_save_before_validation_decision(clean: bool) -> dict:
    """Decide the cisco_ios_patterns anti-save_before_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: saving configuration before post-change checks pass"}
    return {"clean": False, "reason": "anti-pattern present: saving configuration before post-change checks pass"}
def cisco_ios_patterns_anti_subnet_mask_as_wildcard_decision(clean: bool) -> dict:
    """Decide the cisco_ios_patterns anti-subnet_mask_as_wildcard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: subnet mask used where IOS expects a wildcard mask"}
    return {"clean": False, "reason": "anti-pattern present: subnet mask used where IOS expects a wildcard mask"}
def cisco_ios_patterns_anti_wrong_acl_direction_decision(clean: bool) -> dict:
    """Decide the cisco_ios_patterns anti-wrong_acl_direction decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: ACL applied to the wrong interface direction"}
    return {"clean": False, "reason": "anti-pattern present: ACL applied to the wrong interface direction"}
def cisco_ios_patterns_anti_disable_acl_troubleshoot_decision(clean: bool) -> dict:
    """Decide the cisco_ios_patterns anti-disable_acl_troubleshoot decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: troubleshooting by disabling ACLs/route policies/authentication"}
    return {"clean": False, "reason": "anti-pattern present: troubleshooting by disabling ACLs/route policies/authentication"}
def cisco_ios_patterns_anti_paste_full_config_decision(clean: bool) -> dict:
    """Decide the cisco_ios_patterns anti-paste_full_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: pasting full configs into public tools without sanitizing"}
    return {"clean": False, "reason": "anti-pattern present: pasting full configs into public tools without sanitizing"}
def cisco_ios_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the cisco_ios_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}


@dataclass(frozen=True)
class IOSReview:
    """A deterministic IOS config/command review."""

    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_ios_code(code: str) -> IOSReview:
    """Review IOS config/commands: classify the area, detect anti-patterns,
    recommend a safe practice."""
    area = classify_pattern_area(code)
    return IOSReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: IOSReview) -> str:
    """Render the IOS review report."""
    lines = ["# Cisco IOS Pattern Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    if review.anti_patterns:
        lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}")
    else:
        lines.append("- anti-patterns: none")
    return "\n".join(lines) + "\n"
