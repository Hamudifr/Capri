"""Skill Host Compat patterns core (S535).

Deterministic, stdlib-only model of ECC's `skill-host-compat` skill:
making skills compatible across AI hosts (Claude Code, Codex, Cursor,
and other skill-capable agents) by validating frontmatter, frontmatter
field semantics, and host-specific rules before deployment. The
adoptable deterministic core is the **classification, idiom
selection, anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> compat area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (no frontmatter check, missing name, missing
  description, bad field types, unsupported fields, no host rules,
  copy without validation, stale host matrix),
* ``SkillHostCompatReview`` / ``review_skill_host_compat_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_FM", "AREA_FIELDS", "AREA_TYPES", "AREA_RULES", "AREA_VALIDATE", "AREA_MATRIX",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "SkillHostCompatReview", "review_skill_host_compat_code", "format_review",
]

AREA_FM = "frontmatter"
AREA_FIELDS = "field_semantics"
AREA_TYPES = "field_types"
AREA_RULES = "host_rules"
AREA_VALIDATE = "validation_gate"
AREA_MATRIX = "host_matrix"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FM: "Frontmatter: every skill has valid YAML frontmatter before deployment",
    AREA_FIELDS: "Field semantics: name and description follow the host's contract",
    AREA_TYPES: "Field types: name is a string; description is a string",
    AREA_RULES: "Host rules: each host's specific requirements checked before use",
    AREA_VALIDATE: "Validation gate: a lint step runs before the skill is used",
    AREA_MATRIX: "Host matrix: compatibility state tracked per host",
}

IDIOMS: Dict[str, str] = {
    AREA_FM: "Validate YAML frontmatter on every skill before deployment",
    AREA_FIELDS: "Match the host's name and description contract",
    AREA_TYPES: "Enforce string types for name and description fields",
    AREA_RULES: "Check each host's specific rules before use",
    AREA_VALIDATE: "Run a frontmatter lint gate before the skill is used",
    AREA_MATRIX: "Track compatibility state per host",
}


def _no_fm_check(code: str) -> bool:
    return bool(re.search(r"(?i)(skill|frontmatter)", code)) and bool(
        re.search(r"(?i)(no.*frontmatter.*check|skip.*frontmatter|frontmatter.*omitted)", code)
    ) and not bool(re.search(r"(?i)(frontmatter.*check.*passed|valid.*frontmatter.*present|frontmatter.*validated)", code))


def _missing_name(code: str) -> bool:
    return bool(re.search(r"(?i)(frontmatter|skill)", code)) and bool(
        re.search(r"(?i)(missing.*name|no.*name.*field|name.*omitted)", code)
    ) and not bool(re.search(r"(?i)(name.*field.*present|name.*required)", code))


def _missing_description(code: str) -> bool:
    return bool(re.search(r"(?i)(frontmatter|skill)", code)) and bool(
        re.search(r"(?i)(missing.*description|no.*description.*field|description.*omitted)", code)
    ) and not bool(re.search(r"(?i)(description.*field.*present|description.*required)", code))


def _bad_field_types(code: str) -> bool:
    return bool(re.search(r"(?i)(field|type)", code)) and bool(
        re.search(r"(?i)(bad.*field.*type|wrong.*field.*type|field.*type.*ignored)", code)
    ) and not bool(re.search(r"(?i)(field.*type.*enforced|string.*type)", code))


def _unsupported_fields(code: str) -> bool:
    return bool(re.search(r"(?i)(field|frontmatter)", code)) and bool(
        re.search(r"(?i)(unsupported.*field|host.*unsupported.*field|extra.*field.*unhandled)", code)
    ) and not bool(re.search(r"(?i)(host.*rule.*check|strip.*unsupported)", code))


def _no_host_rules(code: str) -> bool:
    return bool(re.search(r"(?i)(host|rule)", code)) and bool(
        re.search(r"(?i)(no.*host.*rule|skip.*host.*rule|host.*rule.*omitted)", code)
    ) and not bool(re.search(r"(?i)(host.*rule.*check|host.*rule.*applied)", code))


def _copy_without_validation(code: str) -> bool:
    return bool(re.search(r"(?i)(copy|deploy)", code)) and bool(
        re.search(r"(?i)(copy.*without.*validation|deploy.*without.*lint|copy.*unvalidated)", code)
    ) and not bool(re.search(r"(?i)(lint.*before.*deploy|validate.*before.*copy)", code))


def _stale_host_matrix(code: str) -> bool:
    return bool(re.search(r"(?i)(host.*matrix|compatibility)", code)) and bool(
        re.search(r"(?i)(stale.*host.*matrix|host.*matrix.*outdated|no.*matrix.*update)", code)
    ) and not bool(re.search(r"(?i)(matrix.*updated|matrix.*current)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "no_fm_check": "Deploying a skill with no frontmatter validation",
    "missing_name": "Frontmatter without a name field",
    "missing_description": "Frontmatter without a description field",
    "bad_field_types": "Field types that do not match the host contract",
    "unsupported_fields": "Unsupported frontmatter fields without host-rule handling",
    "no_host_rules": "Ignoring host-specific rules",
    "copy_without_validation": "Copying or deploying a skill without linting first",
    "stale_host_matrix": "A stale host compatibility matrix",
}
_ANTI_CHECKS = {
    "no_fm_check": _no_fm_check,
    "missing_name": _missing_name,
    "missing_description": _missing_description,
    "bad_field_types": _bad_field_types,
    "unsupported_fields": _unsupported_fields,
    "no_host_rules": _no_host_rules,
    "copy_without_validation": _copy_without_validation,
    "stale_host_matrix": _stale_host_matrix,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_FM: ("frontmatter", "yaml frontmatter", "valid frontmatter"),
        AREA_FIELDS: ("field semantics", "name", "description", "contract"),
        AREA_TYPES: ("field types", "field type", "string type"),
        AREA_RULES: ("host rules", "host specific", "host's requirements"),
        AREA_VALIDATE: ("validation gate", "lint", "validation"),
        AREA_MATRIX: ("host matrix", "compatibility", "per host"),
    }
    for area in (AREA_FM, AREA_FIELDS, AREA_TYPES, AREA_RULES, AREA_VALIDATE, AREA_MATRIX):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_FM


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FM])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class SkillHostCompatReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_skill_host_compat_code(code: str) -> SkillHostCompatReview:
    area = classify_pattern_area(code)
    return SkillHostCompatReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: SkillHostCompatReview) -> str:
    lines = ["# Skill Host Compat Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
