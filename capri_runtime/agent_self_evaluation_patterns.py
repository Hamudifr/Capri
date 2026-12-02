"""Agent Self-Evaluation patterns core (S477).

Deterministic, stdlib-only model of ECC's `agent-self-evaluation` skill:
after completing a non-trivial task, the agent self-rates its output on
5 axes (accuracy, completeness, clarity, actionability, conciseness)
with concrete evidence per criterion. The adoptable deterministic core
is the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> eval axis;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (everything is a 5, no evidence, scope creep, re-litigate,
  preference not evidence, no improvement plan);
* ``AgentSelfEvaluationReview`` / ``review_agent_self_evaluation_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_ACCURACY", "AREA_COMPLETENESS", "AREA_CLARITY", "AREA_ACTION",
    "AREA_CONCISE", "AREA_SCORE", "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "AgentSelfEvaluationReview", "review_agent_self_evaluation_code", "format_review",
]

AREA_ACCURACY = "accuracy"
AREA_COMPLETENESS = "completeness"
AREA_CLARITY = "clarity"
AREA_ACTION = "actionability"
AREA_CONCISE = "conciseness"
AREA_SCORE = "scorecard"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ACCURACY: "Correctness of facts, claims, and outputs",
    AREA_COMPLETENESS: "Coverage of everything the user requested",
    AREA_CLARITY: "Understandability and structure of the explanation",
    AREA_ACTION: "Whether the user can act immediately on the output",
    AREA_CONCISE: "Using the minimum words/tokens needed",
    AREA_SCORE: "5-axis scorecard with overall score and improvements",
}

IDIOMS: Dict[str, str] = {
    AREA_ACCURACY: "Cite verified facts; flag hallucinations and wrong API names",
    AREA_COMPLETENESS: "Check each requested item and edge cases against the deliverable",
    AREA_CLARITY: "Structure the explanation; define jargon; avoid rambling",
    AREA_ACTION: "Give concrete steps and a verification path",
    AREA_CONCISE: "Cut redundancy and filler; avoid repeating the question",
    AREA_SCORE: "Produce a 5-axis scorecard with evidence and ranked improvements",
}


def _everything_is_five(code: str) -> bool:
    return bool(re.search(r"(?i)(accuracy|completeness|clarity|actionability|conciseness)\s*:\s*5", code)) and bool(
        re.search(r"(?i)\b5\b", code)
    ) and not bool(re.search(r"(?i)(evidence|verified|cite|proved)", code))


def _no_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(score|rating|evaluat)", code)) and bool(
        re.search(r"(?i)(good|fine|ok|covered|clear)", code)
    ) and not bool(re.search(r"(?i)(evidence|verified|cite|show.?the|specific)", code))


def _scope_creep(code: str) -> bool:
    return bool(re.search(r"(?i)(completeness|missed|didn.?t|cover)", code)) and bool(
        re.search(r"(?i)(websocket|grpc|not.?asked|extra|additional)", code)
    ) and not bool(re.search(r"(?i)(requested|user.?asked|scope)", code))


def _re_litigate(code: str) -> bool:
    return bool(re.search(r"(?i)(as i said|earlier|wrong|score\s*:\s*1|re.?argue)", code)) and bool(
        re.search(r"(?i)(approach|design|decision)", code)
    ) and not bool(re.search(r"(?i)(delivered|output|result)", code))


def _preference_not_evidence(code: str) -> bool:
    return bool(re.search(r"(?i)(score|rate|rating)", code)) and bool(
        re.search(r"(?i)(don.?t like|prefer|personally|style)", code)
    ) and not bool(re.search(r"(?i)(evidence|readability|testability|correctness)", code))


def _no_improvement_plan(code: str) -> bool:
    return bool(re.search(r"(?i)(score\s*:\s*[1-3]|weak|gap|below)", code)) and bool(
        re.search(r"(?i)(evaluat|score|rating)", code)
    ) and not bool(re.search(r"(?i)(improve|fix|would.?do|action)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "everything_is_five": "All axes scored 5 with no evidence cited",
    "no_evidence": "Scores given without citing specific evidence",
    "scope_creep": "Penalizing for features the user did not request",
    "re_litigate": "Using the evaluation to re-argue past decisions",
    "preference_not_evidence": "Scoring on personal preference, not objective gaps",
    "no_improvement_plan": "Low scores without a concrete improvement plan",
}
_ANTI_CHECKS = {
    "everything_is_five": _everything_is_five,
    "no_evidence": _no_evidence,
    "scope_creep": _scope_creep,
    "re_litigate": _re_litigate,
    "preference_not_evidence": _preference_not_evidence,
    "no_improvement_plan": _no_improvement_plan,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_ACCURACY: ("accuracy", "correct", "fact", "hallucination"),
        AREA_COMPLETENESS: ("completeness", "coverage", "missed", "everything"),
        AREA_CLARITY: ("clarity", "understand", "structure", "jargon"),
        AREA_ACTION: ("actionability", "action", "steps", "verify"),
        AREA_CONCISE: ("conciseness", "concise", "minimum words", "filler"),
        AREA_SCORE: ("scorecard", "overall score", "scoring", "score"),
    }
    for area in (AREA_ACCURACY, AREA_COMPLETENESS, AREA_CLARITY, AREA_ACTION, AREA_CONCISE, AREA_SCORE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCORE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCORE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class AgentSelfEvaluationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_agent_self_evaluation_code(code: str) -> AgentSelfEvaluationReview:
    area = classify_pattern_area(code)
    return AgentSelfEvaluationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: AgentSelfEvaluationReview) -> str:
    lines = ["# Agent Self-Evaluation Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
