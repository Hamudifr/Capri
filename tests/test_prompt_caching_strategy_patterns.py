"""Tests for capri_runtime.prompt_caching_strategy_patterns (S553)."""

import dataclasses

import pytest

from capri_runtime.prompt_caching_strategy_patterns import (
    AREA_PREFIX, AREA_PROVIDER, AREA_MEASURE, AREA_INVALIDATE, AREA_BUDGET, AREA_THINKING,
    ANTI_PATTERNS, PATTERN_AREAS, PromptCachingStrategyReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_prompt_caching_strategy_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("stable prefix prefix", AREA_PREFIX),
    ("provider limits min cache", AREA_PROVIDER),
    ("cost impact measurement measure", AREA_MEASURE),
    ("cache invalidation invalidation", AREA_INVALIDATE),
    ("budget guidance spend", AREA_BUDGET),
    ("thinking reasoning cache order", AREA_THINKING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_prefix():
    assert classify_pattern_area("unrelated") == AREA_PREFIX


@pytest.mark.parametrize("area", [AREA_PREFIX, AREA_PROVIDER, AREA_MEASURE, AREA_INVALIDATE, AREA_BUDGET, AREA_THINKING])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_PREFIX)


@pytest.mark.parametrize("anti,code", [
    ("dynamic_prefix", "dynamic prefix cache"),
    ("unstable_prefix", "prefix unstable"),
    ("ignore_provider_limits", "ignore the provider min cache and ttl limits"),
    ("cache_no_measurement", "cache without measurement"),
    ("static_thinking", "treat provider thinking as statically cache-matchable"),
    ("no_budget_guidance", "no budget guidance"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "dynamic_prefix": "order the prompt so stable facts precede dynamic content",
        "unstable_prefix": "use a stable prefix with a stable ordering",
        "ignore_provider_limits": "account for the provider min cache and ttl limits",
        "cache_no_measurement": "measure the cached and uncached usage before and after",
        "static_thinking": "account for provider thinking before assuming cache order",
        "no_budget_guidance": "recommend cache settings from projected spend",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_prompt_caching_strategy_code("stable prefix prefix")
    assert isinstance(review, PromptCachingStrategyReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_BUDGET


def test_review_clean_code_no_anti_patterns():
    review = review_prompt_caching_strategy_code("order the prompt so stable facts precede dynamic content")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_prompt_caching_strategy_code("ignore the provider min cache and ttl limits")
    text = format_review(review)
    assert "Prompt Caching Strategy Review" in text
    assert review.area in text
    assert "ignore_provider_limits" in text


def test_prompt_caching_strategy_patterns_stable_prefix_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_stable_prefix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_stable_prefix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_provider_limits_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_provider_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_provider_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_cost_impact_measurement_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_cost_impact_measurement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_cost_impact_measurement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_cache_invalidation_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_cache_invalidation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_cache_invalidation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_budget_guidance_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_budget_guidance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_budget_guidance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_thinking_and_cache_order_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_thinking_and_cache_order_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_thinking_and_cache_order_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_anti_dynamic_prefix_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_anti_dynamic_prefix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_anti_dynamic_prefix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_anti_unstable_prefix_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_anti_unstable_prefix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_anti_unstable_prefix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_anti_ignore_provider_limits_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_anti_ignore_provider_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_anti_ignore_provider_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_anti_cache_no_measurement_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_anti_cache_no_measurement_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_anti_cache_no_measurement_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_anti_static_thinking_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_anti_static_thinking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_anti_static_thinking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_prompt_caching_strategy_patterns_anti_no_budget_guidance_decision():
    import capri_runtime.prompt_caching_strategy_patterns as m
    r1 = m.prompt_caching_strategy_patterns_anti_no_budget_guidance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.prompt_caching_strategy_patterns_anti_no_budget_guidance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
