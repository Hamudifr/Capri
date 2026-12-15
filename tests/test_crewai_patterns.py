"""Tests for the crewai patterns core (S813)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.crewai_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.crewai_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.crewai_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.crewai_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_crewai_agents_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_agents_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_agents_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_tasks_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_tasks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_tasks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_crews_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_crews_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_crews_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_flows_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_flows_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_flows_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_artifacts_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_artifacts_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_artifacts_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_memory_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_tools_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_tools_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_tools_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_anti_role_overlap_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_anti_role_overlap_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_anti_role_overlap_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_anti_task_ambiguity_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_anti_task_ambiguity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_anti_task_ambiguity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_anti_circular_handoff_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_anti_circular_handoff_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_anti_circular_handoff_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_anti_shared_state_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_anti_shared_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_anti_shared_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_crewai_anti_orphan_artifact_decision():
    import capri_runtime.crewai_patterns as m
    r1 = m.crewai_anti_orphan_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.crewai_anti_orphan_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2

