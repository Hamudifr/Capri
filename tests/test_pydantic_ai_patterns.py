"""Tests for the Pydantic AI patterns core (S770)."""
import pytest

import capri_runtime.pydantic_ai_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_TOOLS, m.AREA_OUTPUT, m.AREA_RETRIES,
        m.AREA_FALLBACK, m.AREA_SIGNATURE, m.AREA_DURABLE,
    }


def test_classify_pattern_area_fallback():
    assert m.classify_pattern_area("how should I set a model fallback chain?") == m.AREA_FALLBACK


def test_classify_pattern_area_durable():
    assert m.classify_pattern_area("make this run resumable after a crash") == m.AREA_DURABLE


def test_classify_pattern_area_retries():
    assert m.classify_pattern_area("set a retry budget with backoff") == m.AREA_RETRIES


def test_classify_pattern_area_output():
    assert m.classify_pattern_area("pick an output mode for structured results") == m.AREA_OUTPUT


def test_classify_pattern_area_signature():
    assert m.classify_pattern_area("generate a function signature from json schema") == m.AREA_SIGNATURE


def test_classify_pattern_area_tools_default():
    assert m.classify_pattern_area("a tool with RunContext") == m.AREA_TOOLS
    assert m.classify_pattern_area("anything unclassified") == m.AREA_TOOLS


def test_select_idiom():
    assert m.select_idiom(m.AREA_FALLBACK) == m.IDIOMS[m.AREA_FALLBACK]


def test_detect_anti_pattern_fallback_missing():
    hits = m.detect_anti_pattern("a model call with no fallback chain fails the run")
    assert "fallback_missing" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a fallback chain configured with fallback_on")
    assert "fallback_missing" not in hits


def test_detect_anti_pattern_retry_unbounded():
    hits = m.detect_anti_pattern("retry with no budget loops forever")
    assert "retry_unbounded" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("a typed tool with a docstring and bounded retry budget")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_tool_kind_runcontext():
    assert m.tool_kind("def f(ctx: RunContext, x: str)") == "runcontext"


def test_tool_kind_output():
    assert m.tool_kind("ToolOutput(max_retries=3)") == "output"


def test_tool_kind_mcp():
    assert m.tool_kind("an mcp tool") == "mcp"


def test_tool_kind_function():
    assert m.tool_kind("@tool def f(x): ...") == "function"


def test_output_mode_native():
    result = m.output_mode_decision("TypedDict")
    assert result["mode"] == "native"


def test_output_mode_text():
    result = m.output_mode_decision("str")
    assert result["mode"] == "text"


def test_output_mode_tool():
    result = m.output_mode_decision("tool output")
    assert result["mode"] == "tool"


def test_retry_budget_bounded():
    result = m.retry_budget(3, 2)
    assert result["bounded"] is True
    assert result["tools"] == 3
    assert result["output"] == 2


def test_retry_budget_unbounded():
    result = m.retry_budget(99, 2)
    assert result["bounded"] is False


def test_fallback_chain():
    result = m.fallback_chain_decision(["gpt", "claude"], ["ModelAPIError"])
    assert result["primary"] == "gpt"
    assert result["fallbacks"] == ["claude"]
    assert result["has_predicates"] is True
    assert result["exhausted_raises"] is True


def test_fallback_chain_none():
    result = m.fallback_chain_decision([])
    assert result["primary"] is None
    assert result["has_predicates"] is False


def test_signature_type_expr_literal():
    assert m.signature_type_expr("Literal['a','b']") == "literal"


def test_signature_type_expr_generic():
    assert m.signature_type_expr("list[int]") == "generic"


def test_signature_type_expr_union():
    assert m.signature_type_expr("int | str") == "union"


def test_signature_type_expr_simple():
    assert m.signature_type_expr("str") == "simple"


def test_durable_backend_temporal():
    result = m.durable_backend_decision("must survive crashes")
    assert result["needs_backend"] is True
    assert result["backend"] == "temporal"


def test_durable_backend_none():
    result = m.durable_backend_decision("short-lived")
    assert result["needs_backend"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_pydantic_ai_code("set a model fallback chain")
    assert review.area == m.AREA_FALLBACK
    text = m.format_review(review)
    assert "fallback" in text
    assert "idiom" in text


# --- deepened distillations (S792) ------------------------------------

def test_strict_mode_on():
    assert m.strict_mode_decision(True)["strict"] is True


def test_strict_mode_off():
    assert m.strict_mode_decision(False)["strict"] is False


def test_dependency_injected():
    assert m.dependency_decision(True)["injected"] is True


def test_dependency_not_injected():
    assert m.dependency_decision(False)["injected"] is False


def test_retry_strategy_exponential():
    assert m.retry_strategy_decision("exponential backoff")["retry_strategy"] == "exponential"


def test_retry_strategy_fixed():
    assert m.retry_strategy_decision("fixed wait")["retry_strategy"] == "fixed"


def test_retry_strategy_none():
    assert m.retry_strategy_decision("none")["retry_strategy"] == "none"


# --- deepened-further distillations (S798) --------------------------

def test_tool_schema_declared():
    assert m.tool_schema_decision(True)["schema_declared"] is True


def test_tool_schema_missing():
    assert m.tool_schema_decision(False)["schema_declared"] is False


def test_deferred_tool_on():
    assert m.deferred_tool_decision(True)["deferred"] is True


def test_deferred_tool_off():
    assert m.deferred_tool_decision(False)["deferred"] is False


def test_output_validation_on():
    assert m.output_validation_decision(True)["validated"] is True


def test_output_validation_off():
    assert m.output_validation_decision(False)["validated"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_fallback_predicate_output():
    assert m.fallback_predicate_decision("output validation")["fallback_predicate"] == "output"


def test_fallback_predicate_exception():
    assert m.fallback_predicate_decision("exception")["fallback_predicate"] == "exception"


def test_retry_after_respected():
    assert m.retry_after_decision(True)["respected"] is True


def test_retry_after_ignored():
    assert m.retry_after_decision(False)["respected"] is False


def test_attempt_log_on():
    assert m.attempt_log_decision(True)["logged"] is True


def test_attempt_log_off():
    assert m.attempt_log_decision(False)["logged"] is False


# --- Anvil standard top-up (S800) -----------------

def test_result_model():
    assert m.result_model_decision(True)["validated"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_tool_namespace():
    assert m.tool_namespace_decision(True)["namespaced"] is True


def test_tool_namespace_off():
    assert m.tool_namespace_decision(False)["namespaced"] is False


def test_output_stream():
    assert m.output_stream_decision(True)["streamed"] is True


def test_strict_schema():
    assert m.strict_schema_decision(True)["strict"] is True


def test_strict_schema_off():
    assert m.strict_schema_decision(False)["strict"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_retry_wait_decision():
    assert m.retry_wait_decision(True)["wait_after"] is True

def test_retry_wait_decision_off():
    assert m.retry_wait_decision(False)["wait_after"] is False

def test_function_signature_decision():
    assert m.function_signature_decision(True)["explicit_signature"] is True

def test_function_signature_decision_off():
    assert m.function_signature_decision(False)["explicit_signature"] is False

def test_fallback_rejection_decision():
    assert m.fallback_rejection_decision(True)["rejected"] is True

def test_fallback_rejection_decision_off():
    assert m.fallback_rejection_decision(False)["rejected"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_output_kind_decision():
    result = m.output_kind_decision("sample")
    assert result["kind"] == "sample"
    assert "reason" in result

def test_output_kind_decision_default():
    result = m.output_kind_decision("unknown_xyz")
    assert result["kind"] == "unknown_xyz"
    assert "reason" in result

def test_tool_definition_decision():
    assert m.tool_definition_decision(True)["defined"] is True

def test_tool_definition_decision_off():
    assert m.tool_definition_decision(False)["defined"] is False

def test_choice_output_decision():
    assert m.choice_output_decision(True)["restricted"] is True

def test_choice_output_decision_off():
    assert m.choice_output_decision(False)["restricted"] is False


def test_output_mode_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.output_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_fallback_chain_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.fallback_chain_decision(None, None)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fallback_chain_decision(None, None)
    assert isinstance(r2, dict) and "reason" in r2


def test_durable_backend_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.durable_backend_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.durable_backend_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_strict_mode_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.strict_mode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strict_mode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dependency_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.dependency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dependency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_retry_strategy_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.retry_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retry_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_tool_schema_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.tool_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tool_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_deferred_tool_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.deferred_tool_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.deferred_tool_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_output_validation_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.output_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fallback_predicate_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.fallback_predicate_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fallback_predicate_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_retry_after_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.retry_after_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retry_after_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_attempt_log_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.attempt_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.attempt_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_result_model_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.result_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.result_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tool_namespace_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.tool_namespace_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tool_namespace_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_output_stream_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.output_stream_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_stream_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_strict_schema_decision():
    import capri_runtime.pydantic_ai_patterns as m
    r1 = m.strict_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.strict_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
