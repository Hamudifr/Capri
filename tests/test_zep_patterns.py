"""Tests for the zep patterns core (S815)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.zep_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.zep_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.zep_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.zep_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.zep_patterns import detect_anti_pattern
    cases = {
        "memory_without_governance": ("memory without governance is stored in the graph", "memory governed by policy is stored"),
        "stale_context": ("the context graph serves stale context to agents", "the knowledge updated nightly serves agents"),
        "fact_without_source": ("a fact without a source is stored", "a fact has a source attached"),
        "session_leak": ("session memory leaks into long-term memory", "session scoped to the run is safe"),
        "unscoped_retrieval": ("retrieval without a scope returns everything", "retrieval scoped to the user returns results"),
        "orphan_skill": ("a skill never used is dead weight", "a skill used by agents is kept"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_zep_context_graph_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_context_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_context_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_session_memory_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_session_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_session_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_long_term_memory_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_long_term_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_long_term_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_user_memory_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_user_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_user_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_facts_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_facts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_facts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_skills_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_skills_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_skills_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_ingestion_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_ingestion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_ingestion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_anti_memory_without_governance_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_anti_memory_without_governance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_anti_memory_without_governance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_anti_stale_context_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_anti_stale_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_anti_stale_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_anti_fact_without_source_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_anti_fact_without_source_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_anti_fact_without_source_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_anti_session_leak_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_anti_session_leak_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_anti_session_leak_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_anti_unscoped_retrieval_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_anti_unscoped_retrieval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_anti_unscoped_retrieval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_zep_anti_orphan_skill_decision():
    import capri_runtime.zep_patterns as m
    r1 = m.zep_anti_orphan_skill_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.zep_anti_orphan_skill_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.zep_patterns import plan_context, format_plan, PATTERN_AREAS
    plan = plan_context("a context memory plan", scope="long-term", kind="relation", source="slack")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Zep Context Plan" in format_plan(plan)
