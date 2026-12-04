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
"openclaw_persona_forge_patterns_mode_selection_decision", "openclaw_persona_forge_patterns_identity_tension_decision", "openclaw_persona_forge_patterns_boundary_rules_decision", "openclaw_persona_forge_patterns_naming_decision", "openclaw_persona_forge_patterns_avatar_prompt_decision", "openclaw_persona_forge_patterns_output_files_decision", "openclaw_persona_forge_patterns_anti_tool_lobster_persona_decision", "openclaw_persona_forge_patterns_anti_generic_boundary_rules_decision", "openclaw_persona_forge_patterns_anti_perfect_character_decision", "openclaw_persona_forge_patterns_anti_single_name_choice_decision", "openclaw_persona_forge_patterns_anti_no_identity_tension_decision", "openclaw_persona_forge_patterns_anti_ungrounded_avatar_decision", ]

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


def openclaw_persona_forge_patterns_mode_selection_decision(ok: bool) -> dict:
    """Decide the mode_selection decision.

    Grounded in the openclaw_persona_forge_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"mode_selection": bool, "reason": str}``.
    """
    if ok:
        return {"mode_selection": True, "reason": "Pick the mode from the user's words before forging anything"}
    return {"mode_selection": False, "reason": "the mode_selection idiom is not satisfied"}
def openclaw_persona_forge_patterns_identity_tension_decision(ok: bool) -> dict:
    """Decide the identity_tension decision.

    Grounded in the openclaw_persona_forge_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"identity_tension": bool, "reason": str}``.
    """
    if ok:
        return {"identity_tension": True, "reason": "Forge identity tension from past identity, situation, and contradiction"}
    return {"identity_tension": False, "reason": "the identity_tension idiom is not satisfied"}
def openclaw_persona_forge_patterns_boundary_rules_decision(ok: bool) -> dict:
    """Decide the boundary_rules decision.

    Grounded in the openclaw_persona_forge_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"boundary_rules": bool, "reason": str}``.
    """
    if ok:
        return {"boundary_rules": True, "reason": "State bottom-line rules in the character's own language, not generic clauses"}
    return {"boundary_rules": False, "reason": "the boundary_rules idiom is not satisfied"}
def openclaw_persona_forge_patterns_naming_decision(ok: bool) -> dict:
    """Decide the naming decision.

    Grounded in the openclaw_persona_forge_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"naming": bool, "reason": str}``.
    """
    if ok:
        return {"naming": True, "reason": "Offer three name candidates with strategy types and rationale"}
    return {"naming": False, "reason": "the naming idiom is not satisfied"}
def openclaw_persona_forge_patterns_avatar_prompt_decision(ok: bool) -> dict:
    """Decide the avatar_prompt decision.

    Grounded in the openclaw_persona_forge_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"avatar_prompt": bool, "reason": str}``.
    """
    if ok:
        return {"avatar_prompt": True, "reason": "Fill the style base with seven personalized variables for the avatar prompt"}
    return {"avatar_prompt": False, "reason": "the avatar_prompt idiom is not satisfied"}
def openclaw_persona_forge_patterns_output_files_decision(ok: bool) -> dict:
    """Decide the output_files decision.

    Grounded in the openclaw_persona_forge_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"output_files": bool, "reason": str}``.
    """
    if ok:
        return {"output_files": True, "reason": "Land the complete plan in SOUL.md and IDENTITY.md after user confirmation"}
    return {"output_files": False, "reason": "the output_files idiom is not satisfied"}
def openclaw_persona_forge_patterns_anti_tool_lobster_persona_decision(clean: bool) -> dict:
    """Decide the openclaw_persona_forge_patterns anti-tool_lobster_persona decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A persona is forged as a tool-only lobster without a soul"}
    return {"clean": False, "reason": "anti-pattern present: A persona is forged as a tool-only lobster without a soul"}
def openclaw_persona_forge_patterns_anti_generic_boundary_rules_decision(clean: bool) -> dict:
    """Decide the openclaw_persona_forge_patterns anti-generic_boundary_rules decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Boundary rules are generic clauses instead of the character's voice"}
    return {"clean": False, "reason": "anti-pattern present: Boundary rules are generic clauses instead of the character's voice"}
def openclaw_persona_forge_patterns_anti_perfect_character_decision(clean: bool) -> dict:
    """Decide the openclaw_persona_forge_patterns anti-perfect_character decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: A character is created without a flaw or limitation"}
    return {"clean": False, "reason": "anti-pattern present: A character is created without a flaw or limitation"}
def openclaw_persona_forge_patterns_anti_single_name_choice_decision(clean: bool) -> dict:
    """Decide the openclaw_persona_forge_patterns anti-single_name_choice decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only one name is offered instead of three candidates"}
    return {"clean": False, "reason": "anti-pattern present: Only one name is offered instead of three candidates"}
def openclaw_persona_forge_patterns_anti_no_identity_tension_decision(clean: bool) -> dict:
    """Decide the openclaw_persona_forge_patterns anti-no_identity_tension decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Identity tension is missing from the forged persona"}
    return {"clean": False, "reason": "anti-pattern present: Identity tension is missing from the forged persona"}
def openclaw_persona_forge_patterns_anti_ungrounded_avatar_decision(clean: bool) -> dict:
    """Decide the openclaw_persona_forge_patterns anti-ungrounded_avatar decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: The avatar prompt lacks the style base and personalized variables"}
    return {"clean": False, "reason": "anti-pattern present: The avatar prompt lacks the style base and personalized variables"}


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
