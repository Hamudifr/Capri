"""Tests for the langchain patterns core (S814)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.langchain_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.langchain_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.langchain_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.langchain_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_langchain_agents_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_agents_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_agents_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_chains_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_chains_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_chains_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_tools_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_tools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_tools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_memory_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_retrievers_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_retrievers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_retrievers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_prompts_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_prompts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_prompts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_vectorstores_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_vectorstores_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_vectorstores_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_anti_ungrounded_chain_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_anti_ungrounded_chain_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_anti_ungrounded_chain_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_anti_tool_without_schema_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_anti_tool_without_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_anti_tool_without_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_anti_memory_leak_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_anti_memory_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_anti_memory_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_anti_retriever_without_rerank_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_anti_retriever_without_rerank_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_anti_retriever_without_rerank_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_langchain_anti_prompt_injection_decision():
    import capri_runtime.langchain_patterns as m
    r1 = m.langchain_anti_prompt_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.langchain_anti_prompt_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2

