"""Tests for the meilisearch patterns core (S815)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.meilisearch_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.meilisearch_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.meilisearch_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.meilisearch_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.meilisearch_patterns import detect_anti_pattern
    cases = {
        "searchable_index": ("an index without a searchable attribute is broken", "a searchable attribute set on the index"),
        "ranking_misconfiguration": ("ranking rules misconfigured ruin relevance", "ranking configured explicitly orders results"),
        "facet_overload": ("too many facets make counts noisy", "facets trimmed to a short list are clean"),
        "synonym_collision": ("a synonym mapping collides and merges terms", "synonyms disjoint keep terms distinct"),
        "filter_without_attribute": ("a filter on non-filterable attributes fails", "a filterable attribute set enables filtering"),
        "stale_index": ("the index lags behind documents after a sync gap", "the index synced nightly is current"),
        "unbounded_search": ("a search without a limit returns everything", "a search limited to twenty results is bounded"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_meilisearch_index_management_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_index_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_index_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_search_ranking_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_search_ranking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_search_ranking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_facets_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_facets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_facets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_synonyms_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_synonyms_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_synonyms_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_filterable_attributes_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_filterable_attributes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_filterable_attributes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_sorting_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_sorting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_sorting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_indexing_pipeline_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_indexing_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_indexing_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_searchable_index_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_searchable_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_searchable_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_ranking_misconfiguration_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_ranking_misconfiguration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_ranking_misconfiguration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_facet_overload_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_facet_overload_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_facet_overload_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_synonym_collision_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_synonym_collision_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_synonym_collision_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_filter_without_attribute_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_filter_without_attribute_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_filter_without_attribute_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_stale_index_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_stale_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_stale_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_meilisearch_anti_unbounded_search_decision():
    import capri_runtime.meilisearch_patterns as m
    r1 = m.meilisearch_anti_unbounded_search_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.meilisearch_anti_unbounded_search_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.meilisearch_patterns import plan_search, format_plan, PATTERN_AREAS
    plan = plan_search("a search index", rule="typo", facet="numeric", synonym="bidirectional", sort="asc")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Meilisearch Plan" in format_plan(plan)
