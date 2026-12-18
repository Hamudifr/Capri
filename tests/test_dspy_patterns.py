"""Tests for dspy_patterns."""

import pytest

from capri_runtime import dspy_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    assert len(m.PREDICTORS) == 7
    assert len(m.OPTIMIZERS) == 6
    for area in (
        m.AREA_SIGNATURE, m.AREA_PREDICT, m.AREA_TELEPROMPT,
        m.AREA_METRIC, m.AREA_EXAMPLE, m.AREA_PROGRAM,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_SIGNATURE", "AREA_PREDICT", "AREA_TELEPROMPT",
        "AREA_METRIC", "AREA_EXAMPLE", "AREA_PROGRAM",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area("Declare typed input/output fields with a signature.") == m.AREA_SIGNATURE
    assert m.classify_pattern_area("Pick the predictor module that matches the reasoning shape.") == m.AREA_PREDICT
    assert m.classify_pattern_area("Compile the student against a metric with a teleprompter.") == m.AREA_TELEPROMPT
    assert m.classify_pattern_area("Score with the metric that matches the output.") == m.AREA_METRIC
    assert m.classify_pattern_area("Build examples with explicit inputs and reference outputs.") == m.AREA_EXAMPLE
    assert m.classify_pattern_area("Compose predictors into a program and evaluate it.") == m.AREA_PROGRAM


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_PROGRAM


def test_select_idiom_by_area():
    for area in (
        m.AREA_SIGNATURE, m.AREA_PREDICT, m.AREA_TELEPROMPT,
        m.AREA_METRIC, m.AREA_EXAMPLE, m.AREA_PROGRAM,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_PROGRAM]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a signature with untyped or ambiguous fields", ["signature_untyped"]),
        ("hardcoding a brittle prompt instead of a signature", ["prompt_hardcoded"]),
        ("scoring with a metric that does not match the output", ["metric_mismatched"]),
        ("shipping a program without compiling it against a metric", ["program_uncompiled"]),
        ("a predictor with no demonstrations", ["demos_missing"]),
        ("a field whose direction is ambiguous", ["field_ambiguous"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("a signature declares typed fields") == []
    assert m.detect_anti_pattern("the program is compiled against a metric") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("the metric matches the output for the task") == []


def test_predictor_kind():
    assert m.predictor_kind("reason step by step before the answer") == "chain_of_thought"
    assert m.predictor_kind("interleave reasoning and tool actions") == "react"
    assert m.predictor_kind("iteratively improve a draft") == "refine"
    assert m.predictor_kind("sample n candidates and keep the best") == "best_of_n"
    assert m.predictor_kind("compare multiple reasoning chains") == "multi_chain_comparison"
    assert m.predictor_kind("run several predictors in parallel") == "parallel"


def test_predictor_kind_default():
    assert m.predictor_kind("a simple map from inputs to outputs") == "predict"


def test_optimizer_kind():
    assert m.optimizer_kind("generate labeled traces to teach the student") == "bootstrap"
    assert m.optimizer_kind("metric-guided instruction and demo search") == "mipro"
    assert m.optimizer_kind("reflective prompt evolution from feedback") == "gepa"
    assert m.optimizer_kind("search a space of candidate instructions") == "random_search"
    assert m.optimizer_kind("combine multiple compiled programs") == "ensemble"
    assert m.optimizer_kind("use the program as a baseline with no optimization") == "vanilla"


def test_optimizer_kind_default():
    assert m.optimizer_kind("some unspecified optimization") == "bootstrap"


def test_signature_fields_basic():
    result = m.signature_fields("question, context -> answer")
    assert result["inputs"] == ["question", "context"]
    assert result["outputs"] == ["answer"]
    assert result["instructions"] == ""


def test_signature_fields_with_instruction():
    result = m.signature_fields('question -> answer "Answer the question."')
    assert result["inputs"] == ["question"]
    assert result["outputs"] == ["answer"]
    assert result["instructions"] == "Answer the question."


def test_signature_fields_multiple_outputs():
    result = m.signature_fields("a, b -> c, d")
    assert result["inputs"] == ["a", "b"]
    assert result["outputs"] == ["c", "d"]


def test_signature_fields_typed():
    result = m.signature_fields("question: str, context: str -> answer: str")
    assert result["inputs"] == ["question", "context"]
    assert result["outputs"] == ["answer"]


def test_signature_fields_no_arrow():
    result = m.signature_fields("question, context")
    assert result["inputs"] == ["question", "context"]
    assert result["outputs"] == []


def test_field_direction():
    assert m.field_direction("question", "question, context -> answer") == "input"
    assert m.field_direction("answer", "question, context -> answer") == "output"


def test_field_direction_unknown():
    assert m.field_direction("other", "question, context -> answer") == "unknown"


def test_metric_kind():
    assert m.metric_kind("exact match against the reference") == "EM"
    assert m.metric_kind("token-level partial match overlap") == "F1"
    assert m.metric_kind("hotpotqa style scoring") == "HotPotF1"
    assert m.metric_kind("answer passage match") == "answer_match"


def test_metric_kind_default():
    assert m.metric_kind("some unspecified scoring") == "EM"


def test_optimize_decision_ready():
    result = m.optimize_decision(student=True, trainset=True, metric=True)
    assert result["should_compile"] is True
    assert result["missing"] == []


def test_optimize_decision_missing():
    result = m.optimize_decision(student=True, trainset=False, metric=True)
    assert result["should_compile"] is False
    assert "trainset" in result["missing"]
    assert "cannot compile" in result["decision"]


def test_optimize_decision_all_missing():
    result = m.optimize_decision(student=False, trainset=False, metric=False)
    assert result["should_compile"] is False
    assert set(result["missing"]) == {"student", "trainset", "metric"}


def test_review_dspy_code():
    text = "Declare typed input/output fields with a signature, not a hand-written prompt."
    review = m.review_dspy_code(text)
    assert review.area == m.AREA_SIGNATURE
    assert review.idiom == m.IDIOMS[m.AREA_SIGNATURE]
    assert review.anti_patterns == ()


def test_review_dspy_code_detects_anti():
    text = "hardcoding a brittle prompt instead of a signature"
    review = m.review_dspy_code(text)
    assert "prompt_hardcoded" in review.anti_patterns


def test_format_review():
    review = m.DSPyReview(
        area=m.AREA_TELEPROMPT,
        anti_patterns=("program_uncompiled",),
        idiom=m.IDIOMS[m.AREA_TELEPROMPT],
    )
    out = m.format_review(review)
    assert "DSPy Review" in out
    assert "area: teleprompt" in out
    assert "program_uncompiled" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.DSPyReview(area=m.AREA_METRIC, anti_patterns=(), idiom=m.IDIOMS[m.AREA_METRIC])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


# --- S766 deepening: scoring, field & validation-split distillations -------

def test_metric_score_em_exact():
    assert m.metric_score("EM", "Paris", ["paris"]) == 1.0


def test_metric_score_em_no_match():
    assert m.metric_score("EM", "Paris", ["Rome"]) == 0.0


def test_metric_score_em_max_over_refs():
    assert m.metric_score("EM", "the Eiffel Tower", ["Eiffel Tower", "Louvre"]) == 1.0


def test_metric_score_f1_full():
    assert m.metric_score("F1", "the Eiffel Tower", ["Eiffel Tower"]) == 1.0


def test_metric_score_f1_partial():
    assert abs(m.metric_score("F1", "the Eiffel Tower and Louvre", ["Eiffel Tower"]) - 0.6667) < 0.01


def test_metric_score_f1_no_overlap():
    assert m.metric_score("F1", "Paris", ["Rome"]) == 0.0


def test_metric_score_invalid_metric():
    try:
        m.metric_score("BLEU", "x", ["y"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_field_kind_input():
    result = m.field_kind("InputField[name: str]")
    assert result["kind"] == "input"
    assert result["deprecated"] == []


def test_field_kind_output_deprecated():
    result = m.field_kind("OutputField(desc=.., prefix=..)")
    assert result["kind"] == "output"
    assert "prefix" in result["deprecated"]


def test_field_kind_unknown():
    result = m.field_kind("some random text")
    assert result["kind"] == "unknown"


def test_validation_split_needed():
    result = m.validation_split_decision(100, has_valset=False, selects_on_validation=True)
    assert result["needs_valset"] is True


def test_validation_split_supplied():
    result = m.validation_split_decision(100, has_valset=True, selects_on_validation=True)
    assert result["needs_valset"] is False


def test_validation_split_not_needed():
    result = m.validation_split_decision(100, has_valset=False, selects_on_validation=False)
    assert result["needs_valset"] is False


# --- Anvil standard deepening (S800) -----------------

def test_em_metric():
    assert m.em_metric_decision(True)["em"] is True


def test_f1_metric_perfect():
    assert m.f1_metric_decision(1.0)["f1"] == 1.0


def test_f1_metric_zero():
    assert m.f1_metric_decision(0.0)["f1"] == 0.0


def test_signature_instruction():
    assert m.signature_instruction_decision(True)["instruction"] is True


def test_input_field():
    assert m.input_field_decision(True)["input_desc"] is True


def test_output_field():
    assert m.output_field_decision(True)["output_desc"] is True


def test_lm_state_sanitize():
    assert m.lm_state_sanitize_decision(True)["sanitized"] is True


def test_adapter_resolve():
    assert m.adapter_resolve_decision(True)["adapter"] is True


def test_compile_optimizer():
    assert m.compile_optimizer_decision(True)["compiled"] is True


def test_predict_caching():
    assert m.predict_caching_decision(True)["cached"] is True


def test_evaluate_parallel():
    assert m.evaluate_parallel_decision(True)["parallel"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_signature_string():
    assert m.signature_string_decision(True)["string_form"] is True


def test_demo():
    assert m.demo_decision(True)["demos"] is True


def test_demo_off():
    assert m.demo_decision(False)["demos"] is False


def test_teleprompt():
    assert m.teleprompt_decision(True)["teleprompted"] is True


# --- Anvil standard round 5 (S802) -------------------

def test_field_kind_decision():
    result = m.field_kind_decision("sample")
    assert result["kind"] == "sample"
    assert "reason" in result

def test_field_kind_decision_default():
    result = m.field_kind_decision("unknown_xyz")
    assert result["kind"] == "unknown_xyz"
    assert "reason" in result

def test_metric_function_decision():
    result = m.metric_function_decision("sample")
    assert result["metric"] == "sample"
    assert "reason" in result

def test_metric_function_decision_default():
    result = m.metric_function_decision("unknown_xyz")
    assert result["metric"] == "unknown_xyz"
    assert "reason" in result

def test_type_compat_decision():
    assert m.type_compat_decision(True)["compatible"] is True

def test_type_compat_decision_off():
    assert m.type_compat_decision(False)["compatible"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_signature_ensure_decision():
    assert m.signature_ensure_decision(True)["ensured"] is True

def test_signature_ensure_decision_off():
    assert m.signature_ensure_decision(False)["ensured"] is False

def test_signature_build_decision():
    assert m.signature_build_decision(True)["built"] is True

def test_signature_build_decision_off():
    assert m.signature_build_decision(False)["built"] is False

def test_prefix_inference_decision():
    assert m.prefix_inference_decision(True)["inferred"] is True

def test_prefix_inference_decision_off():
    assert m.prefix_inference_decision(False)["inferred"] is False


def test_optimize_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.optimize_decision(True, True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.optimize_decision(False, True, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_em_metric_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.em_metric_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.em_metric_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_f1_metric_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.f1_metric_decision(0.0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.f1_metric_decision(0.0)
    assert isinstance(r2, dict) and "reason" in r2


def test_signature_instruction_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.signature_instruction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.signature_instruction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_input_field_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.input_field_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.input_field_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_output_field_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.output_field_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.output_field_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_lm_state_sanitize_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.lm_state_sanitize_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.lm_state_sanitize_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_adapter_resolve_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.adapter_resolve_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.adapter_resolve_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_compile_optimizer_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.compile_optimizer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.compile_optimizer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_predict_caching_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.predict_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.predict_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evaluate_parallel_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.evaluate_parallel_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evaluate_parallel_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_signature_string_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.signature_string_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.signature_string_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_demo_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.demo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.demo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_teleprompt_decision():
    import capri_runtime.dspy_patterns as m
    r1 = m.teleprompt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.teleprompt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
