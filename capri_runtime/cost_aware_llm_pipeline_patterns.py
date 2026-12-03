"""Cost-Aware LLM Pipeline patterns core (S672).

Deterministic, stdlib-only model of ECC's `cost-aware-llm-pipeline` skill: a cost-aware LLM pipeline that routes models by complexity, tracks spend immutably, retries only transient errors, caches prompts, and respects budget limits The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (expensive_for_all, retry_all_errors, mutating_tracker, hardcoded_models, no_prompt_caching, no_budget_limit);
* ``CostAwareLLMPipelineReview`` / ``review_cost_aware_llm_pipeline_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_ROUTE", "AREA_TRACK", "AREA_RETRY", "AREA_CACHE", "AREA_BUDGET", "AREA_COMPOSE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "CostAwareLLMPipelineReview", "review_cost_aware_llm_pipeline_code", "format_review",
]

AREA_ROUTE = "model_routing"
AREA_TRACK = "spend_tracking"
AREA_RETRY = "retry_policy"
AREA_CACHE = "prompt_caching"
AREA_BUDGET = "budget_limit"
AREA_COMPOSE = "pipeline_composition"

PATTERN_AREAS: Dict[str, str] = {
    AREA_ROUTE: 'Model routing: route the model by task complexity thresholds',
    AREA_TRACK: 'Spend tracking: track cumulative spend with an immutable tracker',
    AREA_RETRY: 'Retry policy: retry only on transient errors with backoff',
    AREA_CACHE: 'Prompt caching: cache long system prompts with cache control',
    AREA_BUDGET: 'Budget limit: check the budget before processing a batch',
    AREA_COMPOSE: 'Pipeline composition: compose all four techniques in one function',
}

IDIOMS: Dict[str, str] = {
    AREA_ROUTE: 'Route the model by task complexity thresholds',
    AREA_TRACK: 'Track cumulative spend with an immutable tracker',
    AREA_RETRY: 'Retry only on transient errors with backoff',
    AREA_CACHE: 'Cache long system prompts with cache control',
    AREA_BUDGET: 'Check the budget before processing a batch',
    AREA_COMPOSE: 'Compose all four techniques in one pipeline function',
}

ANTI_PATTERNS: Dict[str, str] = {
    'expensive_for_all': 'Use the most expensive model for every request',
    'retry_all_errors': 'Retry on all errors including permanent ones',
    'mutating_tracker': 'Mutate cost tracking state across calls',
    'hardcoded_models': 'Hardcode model names throughout the codebase',
    'no_prompt_caching': 'Send repetitive system prompts uncached on every call',
    'no_budget_limit': 'Run batch processing without an explicit budget limit',
}

def _check_expensive_for_all(code: str) -> bool:
    if not re.search(r"the\ most\ expensive\ model\ used\ for\ every\ request", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodel\ routed\ by\ task\ complexity\ thresholds\b", code, re.IGNORECASE)

def _check_retry_all_errors(code: str) -> bool:
    if not re.search(r"retries\ attempted\ on\ all\ errors\ including\ permanent\ ones", code, re.IGNORECASE):
        return False
    return not re.search(r"\bretries\ limited\ to\ transient\ errors\ only\b", code, re.IGNORECASE)

def _check_mutating_tracker(code: str) -> bool:
    if not re.search(r"cost\ tracking\ state\ mutated\ across\ calls", code, re.IGNORECASE):
        return False
    return not re.search(r"\bcost\ tracking\ immutable\ with\ frozen\ dataclasses\b", code, re.IGNORECASE)

def _check_hardcoded_models(code: str) -> bool:
    if not re.search(r"model\ names\ hardcoded\ throughout\ the\ codebase", code, re.IGNORECASE):
        return False
    return not re.search(r"\bmodel\ names\ centralized\ in\ constants\ or\ config\b", code, re.IGNORECASE)

def _check_no_prompt_caching(code: str) -> bool:
    if not re.search(r"repetitive\ system\ prompts\ sent\ uncached\ on\ every\ call", code, re.IGNORECASE):
        return False
    return not re.search(r"\blong\ system\ prompts\ cached\ with\ cache\ control\b", code, re.IGNORECASE)

def _check_no_budget_limit(code: str) -> bool:
    if not re.search(r"batch\ processing\ run\ without\ an\ explicit\ budget\ limit", code, re.IGNORECASE):
        return False
    return not re.search(r"\bexplicit\ budget\ limits\ set\ before\ batch\ processing\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'expensive_for_all': _check_expensive_for_all,
    'retry_all_errors': _check_retry_all_errors,
    'mutating_tracker': _check_mutating_tracker,
    'hardcoded_models': _check_hardcoded_models,
    'no_prompt_caching': _check_no_prompt_caching,
    'no_budget_limit': _check_no_budget_limit
}

_CLASSIFY_SIGNALS = {
    AREA_ROUTE: ['complexity thresholds', 'by task complexity'],
    AREA_TRACK: ['immutable tracker', 'cumulative spend'],
    AREA_RETRY: ['transient errors', 'with backoff'],
    AREA_CACHE: ['cache control', 'prompts cached'],
    AREA_BUDGET: ['budget before', 'explicit budget'],
    AREA_COMPOSE: ['four techniques', 'one pipeline'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_ROUTE, AREA_TRACK, AREA_RETRY, AREA_CACHE, AREA_BUDGET, AREA_COMPOSE):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_ROUTE


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_ROUTE])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class CostAwareLLMPipelineReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_cost_aware_llm_pipeline_code(code: str) -> CostAwareLLMPipelineReview:
    area = classify_pattern_area(code)
    return CostAwareLLMPipelineReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: CostAwareLLMPipelineReview) -> str:
    lines = ["# Cost-Aware LLM Pipeline Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
