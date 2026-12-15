"""Tests for the ollama patterns core (S816)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.ollama_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.ollama_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.ollama_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.ollama_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.ollama_patterns import detect_anti_pattern
    cases = {
        "unmanaged_model": ("the runtime serves an unmanaged model with no version tag", "the runtime serves a model managed with version tags"),
        "blocking_inference": ("the client issues blocking inference and waits for the full reply", "the client uses inference streamed token by token"),
        "oversized_context": ("the request sends an oversized context past the window", "the request keeps context bounded within the window"),
        "missing_auth": ("the runtime api exposed without authentication on the port", "the runtime keeps auth enabled on the port"),
        "stale_model": ("the runtime runs a model is stale and lags the library", "the runtime keeps the model up to date with the library"),
        "unbounded_request": ("the client sends a request without a timeout and may hang", "the client sends a request with a timeout set"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_ollama_model_management_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_model_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_model_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_inference_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_inference_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_inference_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_streaming_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_streaming_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_streaming_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_api_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_api_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_api_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_modelfile_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_modelfile_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_modelfile_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_backends_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_backends_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_backends_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_integrations_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_integrations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_integrations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_anti_unmanaged_model_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_anti_unmanaged_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_anti_unmanaged_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_anti_blocking_inference_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_anti_blocking_inference_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_anti_blocking_inference_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_anti_oversized_context_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_anti_oversized_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_anti_oversized_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_anti_missing_auth_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_anti_missing_auth_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_anti_missing_auth_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_anti_stale_model_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_anti_stale_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_anti_stale_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ollama_anti_unbounded_request_decision():
    import capri_runtime.ollama_patterns as m
    r1 = m.ollama_anti_unbounded_request_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ollama_anti_unbounded_request_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.ollama_patterns import plan_runtime, format_plan, PATTERN_AREAS
    plan = plan_runtime("a local model run", op="pull", mode="chat", stream="tokens", api="chat", modelfile="parameter", backend="gpu", integration="openai")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Ollama Runtime Plan" in format_plan(plan)
