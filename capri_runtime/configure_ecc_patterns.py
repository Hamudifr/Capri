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
]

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
