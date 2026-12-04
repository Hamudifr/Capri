"""Configure ECC patterns core (S536).

Deterministic, stdlib-only model of ECC's `configure-ecc` skill: the
configured-harness-routed setup wizard — detecting which harness the
user is in and choosing the correct setup path for Claude Code,
Codex, or Kimi. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> setup area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (skip detection, wrong harness path, manual config
  without wizard, unverified setup, no post-setup verification,
  mixed-harness config, force Claude path, skip user confirmation),
* ``ConfigureEccReview`` / ``review_configure_ecc_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_DETECT", "AREA_ROUTING", "AREA_PATH", "AREA_VERIFY", "AREA_CONFIRM", "AREA_HARNESS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ConfigureEccReview", "review_configure_ecc_code", "format_review",
"configure_ecc_patterns_harness_detection_decision", "configure_ecc_patterns_routing_decision", "configure_ecc_patterns_setup_path_decision", "configure_ecc_patterns_verification_decision", "configure_ecc_patterns_confirmation_decision", "configure_ecc_patterns_harness_support_decision", "configure_ecc_patterns_anti_skip_detection_decision", "configure_ecc_patterns_anti_wrong_harness_path_decision", "configure_ecc_patterns_anti_manual_without_wizard_decision", "configure_ecc_patterns_anti_unverified_setup_decision", "configure_ecc_patterns_anti_no_post_verification_decision", "configure_ecc_patterns_anti_mixed_harness_config_decision", "configure_ecc_patterns_anti_force_claude_path_decision", "configure_ecc_patterns_anti_skip_user_confirmation_decision", ]

AREA_DETECT = "harness_detection"
AREA_ROUTING = "routing"
AREA_PATH = "setup_path"
AREA_VERIFY = "verification"
AREA_CONFIRM = "confirmation"
AREA_HARNESS = "harness_support"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DETECT: "Harness detection: identify the active harness before any setup step",
    AREA_ROUTING: "Routing: route to the correct setup path per harness",
    AREA_PATH: "Setup path: Claude Code, Codex, or Kimi path applied end to end",
    AREA_VERIFY: "Verification: verify the installed setup after configuration",
    AREA_CONFIRM: "Confirmation: confirm each non-trivial setup action with the user",
    AREA_HARNESS: "Harness support: every supported harness has a defined setup path",
}

IDIOMS: Dict[str, str] = {
    AREA_DETECT: "Detect the active harness before any setup step",
    AREA_ROUTING: "Route to the correct setup path per harness",
    AREA_PATH: "Apply the harness-specific setup path end to end",
    AREA_VERIFY: "Verify the installed setup after configuration",
    AREA_CONFIRM: "Confirm each non-trivial setup action with the user",
    AREA_HARNESS: "Ensure every supported harness has a defined setup path",
}


def _skip_detection(code: str) -> bool:
    return bool(re.search(r"(?i)(harness|setup)", code)) and bool(
        re.search(r"(?i)(skip.*detect|no.*harness.*detect|detect.*omitted)", code)
    ) and not bool(re.search(r"(?i)(harness.*detected|detect.*the.*harness.*first|harness.*identified)", code))


def _wrong_harness_path(code: str) -> bool:
    return bool(re.search(r"(?i)(harness|setup|path)", code)) and bool(
        re.search(r"(?i)(wrong.*harness.*path|misroute.*harness|harness.*path.*wrong)", code)
    ) and not bool(re.search(r"(?i)(correct.*path|route.*correct)", code))


def _manual_without_wizard(code: str) -> bool:
    return bool(re.search(r"(?i)(configure|setup)", code)) and bool(
        re.search(r"(?i)(manual.*config.*without.*wizard|no.*wizard.*used)", code)
    ) and not bool(re.search(r"(?i)(wizard.*routed|use.*wizard)", code))


def _unverified_setup(code: str) -> bool:
    return bool(re.search(r"(?i)(setup|config)", code)) and bool(
        re.search(r"(?i)(unverified.*setup|no.*verification.*after|skip.*verification)", code)
    ) and not bool(re.search(r"(?i)(verify.*setup|post.?setup.*verif)", code))


def _no_post_verification(code: str) -> bool:
    return bool(re.search(r"(?i)(verif|check)", code)) and bool(
        re.search(r"(?i)(no.*post.?setup.*verif|post.?setup.*check.*omitted)", code)
    ) and not bool(re.search(r"(?i)(post.?setup.*verif.*performed|verify.*after.*setup|post.?setup.*verif.*done)", code))


def _mixed_harness_config(code: str) -> bool:
    return bool(re.search(r"(?i)(harness|config)", code)) and bool(
        re.search(r"(?i)(mixed.*harness.*config|harness.*mix.*config)", code)
    ) and not bool(re.search(r"(?i)(single.*harness|harness.*consistent)", code))


def _force_claude_path(code: str) -> bool:
    return bool(re.search(r"(?i)(claude|codex|kimi)", code)) and bool(
        re.search(r"(?i)(force.*claude.*path|claude.*path.*regardless|ignore.*harness.*claude)", code)
    ) and not bool(re.search(r"(?i)(harness.*detected|per.*harness)", code))


def _skip_user_confirmation(code: str) -> bool:
    return bool(re.search(r"(?i)(setup|confirm|action)", code)) and bool(
        re.search(r"(?i)(skip.*user.*confirm|no.*user.*confirm|without.*confirm)", code)
    ) and not bool(re.search(r"(?i)(confirm.*with.*user|user.*confirmed)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "skip_detection": "Setting up without detecting the active harness",
    "wrong_harness_path": "Routing to the wrong harness setup path",
    "manual_without_wizard": "Manual configuration without the wizard",
    "unverified_setup": "Setting up without verifying the result",
    "no_post_verification": "Missing post-setup verification",
    "mixed_harness_config": "Mixed-harness configuration",
    "force_claude_path": "Forcing the Claude path regardless of the detected harness",
    "skip_user_confirmation": "Skipping user confirmation for non-trivial setup actions",
}
_ANTI_CHECKS = {
    "skip_detection": _skip_detection,
    "wrong_harness_path": _wrong_harness_path,
    "manual_without_wizard": _manual_without_wizard,
    "unverified_setup": _unverified_setup,
    "no_post_verification": _no_post_verification,
    "mixed_harness_config": _mixed_harness_config,
    "force_claude_path": _force_claude_path,
    "skip_user_confirmation": _skip_user_confirmation,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_DETECT: ("harness detection", "detect the active harness", "detection"),
        AREA_ROUTING: ("routing", "route to", "correct setup path"),
        AREA_PATH: ("setup path", "claude code", "codex", "kimi", "path"),
        AREA_VERIFY: ("verification", "verify the installed", "verified"),
        AREA_CONFIRM: ("confirmation", "confirm", "confirm each"),
        AREA_HARNESS: ("harness support", "supported harness", "harness"),
    }
    for area in (AREA_DETECT, AREA_ROUTING, AREA_PATH, AREA_VERIFY, AREA_CONFIRM, AREA_HARNESS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_DETECT


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DETECT])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def configure_ecc_patterns_harness_detection_decision(ok: bool) -> dict:
    """Decide the harness_detection decision.

    Grounded in the configure_ecc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"harness_detection": bool, "reason": str}``.
    """
    if ok:
        return {"harness_detection": True, "reason": "Detect the active harness before any setup step"}
    return {"harness_detection": False, "reason": "the harness_detection idiom is not satisfied"}
def configure_ecc_patterns_routing_decision(ok: bool) -> dict:
    """Decide the routing decision.

    Grounded in the configure_ecc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"routing": bool, "reason": str}``.
    """
    if ok:
        return {"routing": True, "reason": "Route to the correct setup path per harness"}
    return {"routing": False, "reason": "the routing idiom is not satisfied"}
def configure_ecc_patterns_setup_path_decision(ok: bool) -> dict:
    """Decide the setup_path decision.

    Grounded in the configure_ecc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"setup_path": bool, "reason": str}``.
    """
    if ok:
        return {"setup_path": True, "reason": "Apply the harness-specific setup path end to end"}
    return {"setup_path": False, "reason": "the setup_path idiom is not satisfied"}
def configure_ecc_patterns_verification_decision(ok: bool) -> dict:
    """Decide the verification decision.

    Grounded in the configure_ecc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"verification": bool, "reason": str}``.
    """
    if ok:
        return {"verification": True, "reason": "Verify the installed setup after configuration"}
    return {"verification": False, "reason": "the verification idiom is not satisfied"}
def configure_ecc_patterns_confirmation_decision(ok: bool) -> dict:
    """Decide the confirmation decision.

    Grounded in the configure_ecc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"confirmation": bool, "reason": str}``.
    """
    if ok:
        return {"confirmation": True, "reason": "Confirm each non-trivial setup action with the user"}
    return {"confirmation": False, "reason": "the confirmation idiom is not satisfied"}
def configure_ecc_patterns_harness_support_decision(ok: bool) -> dict:
    """Decide the harness_support decision.

    Grounded in the configure_ecc_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"harness_support": bool, "reason": str}``.
    """
    if ok:
        return {"harness_support": True, "reason": "Ensure every supported harness has a defined setup path"}
    return {"harness_support": False, "reason": "the harness_support idiom is not satisfied"}
def configure_ecc_patterns_anti_skip_detection_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-skip_detection decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Setting up without detecting the active harness"}
    return {"clean": False, "reason": "anti-pattern present: Setting up without detecting the active harness"}
def configure_ecc_patterns_anti_wrong_harness_path_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-wrong_harness_path decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Routing to the wrong harness setup path"}
    return {"clean": False, "reason": "anti-pattern present: Routing to the wrong harness setup path"}
def configure_ecc_patterns_anti_manual_without_wizard_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-manual_without_wizard decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Manual configuration without the wizard"}
    return {"clean": False, "reason": "anti-pattern present: Manual configuration without the wizard"}
def configure_ecc_patterns_anti_unverified_setup_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-unverified_setup decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Setting up without verifying the result"}
    return {"clean": False, "reason": "anti-pattern present: Setting up without verifying the result"}
def configure_ecc_patterns_anti_no_post_verification_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-no_post_verification decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Missing post-setup verification"}
    return {"clean": False, "reason": "anti-pattern present: Missing post-setup verification"}
def configure_ecc_patterns_anti_mixed_harness_config_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-mixed_harness_config decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Mixed-harness configuration"}
    return {"clean": False, "reason": "anti-pattern present: Mixed-harness configuration"}
def configure_ecc_patterns_anti_force_claude_path_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-force_claude_path decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Forcing the Claude path regardless of the detected harness"}
    return {"clean": False, "reason": "anti-pattern present: Forcing the Claude path regardless of the detected harness"}
def configure_ecc_patterns_anti_skip_user_confirmation_decision(clean: bool) -> dict:
    """Decide the configure_ecc_patterns anti-skip_user_confirmation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping user confirmation for non-trivial setup actions"}
    return {"clean": False, "reason": "anti-pattern present: Skipping user confirmation for non-trivial setup actions"}


@dataclass(frozen=True)
class ConfigureEccReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_configure_ecc_code(code: str) -> ConfigureEccReview:
    area = classify_pattern_area(code)
    return ConfigureEccReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ConfigureEccReview) -> str:
    lines = ["# Configure ECC Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
