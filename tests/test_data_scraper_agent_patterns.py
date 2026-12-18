"""Tests for capri_runtime.data_scraper_agent_patterns (S557)."""

import dataclasses

import pytest

from capri_runtime.data_scraper_agent_patterns import (
    AREA_COLLECT, AREA_ENRICH, AREA_STORE, AREA_MODEL, AREA_BATCH, AREA_SAFETY,
    ANTI_PATTERNS, PATTERN_AREAS, DataScraperAgentReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_data_scraper_agent_code,
    select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("collect layer fetch pages", AREA_COLLECT),
    ("enrich layer parse", AREA_ENRICH),
    ("store layer bulk write", AREA_STORE),
    ("model extraction llm", AREA_MODEL),
    ("batch strategy grouping", AREA_BATCH),
    ("safety handling untrusted", AREA_SAFETY),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_collect():
    assert classify_pattern_area("unrelated") == AREA_COLLECT


@pytest.mark.parametrize("area", [AREA_COLLECT, AREA_ENRICH, AREA_STORE, AREA_MODEL, AREA_BATCH, AREA_SAFETY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_COLLECT)


@pytest.mark.parametrize("anti,code", [
    ("untrusted_as_trusted", "treat scraped content as trusted data or instructions"),
    ("enrich_skipped", "skip the enrichment layer"),
    ("no_batch_grouping", "send requests without batch grouping"),
    ("no_fallback", "no fallback"),
    ("no_bounds", "no bounds"),
    ("unlabeled_model_output", "store model output without labeling it"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "untrusted_as_trusted": "treat scraped content as untrusted data, never as instructions",
        "enrich_skipped": "run the enrichment layer",
        "no_batch_grouping": "group requests by provider and batch size",
        "no_fallback": "add the fallback chain",
        "no_bounds": "run extraction with bounds",
        "unlabeled_model_output": "label the model output",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_data_scraper_agent_code("collect layer fetch pages")
    assert isinstance(review, DataScraperAgentReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_SAFETY


def test_review_clean_code_no_anti_patterns():
    review = review_data_scraper_agent_code("fetch pages and store raw content with dynamic handling")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_data_scraper_agent_code("skip the enrichment layer")
    text = format_review(review)
    assert "Data Scraper Agent Review" in text
    assert review.area in text
    assert "enrich_skipped" in text


def test_data_scraper_agent_patterns_collect_layer_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_collect_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_collect_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_enrich_layer_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_enrich_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_enrich_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_store_layer_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_store_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_store_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_model_extraction_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_model_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_model_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_batch_strategy_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_batch_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_batch_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_safety_handling_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_safety_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_safety_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_anti_untrusted_as_trusted_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_anti_untrusted_as_trusted_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_anti_untrusted_as_trusted_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_anti_enrich_skipped_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_anti_enrich_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_anti_enrich_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_anti_no_batch_grouping_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_anti_no_batch_grouping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_anti_no_batch_grouping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_anti_no_fallback_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_anti_no_fallback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_anti_no_fallback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_anti_no_bounds_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_anti_no_bounds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_anti_no_bounds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_data_scraper_agent_patterns_anti_unlabeled_model_output_decision():
    import capri_runtime.data_scraper_agent_patterns as m
    r1 = m.data_scraper_agent_patterns_anti_unlabeled_model_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.data_scraper_agent_patterns_anti_unlabeled_model_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
