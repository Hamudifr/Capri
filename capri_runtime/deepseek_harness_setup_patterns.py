"""Deepseek harness setup patterns core (S582).

Deterministic, stdlib-only model of ECC's `deepseek-harness-setup`
skill: installing and operating ECC on the DeepSeek Harness (DSH) —
native skill roots, the dsh-hooks-claude-code bridge for command hooks,
bare-insert patch mounting, generator usage, event-support limits, and
the update workflow. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> setup area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (manual conversion, hook bypass, silent drop accepted,
  stale hook path, stale link, wrong root priority);
* ``DeepseekHarnessSetupReview`` / ``review_deepseek_harness_setup_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SKILLS", "AREA_HOOKS", "AREA_MOUNT", "AREA_VALIDATION",
    "AREA_UPDATE", "AREA_LIMITS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DeepseekHarnessSetupReview", "review_deepseek_harness_setup_code",
    "format_review",
]

AREA_SKILLS = "skill_install"
AREA_HOOKS = "hook_bridge"
AREA_MOUNT = "patch_mount"
AREA_VALIDATION = "validation"
AREA_UPDATE = "updating"
AREA_LIMITS = "surface_limits"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SKILLS: "Skill install: link ECC skills into native DSH roots with correct root priority",
    AREA_HOOKS: "Hook bridge: generate a DSH-format hooks config from the canonical ECC hooks file",
    AREA_MOUNT: "Patch mount: mount the bridge with a bare insert in the cordis patch file",
    AREA_VALIDATION: "Validation: compose, dump config, and verify the entry id with empty stderr",
    AREA_UPDATE: "Updating: pull updates, regenerate hooks config, and relink skills when paths move",
    AREA_LIMITS: "Surface limits: know which ECC surfaces work on DSH and which do not",
}

IDIOMS: Dict[str, str] = {
    AREA_SKILLS: "Link skills once into the highest-priority native root, never convert them",
    AREA_HOOKS: "Generate hooks only through the first-party bridge from a reviewed ECC checkout",
    AREA_MOUNT: "Use a bare insert entry, never a top-level plain id",
    AREA_VALIDATION: "Compose, dump the config, and confirm the entry id before assuming it works",
    AREA_UPDATE: "Regenerate the hooks config and relink skills whenever the checkout moves",
    AREA_LIMITS: "Check the surface-status table before promising a DSH-supported feature",
}


def _manual_conversion(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|dsh|conversion)", code)) and bool(
        re.search(r"(?i)(convert.*skill.*manually|manual.*skill.*conversion|skills.*converted.*by.*hand)", code)
    ) and not bool(re.search(r"(?i)(skills.*no.*conversion|native.*skill.*discovery)", code))


def _hook_bypass(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|bridge|dsh)", code)) and bool(
        re.search(r"(?i)(hooks.*without.*bridge|hook.*bypass|bridge.*skipped)", code)
    ) and not bool(re.search(r"(?i)(bridge.*used.*for.*hooks|hooks.*wired.*via.*bridge)", code))


def _silent_drop_accept(code: str) -> bool:
    return bool(re.search(r"(?i)(loader|drop|stderr|compose)", code)) and bool(
        re.search(r"(?i)(drop.*accepted.*silently|loader.*drop.*ignored|stderr.*not.*checked)", code)
    ) and not bool(re.search(r"(?i)(stderr.*checked|dump.*verified|entry.*confirmed)", code))


def _stale_hook_path(code: str) -> bool:
    return bool(re.search(r"(?i)(hook|checkout|path|config)", code)) and bool(
        re.search(r"(?i)(stale.*hook.*path|hook.*config.*not.*regenerated|checkout.*moved.*hooks.*stale)", code)
    ) and not bool(re.search(r"(?i)(hooks.*regenerated|path.*re-embedded)", code))


def _stale_link(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|link|update|pull)", code)) and bool(
        re.search(r"(?i)(skill.*link.*stale|link.*not.*relinked|update.*without.*relink)", code)
    ) and not bool(re.search(r"(?i)(skills.*relinked|link.*refreshed)", code))


def _wrong_root_priority(code: str) -> bool:
    return bool(re.search(r"(?i)(root|priority|link|skill)", code)) and bool(
        re.search(r"(?i)(link.*into.*lower.*priority.*root|priority.*root.*ignored|lower.*root.*overrides)", code)
    ) and not bool(re.search(r"(?i)(priority.*respected|higher.*root.*used)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "manual_conversion": "Converting ECC skills manually instead of relying on native DSH skill discovery",
    "hook_bypass": "Wiring command hooks without going through the first-party bridge",
    "silent_drop_accept": "Accepting a loader drop or rejection without checking stderr and the config dump",
    "stale_hook_path": "Keeping a hooks config after the ECC checkout moved without regenerating it",
    "stale_link": "Updating ECC without relinking skills into the native roots",
    "wrong_root_priority": "Linking skills into a lower-priority root, letting it override a higher-priority one",
}

_ANTI_CHECKS = {
    "manual_conversion": _manual_conversion,
    "hook_bypass": _hook_bypass,
    "silent_drop_accept": _silent_drop_accept,
    "stale_hook_path": _stale_hook_path,
    "stale_link": _stale_link,
    "wrong_root_priority": _wrong_root_priority,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SKILLS: ("skill", "link", "root", "~/.dsh"),
        AREA_HOOKS: ("hook", "bridge", "generate-hooks", "hooks-dsh"),
        AREA_MOUNT: ("mount", "insert", "cordis", "patch", "profile"),
        AREA_VALIDATION: ("validate", "dump", "compose", "verify", "stderr"),
        AREA_UPDATE: ("update", "pull", "regenerate", "relink", "checkout"),
        AREA_LIMITS: ("limit", "status", "surface", "unsupported", "not available"),
    }
    for area in (AREA_SKILLS, AREA_HOOKS, AREA_MOUNT,
                 AREA_VALIDATION, AREA_UPDATE, AREA_LIMITS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SKILLS


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SKILLS])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class DeepseekHarnessSetupReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_deepseek_harness_setup_code(code: str) -> DeepseekHarnessSetupReview:
    area = classify_pattern_area(code)
    return DeepseekHarnessSetupReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: DeepseekHarnessSetupReview) -> str:
    lines = [
        "# Deepseek Harness Setup Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
