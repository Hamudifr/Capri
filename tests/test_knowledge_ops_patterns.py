"""Tests for capri_runtime.knowledge_ops_patterns (S490)."""

import dataclasses

import pytest

from capri_runtime.knowledge_ops_patterns import (
    AREA_SOURCE, AREA_LOCAL, AREA_GRAPH, AREA_REPO, AREA_EXTERNAL, AREA_ARCHIVE,
    ANTI_PATTERNS, PATTERN_AREAS, KnowledgeOpsReview, classify_pattern_area,
    detect_anti_pattern, format_review, review_knowledge_ops_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("source store", AREA_SOURCE),
    ("local memory", AREA_LOCAL),
    ("memory graph", AREA_GRAPH),
    ("knowledge repo", AREA_REPO),
    ("external store", AREA_EXTERNAL),
    ("local archive", AREA_ARCHIVE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_source():
    assert classify_pattern_area("unrelated") == AREA_SOURCE


@pytest.mark.parametrize("area", [AREA_SOURCE, AREA_LOCAL, AREA_GRAPH, AREA_REPO, AREA_EXTERNAL, AREA_ARCHIVE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_one_store():
    code = "store all knowledge in one store\n"
    assert "one_store" in detect_anti_pattern(code)


def test_detect_no_layer():
    code = "capture new knowledge immediately with no structure\n"
    assert "no_layer" in detect_anti_pattern(code)


def test_detect_no_dedupe():
    code = "save the knowledge snippet immediately\n"
    assert "no_dedupe" in detect_anti_pattern(code)


def test_detect_no_redaction():
    code = "store the secret token in the memory\n"
    assert "no_redaction" in detect_anti_pattern(code)


def test_detect_no_routing():
    code = "save the user preference to memory\n"
    assert "no_routing" in detect_anti_pattern(code)


def test_detect_no_index():
    code = "archive the store for later recall\n"
    assert "no_index" in detect_anti_pattern(code)


def test_detect_full_dump():
    code = "dump a full snapshot of all memory\n"
    assert "full_dump" in detect_anti_pattern(code)


def test_detect_clean():
    code = "route to layers; dedupe; redact secrets; index entries\n"
    assert detect_anti_pattern(code) == []


def test_review_is_frozen_dataclass():
    review = review_knowledge_ops_code("memory graph")
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"
    assert review.area == AREA_GRAPH
    assert review.anti_patterns == ()


def test_format_review_renders_fields():
    review = review_knowledge_ops_code("source store")
    text = format_review(review)
    assert "# Knowledge Ops Review" in text
    assert f"area: {AREA_SOURCE}" in text
    assert "idiom:" in text


def test_knowledge_ops_patterns_source_store_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_source_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_source_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_local_memory_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_local_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_local_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_memory_graph_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_memory_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_memory_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_knowledge_repo_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_knowledge_repo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_knowledge_repo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_external_store_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_external_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_external_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_local_archive_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_local_archive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_local_archive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_one_store_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_one_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_one_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_no_layer_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_no_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_no_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_no_dedupe_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_no_dedupe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_no_dedupe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_no_redaction_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_no_redaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_no_redaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_no_routing_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_no_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_no_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_no_index_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_no_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_no_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_knowledge_ops_patterns_anti_full_dump_decision():
    import capri_runtime.knowledge_ops_patterns as m
    r1 = m.knowledge_ops_patterns_anti_full_dump_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.knowledge_ops_patterns_anti_full_dump_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
