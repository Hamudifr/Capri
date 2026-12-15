"""Token Budget Advisor patterns core (S746).

Deterministic, stdlib-only model of ECC's `token-budget-advisor` skill: Token budget advisor that estimates input tokens, presents 25/50/75/100 percent depth options, and responds at the chosen depth level The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (no_estimate, one_option, depth_ignored, question_repeated, disclaimer_omitted, false_trigger);
* ``TokenBudgetAdvisorReview`` / ``review_token_budget_advisor_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ESTIMATE", "AREA_OPTIONS", "AREA_RESPOND", "AREA_SHORTCUTS", "AREA_PRECISION", "AREA_TRIGGERS",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "TokenBudgetAdvisorReview", "review_token_budget_advisor_code", "format_review",
"token_budget_advisor_patterns_input_estimation_decision", "token_budget_advisor_patterns_depth_options_decision", "token_budget_advisor_patterns_response_levels_decision", "token_budget_advisor_patterns_shortcut_detection_decision", "token_budget_advisor_patterns_precision_disclaimer_decision", "token_budget_advisor_patterns_activation_triggers_decision", "token_budget_advisor_patterns_anti_no_estimate_decision", "token_budget_advisor_patterns_anti_one_option_decision", "token_budget_advisor_patterns_anti_depth_ignored_decision", "token_budget_advisor_patterns_anti_question_repeated_decision", "token_budget_advisor_patterns_anti_disclaimer_omitted_decision", "token_budget_advisor_patterns_anti_false_trigger_decision", ]

AREA_ESTIMATE = "input_estimation"
AREA_OPTIONS = "depth_options"
AREA_RESPOND = "response_levels"
AREA_SHORTCUTS = "shortcut_detection"
AREA_PRECISION = "precision_disclaimer"
AREA_TRIGGERS = "activation_triggers"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ESTIMATE: 'Input estimation: heuristic estimate of input tokens, type, complexity, and language',
    AREA_OPTIONS: 'Depth options: the 25, 50, 75, and 100 percent depth levels with token estimates',
    AREA_RESPOND: 'Response levels: what to include and omit at each chosen depth level',
    AREA_SHORTCUTS: 'Shortcut detection: skip the depth question when the user signals a level',
    AREA_PRECISION: 'Precision disclaimer: the heuristic accuracy and variance disclaimer shown to the user',
    AREA_TRIGGERS: 'Activation triggers: when the advisor activates and when it does not',
}

IDIOMS: Dict[str, str] = {
    AREA_ESTIMATE: 'Estimate the input tokens, type, complexity, and language heuristically',
    AREA_OPTIONS: 'Present the four depth options with their token estimates before answering',
    AREA_RESPOND: 'Respond at the chosen depth level including only what that level promises',
    AREA_SHORTCUTS: 'Skip the depth question when the user already signals a level',
    AREA_PRECISION: 'Show the heuristic accuracy disclaimer with the variance',
    AREA_TRIGGERS: 'Activate on depth and token-budget requests and stay quiet on normal questions',
}

ANTI_PATTERNS: Dict[str, str] = {
    'no_estimate': 'Depth options without a token estimate',
    'one_option': 'Only one depth level offered',
    'depth_ignored': 'Chosen depth level ignored',
    'question_repeated': 'Depth question asked after a signal',
    'disclaimer_omitted': 'Accuracy disclaimer omitted',
    'false_trigger': 'Advisor triggers on a normal question',
}

def _check_no_estimate(code: str) -> bool:
    if not re.search(r"depth options presented without an input token estimate", code, re.IGNORECASE):
        return False
    return not re.search(r"depth options presented with input token estimates", code, re.IGNORECASE)

def _check_one_option(code: str) -> bool:
    if not re.search(r"only one depth level offered instead of the four choices", code, re.IGNORECASE):
        return False
    return not re.search(r"the four depth levels offered for the user to choose", code, re.IGNORECASE)

def _check_depth_ignored(code: str) -> bool:
    if not re.search(r"response longer than the chosen depth level promises", code, re.IGNORECASE):
        return False
    return not re.search(r"response bounded by the chosen depth level", code, re.IGNORECASE)

def _check_question_repeated(code: str) -> bool:
    if not re.search(r"depth question asked even though the user signaled a level", code, re.IGNORECASE):
        return False
    return not re.search(r"depth question skipped once the user signals a level", code, re.IGNORECASE)

def _check_disclaimer_omitted(code: str) -> bool:
    if not re.search(r"heuristic estimate given with no accuracy or variance disclaimer", code, re.IGNORECASE):
        return False
    return not re.search(r"heuristic estimate shown with an accuracy and variance disclaimer", code, re.IGNORECASE)

def _check_false_trigger(code: str) -> bool:
    if not re.search(r"advisor activates on a question that is not a token-budget request", code, re.IGNORECASE):
        return False
    return not re.search(r"advisor stays quiet on questions that are not token-budget requests", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'no_estimate': _check_no_estimate,
    'one_option': _check_one_option,
    'depth_ignored': _check_depth_ignored,
    'question_repeated': _check_question_repeated,
    'disclaimer_omitted': _check_disclaimer_omitted,
    'false_trigger': _check_false_trigger
}

_CLASSIFY_SIGNALS = {
    AREA_ESTIMATE: ['input estimation', 'input token estimate', 'complexity and language'],
    AREA_OPTIONS: ['depth options', '25, 50, 75', 'token estimates'],
    AREA_RESPOND: ['response levels', 'include and omit', 'chosen depth level'],
    AREA_SHORTCUTS: ['shortcut detection', 'signals a level', 'skip the depth question'],
    AREA_PRECISION: ['precision disclaimer', 'accuracy and variance', 'heuristic accuracy'],
    AREA_TRIGGERS: ['activation triggers', 'token-budget request', 'depth request'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ESTIMATE, AREA_OPTIONS, AREA_RESPOND, AREA_SHORTCUTS, AREA_PRECISION, AREA_TRIGGERS):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ESTIMATE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ESTIMATE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


def token_budget_advisor_patterns_input_estimation_decision(ok: bool) -> dict:
    """Decide the input_estimation decision.

    Grounded in the token_budget_advisor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_estimation": bool, "reason": str}``.
    """
    if ok:
        return {"input_estimation": True, "reason": "Estimate the input tokens, type, complexity, and language heuristically"}
    return {"input_estimation": False, "reason": "the input_estimation idiom is not satisfied"}
def token_budget_advisor_patterns_depth_options_decision(ok: bool) -> dict:
    """Decide the depth_options decision.

    Grounded in the token_budget_advisor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"depth_options": bool, "reason": str}``.
    """
    if ok:
        return {"depth_options": True, "reason": "Present the four depth options with their token estimates before answering"}
    return {"depth_options": False, "reason": "the depth_options idiom is not satisfied"}
def token_budget_advisor_patterns_response_levels_decision(ok: bool) -> dict:
    """Decide the response_levels decision.

    Grounded in the token_budget_advisor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"response_levels": bool, "reason": str}``.
    """
    if ok:
        return {"response_levels": True, "reason": "Respond at the chosen depth level including only what that level promises"}
    return {"response_levels": False, "reason": "the response_levels idiom is not satisfied"}
def token_budget_advisor_patterns_shortcut_detection_decision(ok: bool) -> dict:
    """Decide the shortcut_detection decision.

    Grounded in the token_budget_advisor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"shortcut_detection": bool, "reason": str}``.
    """
    if ok:
        return {"shortcut_detection": True, "reason": "Skip the depth question when the user already signals a level"}
    return {"shortcut_detection": False, "reason": "the shortcut_detection idiom is not satisfied"}
def token_budget_advisor_patterns_precision_disclaimer_decision(ok: bool) -> dict:
    """Decide the precision_disclaimer decision.

    Grounded in the token_budget_advisor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"precision_disclaimer": bool, "reason": str}``.
    """
    if ok:
        return {"precision_disclaimer": True, "reason": "Show the heuristic accuracy disclaimer with the variance"}
    return {"precision_disclaimer": False, "reason": "the precision_disclaimer idiom is not satisfied"}
def token_budget_advisor_patterns_activation_triggers_decision(ok: bool) -> dict:
    """Decide the activation_triggers decision.

    Grounded in the token_budget_advisor_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"activation_triggers": bool, "reason": str}``.
    """
    if ok:
        return {"activation_triggers": True, "reason": "Activate on depth and token-budget requests and stay quiet on normal questions"}
    return {"activation_triggers": False, "reason": "the activation_triggers idiom is not satisfied"}
def token_budget_advisor_patterns_anti_no_estimate_decision(clean: bool) -> dict:
    """Decide the token_budget_advisor_patterns anti-no_estimate decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Depth options without a token estimate"}
    return {"clean": False, "reason": "anti-pattern present: Depth options without a token estimate"}
def token_budget_advisor_patterns_anti_one_option_decision(clean: bool) -> dict:
    """Decide the token_budget_advisor_patterns anti-one_option decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Only one depth level offered"}
    return {"clean": False, "reason": "anti-pattern present: Only one depth level offered"}
def token_budget_advisor_patterns_anti_depth_ignored_decision(clean: bool) -> dict:
    """Decide the token_budget_advisor_patterns anti-depth_ignored decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Chosen depth level ignored"}
    return {"clean": False, "reason": "anti-pattern present: Chosen depth level ignored"}
def token_budget_advisor_patterns_anti_question_repeated_decision(clean: bool) -> dict:
    """Decide the token_budget_advisor_patterns anti-question_repeated decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Depth question asked after a signal"}
    return {"clean": False, "reason": "anti-pattern present: Depth question asked after a signal"}
def token_budget_advisor_patterns_anti_disclaimer_omitted_decision(clean: bool) -> dict:
    """Decide the token_budget_advisor_patterns anti-disclaimer_omitted decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Accuracy disclaimer omitted"}
    return {"clean": False, "reason": "anti-pattern present: Accuracy disclaimer omitted"}
def token_budget_advisor_patterns_anti_false_trigger_decision(clean: bool) -> dict:
    """Decide the token_budget_advisor_patterns anti-false_trigger decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Advisor triggers on a normal question"}
    return {"clean": False, "reason": "anti-pattern present: Advisor triggers on a normal question"}


@dataclass(frozen=True)
class TokenBudgetAdvisorReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_token_budget_advisor_code(code: str) -> TokenBudgetAdvisorReview:
    area = classify_pattern_area(code)
    return TokenBudgetAdvisorReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: TokenBudgetAdvisorReview) -> str:
    lines = ["# Token Budget Advisor Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
