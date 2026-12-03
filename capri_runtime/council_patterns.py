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
]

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
