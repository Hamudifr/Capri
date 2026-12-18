"""Context and Decisions patterns core (S489).

Deterministic, stdlib-only model of ECC's `context-and-decisions`
skill: governing stable domain context with a narrowly scoped
CONTEXT.md when needed, and routing hard-to-reverse decisions to
ECC's existing architecture-decision-records skill. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> context area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (empty context, impl in context, second ADR system,
  guessed interpretation, synonym collision, scope creep, no ADR handoff);
* ``ContextAndDecisionsReview`` /
  ``review_context_and_decisions_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GLOSSARY", "AREA_REFINE", "AREA_ADR", "AREA_EVIDENCE", "AREA_SCOPE",
    "AREA_CONFIRM", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ContextAndDecisionsReview", "review_context_and_decisions_code",
    "format_review",
"context_and_decisions_patterns_domain_glossary_decision", "context_and_decisions_patterns_refine_language_decision", "context_and_decisions_patterns_adr_handoff_decision", "context_and_decisions_patterns_evidence_check_decision", "context_and_decisions_patterns_scope_boundary_decision", "context_and_decisions_patterns_confirmation_gate_decision", "context_and_decisions_patterns_anti_empty_context_decision", "context_and_decisions_patterns_anti_impl_in_context_decision", "context_and_decisions_patterns_anti_second_adr_system_decision", "context_and_decisions_patterns_anti_guessed_interpretation_decision", "context_and_decisions_patterns_anti_synonym_collision_decision", "context_and_decisions_patterns_anti_scope_creep_decision", "context_and_decisions_patterns_anti_no_adr_handoff_decision", ]

AREA_GLOSSARY = "domain_glossary"
AREA_REFINE = "refine_language"
AREA_ADR = "adr_handoff"
AREA_EVIDENCE = "evidence_check"
AREA_SCOPE = "scope_boundary"
AREA_CONFIRM = "confirmation_gate"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GLOSSARY: "Domain glossary: terms, definitions, concept relationships",
    AREA_REFINE: "Refine language during the conversation; challenge contradictions",
    AREA_ADR: "Route hard-to-reverse decisions to architecture-decision-records",
    AREA_EVIDENCE: "Check claims against code, contracts, and existing records",
    AREA_SCOPE: "Keep schedules/tasks out of CONTEXT.md; separate domain from arch",
    AREA_CONFIRM: "Mark unconfirmed interpretations as needs confirmation",
}

IDIOMS: Dict[str, str] = {
    AREA_GLOSSARY: "Reuse the mapped glossary; create CONTEXT.md only when approved and needed",
    AREA_REFINE: "Challenge contradictions and probe scenarios with concrete edge cases",
    AREA_ADR: "Hand durable tradeoffs to architecture-decision-records; link, don't copy",
    AREA_EVIDENCE: "Cross-check claims against code and contracts before recording",
    AREA_SCOPE: "Keep domain language separate from implementation, tasks, and decisions",
    AREA_CONFIRM: "Mark unconfirmed interpretations explicitly; never guess",
}


def _empty_context(code: str) -> bool:
    return bool(re.search(r"(?i)(context|glossary|term)", code)) and bool(
        re.search(r"(?i)(create|empty|shell|placeholder|for.?completeness)", code)
    ) and not bool(re.search(r"(?i)(resolved|evidence|term.*defin)", code))


def _impl_in_context(code: str) -> bool:
    return bool(re.search(r"(?i)(context|glossary|context\.md)", code)) and bool(
        re.search(r"(?i)(implementation|requirement|schedule|task|state)", code)
    ) and not bool(re.search(r"(?i)(domain|language|term|separate)", code))


def _second_adr_system(code: str) -> bool:
    return bool(re.search(r"(?i)(adr|decision)", code)) and bool(
        re.search(r"(?i)(second|parallel|new.*system|duplicate)", code)
    ) and not bool(re.search(r"(?i)(existing|reuse|architecture.?decision.?records)", code))


def _guessed_interpretation(code: str) -> bool:
    return bool(re.search(r"(?i)(interpret|meaning|term|ambigu)", code)) and bool(
        re.search(r"(?i)(guess|assume|treat.*as.*fact|define.*as)", code)
    ) and not bool(re.search(r"(?i)(confirm|needs.?confirmation|owner|evidence)", code))


def _synonym_collision(code: str) -> bool:
    return bool(re.search(r"(?i)(synonym|same.?concept|rename)", code)) and bool(
        re.search(r"(?i)(distinct|separate|different.?concept)", code)
    ) and not bool(re.search(r"(?i)(distinguish|separate|precise.?term)", code))


def _scope_creep(code: str) -> bool:
    return bool(re.search(r"(?i)(context|glossary)", code)) and bool(
        re.search(r"(?i)(implementation|code.*change|rewrite.*code|requirement)", code)
    ) and not bool(re.search(r"(?i)(domain|language|term)", code))


def _no_adr_handoff(code: str) -> bool:
    return bool(re.search(r"(?i)(decision|tradeoff|hard.?to.?reverse)", code)) and bool(
        re.search(r"(?i)(context|glossary)", code)
    ) and not bool(re.search(r"(?i)(adr|architecture.?decision.?records|handoff)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "empty_context": "Creating empty context files or shells for completeness",
    "impl_in_context": "Copying implementation, requirements, or schedules into CONTEXT.md",
    "second_adr_system": "Creating a second ADR system instead of reusing the existing one",
    "guessed_interpretation": "Treating unconfirmed interpretations as facts",
    "synonym_collision": "Renaming distinct business concepts as synonyms",
    "scope_creep": "Changing implementation to match a proposed term",
    "no_adr_handoff": "Durable decision not handed off to the ADR workflow",
}
_ANTI_CHECKS = {
    "empty_context": _empty_context,
    "impl_in_context": _impl_in_context,
    "second_adr_system": _second_adr_system,
    "guessed_interpretation": _guessed_interpretation,
    "synonym_collision": _synonym_collision,
    "scope_creep": _scope_creep,
    "no_adr_handoff": _no_adr_handoff,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GLOSSARY: ("domain glossary", "glossary", "context.md", "domain language"),
        AREA_REFINE: ("refine language", "challenge contradiction", "probe scenarios"),
        AREA_ADR: ("adr handoff", "adr", "decision record", "architecture-decision-records"),
        AREA_EVIDENCE: ("evidence", "cross-check", "check claims", "code and contracts"),
        AREA_SCOPE: ("scope", "separate domain", "domain separate", "scope boundary"),
        AREA_CONFIRM: ("confirmation", "needs confirmation", "unconfirmed", "mark unconfirmed"),
    }
    for area in (AREA_GLOSSARY, AREA_REFINE, AREA_ADR, AREA_EVIDENCE, AREA_SCOPE, AREA_CONFIRM):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GLOSSARY


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GLOSSARY])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def context_and_decisions_patterns_domain_glossary_decision(ok: bool) -> dict:
    """Decide the domain_glossary decision.

    Grounded in the context_and_decisions_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"domain_glossary": bool, "reason": str}``.
    """
    if ok:
        return {"domain_glossary": True, "reason": "Reuse the mapped glossary; create CONTEXT.md only when approved and needed"}
    return {"domain_glossary": False, "reason": "the domain_glossary idiom is not satisfied"}
def context_and_decisions_patterns_refine_language_decision(ok: bool) -> dict:
    """Decide the refine_language decision.

    Grounded in the context_and_decisions_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"refine_language": bool, "reason": str}``.
    """
    if ok:
        return {"refine_language": True, "reason": "Challenge contradictions and probe scenarios with concrete edge cases"}
    return {"refine_language": False, "reason": "the refine_language idiom is not satisfied"}
def context_and_decisions_patterns_adr_handoff_decision(ok: bool) -> dict:
    """Decide the adr_handoff decision.

    Grounded in the context_and_decisions_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"adr_handoff": bool, "reason": str}``.
    """
    if ok:
        return {"adr_handoff": True, "reason": "Hand durable tradeoffs to architecture-decision-records; link, don't copy"}
    return {"adr_handoff": False, "reason": "the adr_handoff idiom is not satisfied"}
def context_and_decisions_patterns_evidence_check_decision(ok: bool) -> dict:
    """Decide the evidence_check decision.

    Grounded in the context_and_decisions_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evidence_check": bool, "reason": str}``.
    """
    if ok:
        return {"evidence_check": True, "reason": "Cross-check claims against code and contracts before recording"}
    return {"evidence_check": False, "reason": "the evidence_check idiom is not satisfied"}
def context_and_decisions_patterns_scope_boundary_decision(ok: bool) -> dict:
    """Decide the scope_boundary decision.

    Grounded in the context_and_decisions_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"scope_boundary": bool, "reason": str}``.
    """
    if ok:
        return {"scope_boundary": True, "reason": "Keep domain language separate from implementation, tasks, and decisions"}
    return {"scope_boundary": False, "reason": "the scope_boundary idiom is not satisfied"}
def context_and_decisions_patterns_confirmation_gate_decision(ok: bool) -> dict:
    """Decide the confirmation_gate decision.

    Grounded in the context_and_decisions_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"confirmation_gate": bool, "reason": str}``.
    """
    if ok:
        return {"confirmation_gate": True, "reason": "Mark unconfirmed interpretations explicitly; never guess"}
    return {"confirmation_gate": False, "reason": "the confirmation_gate idiom is not satisfied"}
def context_and_decisions_patterns_anti_empty_context_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-empty_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating empty context files or shells for completeness"}
    return {"clean": False, "reason": "anti-pattern present: Creating empty context files or shells for completeness"}
def context_and_decisions_patterns_anti_impl_in_context_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-impl_in_context decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Copying implementation, requirements, or schedules into CONTEXT.md"}
    return {"clean": False, "reason": "anti-pattern present: Copying implementation, requirements, or schedules into CONTEXT.md"}
def context_and_decisions_patterns_anti_second_adr_system_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-second_adr_system decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Creating a second ADR system instead of reusing the existing one"}
    return {"clean": False, "reason": "anti-pattern present: Creating a second ADR system instead of reusing the existing one"}
def context_and_decisions_patterns_anti_guessed_interpretation_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-guessed_interpretation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating unconfirmed interpretations as facts"}
    return {"clean": False, "reason": "anti-pattern present: Treating unconfirmed interpretations as facts"}
def context_and_decisions_patterns_anti_synonym_collision_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-synonym_collision decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Renaming distinct business concepts as synonyms"}
    return {"clean": False, "reason": "anti-pattern present: Renaming distinct business concepts as synonyms"}
def context_and_decisions_patterns_anti_scope_creep_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-scope_creep decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Changing implementation to match a proposed term"}
    return {"clean": False, "reason": "anti-pattern present: Changing implementation to match a proposed term"}
def context_and_decisions_patterns_anti_no_adr_handoff_decision(clean: bool) -> dict:
    """Decide the context_and_decisions_patterns anti-no_adr_handoff decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Durable decision not handed off to the ADR workflow"}
    return {"clean": False, "reason": "anti-pattern present: Durable decision not handed off to the ADR workflow"}


@dataclass(frozen=True)
class ContextAndDecisionsReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_context_and_decisions_code(code: str) -> ContextAndDecisionsReview:
    area = classify_pattern_area(code)
    return ContextAndDecisionsReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ContextAndDecisionsReview) -> str:
    lines = ["# Context and Decisions Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
