"""Deterministic pattern rules for the openclaw-persona-forge skill (S626).

Adopts the openclaw-persona-forge ECC skill: forging a complete OpenClaw
lobster persona — identity tension, soul description (SOUL.md),
character-voiced boundary rules, naming, and an avatar prompt.
"""

import re
from dataclasses import dataclass
from typing import Dict, Tuple

__all__ = [
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "AREA_MODE", "AREA_TENSION", "AREA_RULES", "AREA_NAMING",
    "AREA_AVATAR", "AREA_OUTPUT",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "OpenclawPersonaForgeReview", "review_openclaw_persona_forge_code",
    "format_review",
]

AREA_MODE = "mode_selection"
AREA_TENSION = "identity_tension"
AREA_RULES = "boundary_rules"
AREA_NAMING = "naming"
AREA_AVATAR = "avatar_prompt"
AREA_OUTPUT = "output_files"

PATTERN_AREAS: Dict[str, str] = {
    AREA_MODE: "Mode selection: guided, gacha, or polish mode chosen from the user's request",
    AREA_TENSION: "Identity tension: past identity × current situation × inner contradiction in one line",
    AREA_RULES: "Boundary rules: 2-4 bottom-line rules expressed in the character's own voice",
    AREA_NAMING: "Naming: three candidates each with a strategy type and pairing rationale",
    AREA_AVATAR: "Avatar prompt: style base plus seven personalized variables into a full prompt",
    AREA_OUTPUT: "Output files: deliver SOUL.md and IDENTITY.md through the user's confirmation",
}

IDIOMS: Dict[str, str] = {
    AREA_MODE: "Pick the mode from the user's words before forging anything",
    AREA_TENSION: "Forge identity tension from past identity, situation, and contradiction",
    AREA_RULES: "State bottom-line rules in the character's own language, not generic clauses",
    AREA_NAMING: "Offer three name candidates with strategy types and rationale",
    AREA_AVATAR: "Fill the style base with seven personalized variables for the avatar prompt",
    AREA_OUTPUT: "Land the complete plan in SOUL.md and IDENTITY.md after user confirmation",
}


def _tool_lobster_persona(code: str) -> bool:
    return bool(re.search(r"(?i)(persona|soul|character)", code)) and bool(
        re.search(r"(?i)(tool.*lobster|tool.*agent.*persona|persona.*without.*soul|character.*as.*tool.*only)", code)
    ) and not bool(re.search(r"(?i)(soul.*forged|persona.*with.*tension)", code))


def _generic_boundary_rules(code: str) -> bool:
    return bool(re.search(r"(?i)(rule|boundary|bottom.line)", code)) and bool(
        re.search(r"(?i)(generic.*boundary.*rules|rules.*not.*in.*character.*voice|generic.*clauses.*used)", code)
    ) and not bool(re.search(r"(?i)(rules.*in.*character.*voice|character.*voiced.*rules)", code))


def _perfect_character(code: str) -> bool:
    return bool(re.search(r"(?i)(character|persona|flaw)", code)) and bool(
        re.search(r"(?i)(perfect.*character|no.*flaw|flawless.*persona|character.*without.*flaw)", code)
    ) and not bool(re.search(r"(?i)(flaw.*included|defect.*built.*in)", code))


def _single_name_choice(code: str) -> bool:
    return bool(re.search(r"(?i)(name|candidate)", code)) and bool(
        re.search(r"(?i)(single.*name.*offered|one.*name.*only|name.*chosen.*without.*candidates)", code)
    ) and not bool(re.search(r"(?i)(three.*candidates|candidates.*offered)", code))


def _no_identity_tension(code: str) -> bool:
    return bool(re.search(r"(?i)(tension|identity|contradiction)", code)) and bool(
        re.search(r"(?i)(no.*identity.*tension|tension.*missing|contradiction.*skipped)", code)
    ) and not bool(re.search(r"(?i)(tension.*forged|contradiction.*included)", code))


def _ungrounded_avatar(code: str) -> bool:
    return bool(re.search(r"(?i)(avatar|prompt|style)", code)) and bool(
        re.search(r"(?i)(avatar.*prompt.*ungrounded|style.*base.*missing|prompt.*without.*variables)", code)
    ) and not bool(re.search(r"(?i)(style.*base.*used|variables.*filled)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "tool_lobster_persona": "A persona is forged as a tool-only lobster without a soul",
    "generic_boundary_rules": "Boundary rules are generic clauses instead of the character's voice",
    "perfect_character": "A character is created without a flaw or limitation",
    "single_name_choice": "Only one name is offered instead of three candidates",
    "no_identity_tension": "Identity tension is missing from the forged persona",
    "ungrounded_avatar": "The avatar prompt lacks the style base and personalized variables",
}

_ANTI_CHECKS = {
    "tool_lobster_persona": _tool_lobster_persona,
    "generic_boundary_rules": _generic_boundary_rules,
    "perfect_character": _perfect_character,
    "single_name_choice": _single_name_choice,
    "no_identity_tension": _no_identity_tension,
    "ungrounded_avatar": _ungrounded_avatar,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_MODE: ("mode", "gacha", "guided", "polish"),
        AREA_TENSION: ("tension", "identity", "contradiction"),
        AREA_RULES: ("rule", "boundary", "bottom.line"),
        AREA_NAMING: ("name", "naming", "candidate"),
        AREA_AVATAR: ("avatar", "prompt", "style"),
        AREA_OUTPUT: ("output", "soul.md", "identity.md", "file"),
    }
    for area in (AREA_MODE, AREA_TENSION, AREA_RULES, AREA_NAMING,
                 AREA_AVATAR, AREA_OUTPUT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_MODE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_MODE])


def detect_anti_pattern(code: str) -> Tuple[str, ...]:
    return tuple(
        name for name, check in _ANTI_CHECKS.items() if check(code)
    )


@dataclass(frozen=True)
class OpenclawPersonaForgeReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_openclaw_persona_forge_code(code: str) -> OpenclawPersonaForgeReview:
    area = classify_pattern_area(code)
    return OpenclawPersonaForgeReview(
        area=area,
        anti_patterns=detect_anti_pattern(code),
        idiom=select_idiom(area),
    )


def format_review(review: OpenclawPersonaForgeReview) -> str:
    lines = [
        "# OpenClaw Persona Forge Review",
        "",
        f"- area: {review.area}",
        f"- idiom: {review.idiom}",
        f"- anti-patterns: {', '.join(review.anti_patterns) if review.anti_patterns else 'none'}",
    ]
    return "\n".join(lines)
