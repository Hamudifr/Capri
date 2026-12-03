"""Scientific Thinking Scholar Evaluation patterns core (S549).

Deterministic, stdlib-only model of ECC's
`scientific-thinking-scholar-evaluation` skill: structured
scholarly-work evaluation for papers, proposals, literature reviews,
methods sections, evidence quality, citation support, and research
writing feedback against a repeatable rubric. The adoptable
deterministic core is the **classification, idiom selection,
anti-pattern detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> evaluation area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (score without feedback, penalize out-of-scope
  dimension, citation count as quality, unsupported abstract claims);
* ``ScientificThinkingScholarEvaluationReview`` /
  ``review_scientific_thinking_scholar_evaluation_code(code)`` -> a
  deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_SCOPE", "AREA_RUBRIC", "AREA_DIMENSIONS", "AREA_PROCESS", "AREA_OUTPUT", "AREA_PITFALLS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "ScientificThinkingScholarEvaluationReview", "review_scientific_thinking_scholar_evaluation_code", "format_review",
]

AREA_SCOPE = "evaluation_scope"
AREA_RUBRIC = "rubric"
AREA_DIMENSIONS = "dimensions"
AREA_PROCESS = "review_process"
AREA_OUTPUT = "output_template"
AREA_PITFALLS = "pitfalls"

PATTERN_AREAS: Dict[str, str] = {
    AREA_SCOPE: "Evaluation scope: comprehensive, targeted, or comparative by artifact type",
    AREA_RUBRIC: "Rubric: score each applicable dimension 1-5 with N/A for non-applicable",
    AREA_DIMENSIONS: "Dimensions: problem, literature, methodology, data, analysis, results, limitations, writing, citations",
    AREA_PROCESS: "Review process: read contribution, check evidence, score, separate blockers from suggestions",
    AREA_OUTPUT: "Output template: overall assessment, dimension scores, critical issues, revisions",
    AREA_PITFALLS: "Pitfalls: score without feedback, out-of-scope penalty, citation count as quality",
}

IDIOMS: Dict[str, str] = {
    AREA_SCOPE: "Identify the artifact and choose comprehensive, targeted, or comparative scope",
    AREA_RUBRIC: "Score each applicable dimension 1-5 and mark N/A where it does not apply",
    AREA_DIMENSIONS: "Evaluate across the nine rubric dimensions",
    AREA_PROCESS: "Read contribution and evidence, then separate blockers from suggestions",
    AREA_OUTPUT: "Output overall assessment, dimension scores, and concrete revisions",
    AREA_PITFALLS: "Avoid score-only feedback and out-of-scope penalties",
}


def _score_without_feedback(code: str) -> bool:
    return bool(re.search(r"(?i)(score|feedback)", code)) and bool(
        re.search(r"(?i)(score.*without.*feedback|score.*substitute.*feedback|score.*only.*no.*feedback)", code)
    ) and not bool(re.search(r"(?i)(score.*with.*feedback|concrete.*feedback)", code))


def _out_of_scope_penalty(code: str) -> bool:
    return bool(re.search(r"(?i)(penalize|dimension|scope)", code)) and bool(
        re.search(r"(?i)(penalize.*omitt.*dimension|penalize.*out.*of.*scope|penalize.*dimension.*out.*of.*scope)", code)
    ) and not bool(re.search(r"(?i)(mark.*na.*out.*of.*scope|na.*for.*non.*applicable)", code))


def _citation_count_quality(code: str) -> bool:
    return bool(re.search(r"(?i)(citation.*count|venue|reputation)", code)) and bool(
        re.search(r"(?i)(citation.*count.*as.*proof.*quality|venue.*as.*proof.*quality|reputation.*as.*quality)", code)
    ) and not bool(re.search(r"(?i)(not.*proof.*of.*quality|quality.*not.*citation.*count)", code))


def _unsupported_abstract_claims(code: str) -> bool:
    return bool(re.search(r"(?i)(abstract|claim)", code)) and bool(
        re.search(r"(?i)(accept.*unsupported.*claim.*abstract|accept.*claim.*because.*abstract|abstract.*claim.*unsupported)", code)
    ) and not bool(re.search(r"(?i)(verify.*claim.*cited|check.*claim.*evidence)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "score_without_feedback": "Using the score as a substitute for concrete feedback",
    "out_of_scope_penalty": "Penalizing a paper for omitting a dimension outside its scope",
    "citation_count_quality": "Treating citation count, venue, or reputation as proof of quality",
    "unsupported_abstract_claims": "Accepting unsupported claims just because they appear in the abstract",
}
_ANTI_CHECKS = {
    "score_without_feedback": _score_without_feedback,
    "out_of_scope_penalty": _out_of_scope_penalty,
    "citation_count_quality": _citation_count_quality,
    "unsupported_abstract_claims": _unsupported_abstract_claims,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_SCOPE: ("evaluation scope", "comprehensive", "targeted", "comparative", "artifact"),
        AREA_RUBRIC: ("rubric", "score", "1-5", "n/a"),
        AREA_DIMENSIONS: ("dimensions", "problem", "methodology", "data and evidence", "citations"),
        AREA_PROCESS: ("review process", "read", "evidence", "blockers", "suggestions"),
        AREA_OUTPUT: ("output template", "overall assessment", "dimension scores", "critical issues"),
        AREA_PITFALLS: ("pitfalls", "score without", "out of scope", "citation count"),
    }
    for area in (AREA_SCOPE, AREA_RUBRIC, AREA_DIMENSIONS, AREA_PROCESS, AREA_OUTPUT, AREA_PITFALLS):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_SCOPE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_SCOPE])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class ScientificThinkingScholarEvaluationReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_scientific_thinking_scholar_evaluation_code(code: str) -> ScientificThinkingScholarEvaluationReview:
    area = classify_pattern_area(code)
    return ScientificThinkingScholarEvaluationReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: ScientificThinkingScholarEvaluationReview) -> str:
    lines = ["# Scientific Thinking Scholar Evaluation Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
