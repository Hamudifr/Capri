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
]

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
