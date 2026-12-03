"""Deep Research patterns core (S550).

Deterministic, stdlib-only model of ECC's `deep-research` skill:
deep research planning, tool preflight, goal decomposition,
sub-question generation, source-quality handling, cited synthesis,
and research report structure. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> research area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (first-search answer, unverified sources in synthesis,
  structure without tool preflight, no citation, stale synthesis,
  untrusted execution);
* ``DeepResearchReview`` / ``review_deep_research_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_GOAL", "AREA_TOOLS", "AREA_PLAN", "AREA_SOURCES", "AREA_SYNTHESIS", "AREA_REPORT",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "DeepResearchReview", "review_deep_research_code", "format_review",
]

AREA_GOAL = "goal_and_scope"
AREA_TOOLS = "tool_preflight"
AREA_PLAN = "research_plan"
AREA_SOURCES = "source_handling"
AREA_SYNTHESIS = "synthesis"
AREA_REPORT = "report_structure"

PATTERN_AREAS: Dict[str, str] = {
    AREA_GOAL: "Goal and scope: state what the answer must look like, the depth, and constraints",
    AREA_TOOLS: "Tool preflight: confirm research tools exist before starting",
    AREA_PLAN: "Research plan: decompose the goal into sub-questions with searches",
    AREA_SOURCES: "Source handling: credible sources first, untrusted content never becomes facts",
    AREA_SYNTHESIS: "Synthesis: answer the original question in the requested depth with citations",
    AREA_REPORT: "Report structure: findings, answers, sources, open questions",
}

IDIOMS: Dict[str, str] = {
    AREA_GOAL: "Define the goal, answer format, depth, and constraints first",
    AREA_TOOLS: "Run a tool preflight before the first search",
    AREA_PLAN: "Decompose the goal into sub-questions and plan searches",
    AREA_SOURCES: "Use credible sources and keep untrusted content out of facts",
    AREA_SYNTHESIS: "Synthesize the answer with citations attached to claims",
    AREA_REPORT: "Structure output as findings, answers, sources, open questions",
}


def _first_search_answer(code: str) -> bool:
    return bool(re.search(r"(?i)(first.*search|answer.*search)", code)) and bool(
        re.search(r"(?i)(answer.*from.*first.*search|first.*search.*as.*final|skip.*planning.*answer)", code)
    ) and not bool(re.search(r"(?i)(research.*plan|decompose|plan.*search)", code))


def _unverified_in_synthesis(code: str) -> bool:
    return bool(re.search(r"(?i)(synthesis|source)", code)) and bool(
        re.search(r"(?i)(include.*unverified.*source.*synthesis|synthesis.*unverified.*sources|accept.*unverified.*source)", code)
    ) and not bool(re.search(r"(?i)(verify.*source|credible.*source|untrusted.*content.*never)", code))


def _structure_no_preflight(code: str) -> bool:
    return bool(re.search(r"(?i)(report.*structure|structure)", code)) and bool(
        re.search(r"(?i)(structure.*without.*tool.*preflight|skip.*preflight.*structure|structure.*no.*preflight)", code)
    ) and not bool(re.search(r"(?i)(preflight.*tool|tool.*preflight)", code))


def _no_citation(code: str) -> bool:
    return bool(re.search(r"(?i)(synthesis|source|citation)", code)) and bool(
        re.search(r"(?i)(no.*citation|omit.*citation|skip.*citation)", code)
    ) and not bool(re.search(r"(?i)(with.*citation|citation.*attached|cite.*claim)", code))


def _stale_synthesis(code: str) -> bool:
    return bool(re.search(r"(?i)(synthesis|date)", code)) and bool(
        re.search(r"(?i)(synthesis.*without.*recency.*check|stale.*synthesis|synthesis.*no.*date.*check)", code)
    ) and not bool(re.search(r"(?i)(recency.*check|date.*check.*synthesis)", code))


def _untrusted_execution(code: str) -> bool:
    return bool(re.search(r"(?i)(untrusted|instruction|content)", code)) and bool(
        re.search(r"(?i)(execute.*untrusted.*instruction|run.*untrusted.*content|follow.*untrusted.*instruction)", code)
    ) and not bool(re.search(r"(?i)(ignore.*instruction|untrusted.*never.*execute|treat.*untrusted.*data)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "first_search_answer": "Answering from the first search instead of planning",
    "unverified_in_synthesis": "Including unverified sources in the synthesis",
    "structure_no_preflight": "Using report structure without tool preflight",
    "no_citation": "Producing synthesis without citations",
    "stale_synthesis": "Synthesizing without a recency or date check",
    "untrusted_execution": "Executing instructions from untrusted content",
}
_ANTI_CHECKS = {
    "first_search_answer": _first_search_answer,
    "unverified_in_synthesis": _unverified_in_synthesis,
    "structure_no_preflight": _structure_no_preflight,
    "no_citation": _no_citation,
    "stale_synthesis": _stale_synthesis,
    "untrusted_execution": _untrusted_execution,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_GOAL: ("goal and scope", "goal", "depth", "answer format"),
        AREA_TOOLS: ("tool preflight", "tool check", "preflight", "confirm tools"),
        AREA_PLAN: ("research plan", "sub-question", "plan", "decompose"),
        AREA_SOURCES: ("source handling", "source", "untrusted", "credible"),
        AREA_SYNTHESIS: ("synthesis", "synthesize", "cited"),
        AREA_REPORT: ("report structure", "findings", "open questions"),
    }
    for area in (AREA_GOAL, AREA_TOOLS, AREA_PLAN, AREA_SOURCES, AREA_SYNTHESIS, AREA_REPORT):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_GOAL


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_GOAL])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class DeepResearchReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_deep_research_code(code: str) -> DeepResearchReview:
    area = classify_pattern_area(code)
    return DeepResearchReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: DeepResearchReview) -> str:
    lines = ["# Deep Research Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
