"""Prompt Caching Strategy patterns core (S553).

Deterministic, stdlib-only model of ECC's `prompt-caching-strategy`
skill: prompt-cache optimization workflow for LLM-assisted coding
systems — stable-prefix design, prefix-match accounting across
OpenAI, Claude, and Gemini, cost-impact measurement, cache invalidation
awareness, and budget guidance. The adoptable deterministic core is
the **classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> caching area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (dynamic prefix, unstable prefix, ignore provider
  limits, cache without measurement, static thinking, no budget
  guidance);
* ``PromptCachingStrategyReview`` / ``review_prompt_caching_strategy_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_PREFIX", "AREA_PROVIDER", "AREA_MEASURE", "AREA_INVALIDATE", "AREA_BUDGET", "AREA_THINKING",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "PromptCachingStrategyReview", "review_prompt_caching_strategy_code", "format_review",
"prompt_caching_strategy_patterns_stable_prefix_decision", "prompt_caching_strategy_patterns_provider_limits_decision", "prompt_caching_strategy_patterns_cost_impact_measurement_decision", "prompt_caching_strategy_patterns_cache_invalidation_decision", "prompt_caching_strategy_patterns_budget_guidance_decision", "prompt_caching_strategy_patterns_thinking_and_cache_order_decision", "prompt_caching_strategy_patterns_anti_dynamic_prefix_decision", "prompt_caching_strategy_patterns_anti_unstable_prefix_decision", "prompt_caching_strategy_patterns_anti_ignore_provider_limits_decision", "prompt_caching_strategy_patterns_anti_cache_no_measurement_decision", "prompt_caching_strategy_patterns_anti_static_thinking_decision", "prompt_caching_strategy_patterns_anti_no_budget_guidance_decision", ]

AREA_PREFIX = "stable_prefix"
AREA_PROVIDER = "provider_limits"
AREA_MEASURE = "cost_impact_measurement"
AREA_INVALIDATE = "cache_invalidation"
AREA_BUDGET = "budget_guidance"
AREA_THINKING = "thinking_and_cache_order"

PATTERN_AREAS: Dict[str, str] = {
    AREA_PREFIX: "Stable prefix: facts, rules, conventions, and tool guidance ordered so the stable block sits first",
    AREA_PROVIDER: "Provider limits: min cache size, TTL, write-cost accounting per provider",
    AREA_MEASURE: "Cost-impact measurement: measure cached and uncached usage before and after changes",
    AREA_INVALIDATE: "Cache invalidation: system-prompt and runtime changes break the prefix",
    AREA_BUDGET: "Budget guidance: recommend cache settings based on usage and projected spend",
    AREA_THINKING: "Thinking and cache order: provider thinking does not necessarily match cache limits",
}

IDIOMS: Dict[str, str] = {
    AREA_PREFIX: "Order the prompt so stable facts and rules precede unstable content",
    AREA_PROVIDER: "Account for provider min cache size, TTL, and write costs",
    AREA_MEASURE: "Measure cached and uncached usage before and after changes",
    AREA_INVALIDATE: "Treat system-prompt and runtime changes as cache breakers",
    AREA_BUDGET: "Recommend cache settings from usage and projected spend",
    AREA_THINKING: "Account for provider thinking before assuming cache ordering",
}


def _dynamic_prefix(code: str) -> bool:
    return bool(re.search(r"(?i)(prefix|cache)", code)) and bool(
        re.search(r"(?i)(dynamic.*prefix.*cache|prefix.*dynamic.*unstable|dynamic.*prefix.*for.*cache)", code)
    ) and not bool(re.search(r"(?i)(stable.*prefix|stable.*cache)", code))


def _unstable_prefix(code: str) -> bool:
    return bool(re.search(r"(?i)(prefix)", code)) and bool(
        re.search(r"(?i)(unstable.*prefix|prefix.*unstable|prefix.*without.*stable.*order)", code)
    ) and not bool(re.search(r"(?i)(stable.*prefix|stable.*order)", code))


def _ignore_provider_limits(code: str) -> bool:
    return bool(re.search(r"(?i)(provider|min.*cache|ttl|limit)", code)) and bool(
        re.search(r"(?i)(ignore.*provider.*limit|provider.*limit.*ignored|min.*cache.*ignored|ttl.*ignored)", code)
    ) and not bool(re.search(r"(?i)(account.*provider.*limit|respect.*provider.*limit|min.*cache.*checked)", code))


def _cache_no_measurement(code: str) -> bool:
    return bool(re.search(r"(?i)(cache|cost)", code)) and bool(
        re.search(r"(?i)(cache.*without.*measurement|cache.*without.*measure|no.*measurement.*cache)", code)
    ) and not bool(re.search(r"(?i)(measure.*the.*cache|measure.*before.*after)", code))


def _static_thinking(code: str) -> bool:
    return bool(re.search(r"(?i)(thinking|reasoning)", code)) and bool(
        re.search(r"(?i)(treat.*thinking.*as.*static|thinking.*static.*cache|reasoning.*static.*match)", code)
    ) and not bool(re.search(r"(?i)(thinking.*variable|thinking.*does.*not.*match|account.*thinking)", code))


def _no_budget_guidance(code: str) -> bool:
    return bool(re.search(r"(?i)(budget|spend|guidance)", code)) and bool(
        re.search(r"(?i)(no.*budget.*guidance|budget.*guidance.*omitted|no.*spend.*guidance)", code)
    ) and not bool(re.search(r"(?i)(budget.*guidance.*provided|spend.*guidance.*provided|projected.*spend)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "dynamic_prefix": "Designing a cache prefix around dynamic content",
    "unstable_prefix": "Using an unstable prefix without a stable ordering",
    "ignore_provider_limits": "Ignoring provider min-cache, TTL, or write limits",
    "cache_no_measurement": "Caching without measuring cost impact",
    "static_thinking": "Treating provider thinking as statically cache-matchable",
    "no_budget_guidance": "Omitting budget guidance for cache settings",
}
_ANTI_CHECKS = {
    "dynamic_prefix": _dynamic_prefix,
    "unstable_prefix": _unstable_prefix,
    "ignore_provider_limits": _ignore_provider_limits,
    "cache_no_measurement": _cache_no_measurement,
    "static_thinking": _static_thinking,
    "no_budget_guidance": _no_budget_guidance,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_PREFIX: ("stable prefix", "prefix", "cache prefix", "unstable"),
        AREA_PROVIDER: ("provider limits", "min cache", "ttl", "provider"),
        AREA_MEASURE: ("cost impact measurement", "measure", "cost", "usage"),
        AREA_INVALIDATE: ("cache invalidation", "invalidation", "system prompt change"),
        AREA_BUDGET: ("budget guidance", "budget", "spend"),
        AREA_THINKING: ("thinking", "reasoning", "cache order"),
    }
    for area in (AREA_PREFIX, AREA_PROVIDER, AREA_MEASURE, AREA_INVALIDATE, AREA_BUDGET, AREA_THINKING):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_PREFIX


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_PREFIX])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


def prompt_caching_strategy_patterns_stable_prefix_decision(ok: bool) -> dict:
    """Decide the stable_prefix decision.

    Grounded in the prompt_caching_strategy_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"stable_prefix": bool, "reason": str}``.
    """
    if ok:
        return {"stable_prefix": True, "reason": "Order the prompt so stable facts and rules precede unstable content"}
    return {"stable_prefix": False, "reason": "the stable_prefix idiom is not satisfied"}
def prompt_caching_strategy_patterns_provider_limits_decision(ok: bool) -> dict:
    """Decide the provider_limits decision.

    Grounded in the prompt_caching_strategy_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"provider_limits": bool, "reason": str}``.
    """
    if ok:
        return {"provider_limits": True, "reason": "Account for provider min cache size, TTL, and write costs"}
    return {"provider_limits": False, "reason": "the provider_limits idiom is not satisfied"}
def prompt_caching_strategy_patterns_cost_impact_measurement_decision(ok: bool) -> dict:
    """Decide the cost_impact_measurement decision.

    Grounded in the prompt_caching_strategy_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cost_impact_measurement": bool, "reason": str}``.
    """
    if ok:
        return {"cost_impact_measurement": True, "reason": "Measure cached and uncached usage before and after changes"}
    return {"cost_impact_measurement": False, "reason": "the cost_impact_measurement idiom is not satisfied"}
def prompt_caching_strategy_patterns_cache_invalidation_decision(ok: bool) -> dict:
    """Decide the cache_invalidation decision.

    Grounded in the prompt_caching_strategy_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"cache_invalidation": bool, "reason": str}``.
    """
    if ok:
        return {"cache_invalidation": True, "reason": "Treat system-prompt and runtime changes as cache breakers"}
    return {"cache_invalidation": False, "reason": "the cache_invalidation idiom is not satisfied"}
def prompt_caching_strategy_patterns_budget_guidance_decision(ok: bool) -> dict:
    """Decide the budget_guidance decision.

    Grounded in the prompt_caching_strategy_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"budget_guidance": bool, "reason": str}``.
    """
    if ok:
        return {"budget_guidance": True, "reason": "Recommend cache settings from usage and projected spend"}
    return {"budget_guidance": False, "reason": "the budget_guidance idiom is not satisfied"}
def prompt_caching_strategy_patterns_thinking_and_cache_order_decision(ok: bool) -> dict:
    """Decide the thinking_and_cache_order decision.

    Grounded in the prompt_caching_strategy_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"thinking_and_cache_order": bool, "reason": str}``.
    """
    if ok:
        return {"thinking_and_cache_order": True, "reason": "Account for provider thinking before assuming cache ordering"}
    return {"thinking_and_cache_order": False, "reason": "the thinking_and_cache_order idiom is not satisfied"}
def prompt_caching_strategy_patterns_anti_dynamic_prefix_decision(clean: bool) -> dict:
    """Decide the prompt_caching_strategy_patterns anti-dynamic_prefix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Designing a cache prefix around dynamic content"}
    return {"clean": False, "reason": "anti-pattern present: Designing a cache prefix around dynamic content"}
def prompt_caching_strategy_patterns_anti_unstable_prefix_decision(clean: bool) -> dict:
    """Decide the prompt_caching_strategy_patterns anti-unstable_prefix decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using an unstable prefix without a stable ordering"}
    return {"clean": False, "reason": "anti-pattern present: Using an unstable prefix without a stable ordering"}
def prompt_caching_strategy_patterns_anti_ignore_provider_limits_decision(clean: bool) -> dict:
    """Decide the prompt_caching_strategy_patterns anti-ignore_provider_limits decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Ignoring provider min-cache, TTL, or write limits"}
    return {"clean": False, "reason": "anti-pattern present: Ignoring provider min-cache, TTL, or write limits"}
def prompt_caching_strategy_patterns_anti_cache_no_measurement_decision(clean: bool) -> dict:
    """Decide the prompt_caching_strategy_patterns anti-cache_no_measurement decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Caching without measuring cost impact"}
    return {"clean": False, "reason": "anti-pattern present: Caching without measuring cost impact"}
def prompt_caching_strategy_patterns_anti_static_thinking_decision(clean: bool) -> dict:
    """Decide the prompt_caching_strategy_patterns anti-static_thinking decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Treating provider thinking as statically cache-matchable"}
    return {"clean": False, "reason": "anti-pattern present: Treating provider thinking as statically cache-matchable"}
def prompt_caching_strategy_patterns_anti_no_budget_guidance_decision(clean: bool) -> dict:
    """Decide the prompt_caching_strategy_patterns anti-no_budget_guidance decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Omitting budget guidance for cache settings"}
    return {"clean": False, "reason": "anti-pattern present: Omitting budget guidance for cache settings"}


@dataclass(frozen=True)
class PromptCachingStrategyReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_prompt_caching_strategy_code(code: str) -> PromptCachingStrategyReview:
    area = classify_pattern_area(code)
    return PromptCachingStrategyReview(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: PromptCachingStrategyReview) -> str:
    lines = ["# Prompt Caching Strategy Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
