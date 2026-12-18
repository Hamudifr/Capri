"""Council patterns core (S520).

Deterministic, stdlib-only model of ECC's `council` skill: convening a
four-voice council (Architect, Skeptic, Pragmatist, Critic) for
ambiguous decisions under uncertainty. The adoptable deterministic
core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> council area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (code review use, implementation planning use,
  transcript dump, hidden disagreement, over-persisting,
  anchoring, no premise check, no synthesis);
* ``CouncilReview`` / ``review_council_code(code)`` -> a deterministic
  review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ROLES", "AREA_ANTI_ANCHOR", "AREA_SYNTHESIS", "AREA_VERDICT", "AREA_PERSIST",
    "AREA_TRIGGERS", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CouncilReview", "review_council_code", "format_review",
"council_patterns_four_voices_decision", "council_patterns_area_anti_anchoring_decision", "council_patterns_bias_guardrails_decision", "council_patterns_compact_verdict_decision", "council_patterns_persistence_rule_decision", "council_patterns_when_to_use_decision", "council_patterns_anti_code_review_use_decision", "council_patterns_anti_impl_planning_use_decision", "council_patterns_anti_transcript_dump_decision", "council_patterns_anti_hidden_disagreement_decision", "council_patterns_anti_over_persist_decision", "council_patterns_anti_anchoring_decision", "council_patterns_anti_no_premise_check_decision", "council_patterns_anti_no_synthesis_decision", ]

AREA_ROLES = "four_voices"
AREA_ANTI_ANCHOR = "anti_anchoring"
AREA_SYNTHESIS = "bias_guardrails"
AREA_VERDICT = "compact_verdict"
AREA_PERSIST = "persistence_rule"
AREA_TRIGGERS = "when_to_use"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROLES: "Four voices: Architect, Skeptic, Pragmatist, Critic",
    AREA_ANTI_ANCHOR: "Anti-anchoring: fresh subagents get only the question and context",
    AREA_SYNTHESIS: "Synthesis with bias guardrails: keep dissent visible",
    AREA_VERDICT: "Compact verdict: consensus, dissent, premise check, recommendation",
    AREA_PERSIST: "Persistence: persist only when the decision changes durable truth",
    AREA_TRIGGERS: "Triggers: ambiguous decisions, tradeoffs, go/no-go calls",
}

IDIOMS: Dict[str, str] = {
    AREA_ROLES: "Convene the four voices: Architect, Skeptic, Pragmatist, Critic",
    AREA_ANTI_ANCHOR: "Launch fresh subagents with only the question and context",
    AREA_SYNTHESIS: "Synthesize with bias guardrails; never hide disagreement",
    AREA_VERDICT: "Present a compact verdict with consensus and strongest dissent",
    AREA_PERSIST: "Persist a decision only when it changes durable project truth",
    AREA_TRIGGERS: "Use council for ambiguous decisions, not routine execution",
}


def _code_review_use(code: str) -> bool:
    return bool(re.search(r"(?i)(council|four.?voice)", code)) and bool(
        re.search(r"(?i)(code.?review|review.*code|review.*bugs|security.*review)", code)
    ) and not bool(re.search(r"(?i)(decision|tradeoff|go.?no.?go)", code))


def _impl_planning_use(code: str) -> bool:
    return bool(re.search(r"(?i)(council)", code)) and bool(
        re.search(r"(?i)(implementation.?plan|break.*into.*steps|planner.*steps)", code)
    ) and not bool(re.search(r"(?i)(decision|ambiguous|tradeoff)", code))


def _transcript_dump(code: str) -> bool:
    return bool(re.search(r"(?i)(subagent|voice|council)", code)) and bool(
        re.search(r"(?i)(entire.*transcript|full.*conversation|all.*history)", code)
    ) and not bool(re.search(r"(?i)(only.*question|compact.*context)", code))


def _hidden_disagreement(code: str) -> bool:
    return bool(re.search(r"(?i)(verdict|synthesis|dissent)", code)) and bool(
        re.search(r"(?i)(hide.*disagree|omit.*dissent|no.*dissent)", code)
    ) and not bool(re.search(r"(?i)(strongest.*dissent|keep.*visible)", code))


def _over_persist(code: str) -> bool:
    return bool(re.search(r"(?i)(persist|save|note)", code)) and bool(
        re.search(r"(?i)(every.*decision|persist.*every|always.*note)", code)
    ) and not bool(re.search(r"(?i)(only.*when.*changes|durable.*truth)", code))


def _anchoring(code: str) -> bool:
    return bool(re.search(r"(?i)(subagent|voice)", code)) and bool(
        re.search(r"(?i)(full.*ongoing|full.*conversation|ongoing.*conversation|with.*history|share.*conversation)", code)
    ) and not bool(re.search(r"(?i)(fresh.*subagent|only.*question)", code))


def _no_premise_check(code: str) -> bool:
    return bool(re.search(r"(?i)(premise|skeptic)", code)) and bool(
        re.search(r"(?i)(skip.*premise|no.*premise.*check|missing.*premise)", code)
    ) and not bool(re.search(r"(?i)(perform.*premise.*check|check.*the premise|challenge.*question|premise.*verified)", code))


def _no_synthesis(code: str) -> bool:
    return bool(re.search(r"(?i)(positions|voices)", code)) and bool(
        re.search(r"(?i)(no.*synthesis|skip.*synthesis|omit.*synthesis)", code)
    ) and not bool(re.search(r"(?i)(synthesis.*performed|synthesis.*produced|perform.*synthesis|produce.*synthesis)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "code_review_use": "Using council for code review instead of code-reviewer",
    "impl_planning_use": "Using council for implementation planning instead of planner",
    "transcript_dump": "Feeding subagents the entire conversation transcript",
    "hidden_disagreement": "Hiding disagreement in the final verdict",
    "over_persist": "Persisting every decision as a note regardless of importance",
    "anchoring": "Subagents see the full ongoing conversation (anchoring risk)",
    "no_premise_check": "Skipping the Skeptic premise check",
    "no_synthesis": "Presenting four positions with no synthesis",
}
_ANTI_CHECKS = {
    "code_review_use": _code_review_use,
    "impl_planning_use": _impl_planning_use,
    "transcript_dump": _transcript_dump,
    "hidden_disagreement": _hidden_disagreement,
    "over_persist": _over_persist,
    "anchoring": _anchoring,
    "no_premise_check": _no_premise_check,
    "no_synthesis": _no_synthesis,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ROLES: ("four voices", "roles", "architect", "skeptic", "pragmatist", "critic"),
        AREA_ANTI_ANCHOR: ("anti anchoring", "anti-anchoring", "fresh subagent", "anchoring"),
        AREA_SYNTHESIS: ("bias guardrails", "synthesis", "dissent", "guardrails"),
        AREA_VERDICT: ("compact verdict", "verdict", "consensus", "recommendation"),
        AREA_PERSIST: ("persistence", "persist", "durable truth", "save session"),
        AREA_TRIGGERS: ("when to use", "triggers", "go no go", "tradeoff"),
    }
    for area in (AREA_ROLES, AREA_ANTI_ANCHOR, AREA_SYNTHESIS, AREA_VERDICT, AREA_PERSIST, AREA_TRIGGERS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_ROLES


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROLES])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def council_patterns_four_voices_decision(ok: bool) -> dict:
    """Decide the four_voices decision.

    Grounded in the council_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"four_voices": bool, "reason": str}``.
    """
    if ok:
        return {"four_voices": True, "reason": "Convene the four voices: Architect, Skeptic, Pragmatist, Critic"}
    return {"four_voices": False, "reason": "the four_voices idiom is not satisfied"}
def council_patterns_area_anti_anchoring_decision(ok: bool) -> dict:
    """Decide the anti_anchoring decision.

    Grounded in the council_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"anti_anchoring": bool, "reason": str}``.
    """
    if ok:
        return {"anti_anchoring": True, "reason": "Launch fresh subagents with only the question and context"}
    return {"anti_anchoring": False, "reason": "the anti_anchoring idiom is not satisfied"}
def council_patterns_bias_guardrails_decision(ok: bool) -> dict:
    """Decide the bias_guardrails decision.

    Grounded in the council_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"bias_guardrails": bool, "reason": str}``.
    """
    if ok:
        return {"bias_guardrails": True, "reason": "Synthesize with bias guardrails; never hide disagreement"}
    return {"bias_guardrails": False, "reason": "the bias_guardrails idiom is not satisfied"}
def council_patterns_compact_verdict_decision(ok: bool) -> dict:
    """Decide the compact_verdict decision.

    Grounded in the council_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"compact_verdict": bool, "reason": str}``.
    """
    if ok:
        return {"compact_verdict": True, "reason": "Present a compact verdict with consensus and strongest dissent"}
    return {"compact_verdict": False, "reason": "the compact_verdict idiom is not satisfied"}
def council_patterns_persistence_rule_decision(ok: bool) -> dict:
    """Decide the persistence_rule decision.

    Grounded in the council_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"persistence_rule": bool, "reason": str}``.
    """
    if ok:
        return {"persistence_rule": True, "reason": "Persist a decision only when it changes durable project truth"}
    return {"persistence_rule": False, "reason": "the persistence_rule idiom is not satisfied"}
def council_patterns_when_to_use_decision(ok: bool) -> dict:
    """Decide the when_to_use decision.

    Grounded in the council_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"when_to_use": bool, "reason": str}``.
    """
    if ok:
        return {"when_to_use": True, "reason": "Use council for ambiguous decisions, not routine execution"}
    return {"when_to_use": False, "reason": "the when_to_use idiom is not satisfied"}
def council_patterns_anti_code_review_use_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-code_review_use decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using council for code review instead of code-reviewer"}
    return {"clean": False, "reason": "anti-pattern present: Using council for code review instead of code-reviewer"}
def council_patterns_anti_impl_planning_use_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-impl_planning_use decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using council for implementation planning instead of planner"}
    return {"clean": False, "reason": "anti-pattern present: Using council for implementation planning instead of planner"}
def council_patterns_anti_transcript_dump_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-transcript_dump decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Feeding subagents the entire conversation transcript"}
    return {"clean": False, "reason": "anti-pattern present: Feeding subagents the entire conversation transcript"}
def council_patterns_anti_hidden_disagreement_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-hidden_disagreement decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hiding disagreement in the final verdict"}
    return {"clean": False, "reason": "anti-pattern present: Hiding disagreement in the final verdict"}
def council_patterns_anti_over_persist_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-over_persist decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Persisting every decision as a note regardless of importance"}
    return {"clean": False, "reason": "anti-pattern present: Persisting every decision as a note regardless of importance"}
def council_patterns_anti_anchoring_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-anchoring decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Subagents see the full ongoing conversation (anchoring risk)"}
    return {"clean": False, "reason": "anti-pattern present: Subagents see the full ongoing conversation (anchoring risk)"}
def council_patterns_anti_no_premise_check_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-no_premise_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping the Skeptic premise check"}
    return {"clean": False, "reason": "anti-pattern present: Skipping the Skeptic premise check"}
def council_patterns_anti_no_synthesis_decision(clean: bool) -> dict:
    """Decide the council_patterns anti-no_synthesis decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Presenting four positions with no synthesis"}
    return {"clean": False, "reason": "anti-pattern present: Presenting four positions with no synthesis"}


@dataclass(frozen=True)
class CouncilReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_council_code(code: str) -> CouncilReview:
    area = classify_pattern_area(code)
    return CouncilReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: CouncilReview) -> str:
    lines = ["# Council Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
