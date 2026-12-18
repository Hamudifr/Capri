"""Regex vs LLM Structured Text patterns core (S730).

Deterministic, stdlib-only model of ECC's `regex-vs-llm-structured-text` skill: Hybrid regex-first decision framework for parsing structured text with regex extraction, confidence scoring, and LLM validation of only the edge cases The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (llm_for_majority, regex_for_freeform, no_cleaning, no_confidence, all_to_llm, ignored_flags);
* ``RegexvsLLMStructuredTextReview`` / ``review_regex_vs_llm_structured_text_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_DECISION", "AREA_REGEX", "AREA_CLEAN", "AREA_SCORE", "AREA_LLM", "AREA_COST",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "RegexvsLLMStructuredTextReview", "review_regex_vs_llm_structured_text_code", "format_review",
"regex_vs_llm_structured_text_patterns_decision_framework_decision", "regex_vs_llm_structured_text_patterns_regex_parsing_decision", "regex_vs_llm_structured_text_patterns_text_cleaning_decision", "regex_vs_llm_structured_text_patterns_confidence_scoring_decision", "regex_vs_llm_structured_text_patterns_llm_validation_decision", "regex_vs_llm_structured_text_patterns_cost_optimization_decision", "regex_vs_llm_structured_text_patterns_anti_llm_for_majority_decision", "regex_vs_llm_structured_text_patterns_anti_regex_for_freeform_decision", "regex_vs_llm_structured_text_patterns_anti_no_cleaning_decision", "regex_vs_llm_structured_text_patterns_anti_no_confidence_decision", "regex_vs_llm_structured_text_patterns_anti_all_to_llm_decision", "regex_vs_llm_structured_text_patterns_anti_ignored_flags_decision", ]

AREA_DECISION = "decision_framework"
AREA_REGEX = "regex_parsing"
AREA_CLEAN = "text_cleaning"
AREA_SCORE = "confidence_scoring"
AREA_LLM = "llm_validation"
AREA_COST = "cost_optimization"

PATTERN_AREAS: Dict[str, str] = {
    AREA_DECISION: 'Decision framework: choose regex-first, LLM-only, or hybrid from format consistency',
    AREA_REGEX: 'Regex parsing: pattern-based extraction for the repeating majority',
    AREA_CLEAN: 'Text cleaning: removing markers, page numbers, and artifacts',
    AREA_SCORE: 'Confidence scoring: flagging low-confidence extractions for review',
    AREA_LLM: 'LLM validation: fixing only the flagged edge cases',
    AREA_COST: 'Cost optimization: regex for the majority, LLM reserved for edges',
}

IDIOMS: Dict[str, str] = {
    AREA_DECISION: 'Start with regex when the format is consistent and reserve LLM for free-form text',
    AREA_REGEX: 'Extract the repeating majority with compiled regex patterns',
    AREA_CLEAN: 'Remove markers and artifacts before scoring',
    AREA_SCORE: 'Flag extractions below the confidence threshold for review',
    AREA_LLM: 'Send only flagged edge cases to the LLM validator',
    AREA_COST: 'Keep LLM calls for the edge cases to optimize cost and accuracy',
}

ANTI_PATTERNS: Dict[str, str] = {
    'llm_for_majority': 'LLM used for the majority',
    'regex_for_freeform': 'Regex used on free-form text',
    'no_cleaning': 'Extraction without text cleaning',
    'no_confidence': 'Extractions without confidence scoring',
    'all_to_llm': 'All items sent to the LLM',
    'ignored_flags': 'Low-confidence flags ignored',
}

def _check_llm_for_majority(code: str) -> bool:
    if not re.search(r"llm\ used\ for\ the\ majority\ of\ extractions\ instead\ of\ regex", code, re.IGNORECASE):
        return False
    return not re.search(r"\bregex\ used\ for\ the\ majority\ of\ extractions\b", code, re.IGNORECASE)

def _check_regex_for_freeform(code: str) -> bool:
    if not re.search(r"regex\ applied\ to\ free-form\ variable\ text\ without\ pattern", code, re.IGNORECASE):
        return False
    return not re.search(r"\bllm\ applied\ to\ free-form\ variable\ text\b", code, re.IGNORECASE)

def _check_no_cleaning(code: str) -> bool:
    if not re.search(r"extraction\ performed\ without\ text\ cleaning\ of\ markers\ and\ artifacts", code, re.IGNORECASE):
        return False
    return not re.search(r"\bextraction\ performed\ after\ text\ cleaning\ of\ markers\ and\ artifacts\b", code, re.IGNORECASE)

def _check_no_confidence(code: str) -> bool:
    if not re.search(r"extractions\ emitted\ without\ confidence\ scoring", code, re.IGNORECASE):
        return False
    return not re.search(r"\bextractions\ emitted\ after\ confidence\ scoring\b", code, re.IGNORECASE)

def _check_all_to_llm(code: str) -> bool:
    if not re.search(r"all\ items\ sent\ to\ the\ llm\ validator\ instead\ of\ only\ edge\ cases", code, re.IGNORECASE):
        return False
    return not re.search(r"\bonly\ low\ confidence\ edge\ cases\ sent\ to\ the\ llm\ validator\b", code, re.IGNORECASE)

def _check_ignored_flags(code: str) -> bool:
    if not re.search(r"low\ confidence\ flags\ ignored\ and\ items\ emitted\ as\ is", code, re.IGNORECASE):
        return False
    return not re.search(r"\blow\ confidence\ flags\ routed\ to\ the\ llm\ validator\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'llm_for_majority': _check_llm_for_majority,
    'regex_for_freeform': _check_regex_for_freeform,
    'no_cleaning': _check_no_cleaning,
    'no_confidence': _check_no_confidence,
    'all_to_llm': _check_all_to_llm,
    'ignored_flags': _check_ignored_flags
}

_CLASSIFY_SIGNALS = {
    AREA_DECISION: ['decision framework', 'regex or llm', 'format consistency'],
    AREA_REGEX: ['regex parsing', 'regex parser', 'pattern extraction'],
    AREA_CLEAN: ['text cleaning', 'noise removal', 'artifact removal'],
    AREA_SCORE: ['confidence scoring', 'confidence score', 'low confidence'],
    AREA_LLM: ['llm validation', 'llm validator', 'edge cases'],
    AREA_COST: ['cost optimization', 'extraction cost', 'cost accuracy'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_DECISION, AREA_REGEX, AREA_CLEAN, AREA_SCORE, AREA_LLM, AREA_COST):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_DECISION


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_DECISION])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def regex_vs_llm_structured_text_patterns_decision_framework_decision(ok: bool) -> dict:
    """Decide the decision_framework decision.

    Grounded in the regex_vs_llm_structured_text_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"decision_framework": bool, "reason": str}``.
    """
    if ok:
        return {"decision_framework": True, "reason": "Start with regex when the format is consistent and reserve LLM for free-form text"}
    return {"decision_framework": False, "reason": "the decision_framework idiom is not satisfied"}
def regex_vs_llm_structured_text_patterns_regex_parsing_decision(ok: bool) -> dict:
    """Decide the regex_parsing decision.

    Grounded in the regex_vs_llm_structured_text_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"regex_parsing": bool, "reason": str}``.
    """
    if ok:
        return {"regex_parsing": True, "reason": "Extract the repeating majority with compiled regex patterns"}
    return {"regex_parsing": False, "reason": "the regex_parsing idiom is not satisfied"}
def regex_vs_llm_structured_text_patterns_text_cleaning_decision(ok: bool) -> dict:
    """Decide the text_cleaning decision.

    Grounded in the regex_vs_llm_structured_text_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"text_cleaning": bool, "reason": str}``.
    """
    if ok:
        return {"text_cleaning": True, "reason": "Remove markers and artifacts before scoring"}
    return {"text_cleaning": False, "reason": "the text_cleaning idiom is not satisfied"}
def regex_vs_llm_structured_text_patterns_confidence_scoring_decision(ok: bool) -> dict:
    """Decide the confidence_scoring decision.

    Grounded in the regex_vs_llm_structured_text_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"confidence_scoring": bool, "reason": str}``.
    """
    if ok:
        return {"confidence_scoring": True, "reason": "Flag extractions below the confidence threshold for review"}
    return {"confidence_scoring": False, "reason": "the confidence_scoring idiom is not satisfied"}
def regex_vs_llm_structured_text_patterns_llm_validation_decision(ok: bool) -> dict:
    """Decide the llm_validation decision.

    Grounded in the regex_vs_llm_structured_text_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"llm_validation": bool, "reason": str}``.
    """
    if ok:
        return {"llm_validation": True, "reason": "Send only flagged edge cases to the LLM validator"}
    return {"llm_validation": False, "reason": "the llm_validation idiom is not satisfied"}
def regex_vs_llm_structured_text_patterns_cost_optimization_decision(ok: bool) -> dict:
    """Decide the cost_optimization decision.

    Grounded in the regex_vs_llm_structured_text_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cost_optimization": bool, "reason": str}``.
    """
    if ok:
        return {"cost_optimization": True, "reason": "Keep LLM calls for the edge cases to optimize cost and accuracy"}
    return {"cost_optimization": False, "reason": "the cost_optimization idiom is not satisfied"}
def regex_vs_llm_structured_text_patterns_anti_llm_for_majority_decision(clean: bool) -> dict:
    """Decide the regex_vs_llm_structured_text_patterns anti-llm_for_majority decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: LLM used for the majority"}
    return {"clean": False, "reason": "anti-pattern present: LLM used for the majority"}
def regex_vs_llm_structured_text_patterns_anti_regex_for_freeform_decision(clean: bool) -> dict:
    """Decide the regex_vs_llm_structured_text_patterns anti-regex_for_freeform decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Regex used on free-form text"}
    return {"clean": False, "reason": "anti-pattern present: Regex used on free-form text"}
def regex_vs_llm_structured_text_patterns_anti_no_cleaning_decision(clean: bool) -> dict:
    """Decide the regex_vs_llm_structured_text_patterns anti-no_cleaning decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Extraction without text cleaning"}
    return {"clean": False, "reason": "anti-pattern present: Extraction without text cleaning"}
def regex_vs_llm_structured_text_patterns_anti_no_confidence_decision(clean: bool) -> dict:
    """Decide the regex_vs_llm_structured_text_patterns anti-no_confidence decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Extractions without confidence scoring"}
    return {"clean": False, "reason": "anti-pattern present: Extractions without confidence scoring"}
def regex_vs_llm_structured_text_patterns_anti_all_to_llm_decision(clean: bool) -> dict:
    """Decide the regex_vs_llm_structured_text_patterns anti-all_to_llm decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: All items sent to the LLM"}
    return {"clean": False, "reason": "anti-pattern present: All items sent to the LLM"}
def regex_vs_llm_structured_text_patterns_anti_ignored_flags_decision(clean: bool) -> dict:
    """Decide the regex_vs_llm_structured_text_patterns anti-ignored_flags decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Low-confidence flags ignored"}
    return {"clean": False, "reason": "anti-pattern present: Low-confidence flags ignored"}


@dataclass(frozen=True)
class RegexvsLLMStructuredTextReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_regex_vs_llm_structured_text_code(code: str) -> RegexvsLLMStructuredTextReview:
    area = classify_pattern_area(code)
    return RegexvsLLMStructuredTextReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: RegexvsLLMStructuredTextReview) -> str:
    lines = ["# Regex vs LLM Structured Text Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
