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
"scientific_thinking_scholar_evaluation_patterns_evaluation_scope_decision", "scientific_thinking_scholar_evaluation_patterns_rubric_decision", "scientific_thinking_scholar_evaluation_patterns_dimensions_decision", "scientific_thinking_scholar_evaluation_patterns_review_process_decision", "scientific_thinking_scholar_evaluation_patterns_output_template_decision", "scientific_thinking_scholar_evaluation_patterns_pitfalls_decision", "scientific_thinking_scholar_evaluation_patterns_anti_score_without_feedback_decision", "scientific_thinking_scholar_evaluation_patterns_anti_out_of_scope_penalty_decision", "scientific_thinking_scholar_evaluation_patterns_anti_citation_count_quality_decision", "scientific_thinking_scholar_evaluation_patterns_anti_unsupported_abstract_claims_decision", "scientific_thinking_scholar_evaluation_patterns_area_classify_decision", "scientific_thinking_scholar_evaluation_patterns_idiom_select_decision", ]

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


def scientific_thinking_scholar_evaluation_patterns_evaluation_scope_decision(ok: bool) -> dict:
    """Decide the evaluation_scope decision.

    Grounded in the scientific_thinking_scholar_evaluation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"evaluation_scope": bool, "reason": str}``.
    """
    if ok:
        return {"evaluation_scope": True, "reason": "Identify the artifact and choose comprehensive, targeted, or comparative scope"}
    return {"evaluation_scope": False, "reason": "the evaluation_scope idiom is not satisfied"}
def scientific_thinking_scholar_evaluation_patterns_rubric_decision(ok: bool) -> dict:
    """Decide the rubric decision.

    Grounded in the scientific_thinking_scholar_evaluation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"rubric": bool, "reason": str}``.
    """
    if ok:
        return {"rubric": True, "reason": "Score each applicable dimension 1-5 and mark N/A where it does not apply"}
    return {"rubric": False, "reason": "the rubric idiom is not satisfied"}
def scientific_thinking_scholar_evaluation_patterns_dimensions_decision(ok: bool) -> dict:
    """Decide the dimensions decision.

    Grounded in the scientific_thinking_scholar_evaluation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"dimensions": bool, "reason": str}``.
    """
    if ok:
        return {"dimensions": True, "reason": "Evaluate across the nine rubric dimensions"}
    return {"dimensions": False, "reason": "the dimensions idiom is not satisfied"}
def scientific_thinking_scholar_evaluation_patterns_review_process_decision(ok: bool) -> dict:
    """Decide the review_process decision.

    Grounded in the scientific_thinking_scholar_evaluation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"review_process": bool, "reason": str}``.
    """
    if ok:
        return {"review_process": True, "reason": "Read contribution and evidence, then separate blockers from suggestions"}
    return {"review_process": False, "reason": "the review_process idiom is not satisfied"}
def scientific_thinking_scholar_evaluation_patterns_output_template_decision(ok: bool) -> dict:
    """Decide the output_template decision.

    Grounded in the scientific_thinking_scholar_evaluation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"output_template": bool, "reason": str}``.
    """
    if ok:
        return {"output_template": True, "reason": "Output overall assessment, dimension scores, and concrete revisions"}
    return {"output_template": False, "reason": "the output_template idiom is not satisfied"}
def scientific_thinking_scholar_evaluation_patterns_pitfalls_decision(ok: bool) -> dict:
    """Decide the pitfalls decision.

    Grounded in the scientific_thinking_scholar_evaluation_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"pitfalls": bool, "reason": str}``.
    """
    if ok:
        return {"pitfalls": True, "reason": "Avoid score-only feedback and out-of-scope penalties"}
    return {"pitfalls": False, "reason": "the pitfalls idiom is not satisfied"}
def scientific_thinking_scholar_evaluation_patterns_anti_score_without_feedback_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_scholar_evaluation_patterns anti-score_without_feedback decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using the score as a substitute for concrete feedback"}
    return {"clean": False, "reason": "anti-pattern present: Using the score as a substitute for concrete feedback"}
def scientific_thinking_scholar_evaluation_patterns_anti_out_of_scope_penalty_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_scholar_evaluation_patterns anti-out_of_scope_penalty decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Penalizing a paper for omitting a dimension outside its scope"}
    return {"clean": False, "reason": "anti-pattern present: Penalizing a paper for omitting a dimension outside its scope"}
def scientific_thinking_scholar_evaluation_patterns_anti_citation_count_quality_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_scholar_evaluation_patterns anti-citation_count_quality decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating citation count, venue, or reputation as proof of quality"}
    return {"clean": False, "reason": "anti-pattern present: Treating citation count, venue, or reputation as proof of quality"}
def scientific_thinking_scholar_evaluation_patterns_anti_unsupported_abstract_claims_decision(clean: bool) -> dict:
    """Decide the scientific_thinking_scholar_evaluation_patterns anti-unsupported_abstract_claims decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accepting unsupported claims just because they appear in the abstract"}
    return {"clean": False, "reason": "anti-pattern present: Accepting unsupported claims just because they appear in the abstract"}
def scientific_thinking_scholar_evaluation_patterns_area_classify_decision(concern: str) -> dict:
    """Decide the scientific_thinking_scholar_evaluation_patterns area_classify decision.

    Args:
        concern: input to the area_classify machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    area = classify_pattern_area(concern)
    return {"area": area, "reason": f"classified into {area}"}
def scientific_thinking_scholar_evaluation_patterns_idiom_select_decision(area: str) -> dict:
    """Decide the scientific_thinking_scholar_evaluation_patterns idiom_select decision.

    Args:
        area: input to the idiom_select machinery.

    Returns:
        ``{"result": ..., "reason": str}``.
    """
    idiom = select_idiom(area)
    return {"idiom": idiom, "reason": f"selected idiom for {area}"}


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
