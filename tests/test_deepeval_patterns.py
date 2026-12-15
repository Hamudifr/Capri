"""Tests for the deepeval patterns core (S813)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.deepeval_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.deepeval_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.deepeval_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.deepeval_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_deepeval_accuracy_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_accuracy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_accuracy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_relevancy_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_relevancy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_relevancy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_faithfulness_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_faithfulness_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_faithfulness_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_safety_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_safety_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_safety_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_agent_tool_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_agent_tool_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_agent_tool_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_conversation_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_conversation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_conversation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_summarization_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_summarization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_summarization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_anti_flaky_test_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_anti_flaky_test_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_anti_flaky_test_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_anti_metric_misuse_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_anti_metric_misuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_anti_metric_misuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_anti_ungrounded_eval_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_anti_ungrounded_eval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_anti_ungrounded_eval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_anti_overfit_dataset_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_anti_overfit_dataset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_anti_overfit_dataset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deepeval_anti_missing_baseline_decision():
    import capri_runtime.deepeval_patterns as m
    r1 = m.deepeval_anti_missing_baseline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deepeval_anti_missing_baseline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2

