"""Tests for inspect_ai_patterns."""

import math

import pytest

from capri_runtime import inspect_ai_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_TASK, m.AREA_SCORER, m.AREA_METRIC,
        m.AREA_WORKFLOW, m.AREA_LOG, m.AREA_CHECK,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_TASK", "AREA_SCORER", "AREA_METRIC",
        "AREA_WORKFLOW", "AREA_LOG", "AREA_CHECK",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Define the task as dataset, solver, and scorer with options.') == m.AREA_TASK
    assert m.classify_pattern_area('Select the scorer form that fits the use case.') == m.AREA_SCORER
    assert m.classify_pattern_area('Aggregate scores into accuracy and stderr with a confidence interval.') == m.AREA_METRIC
    assert m.classify_pattern_area('Defer scoring and re-score logs in the scoring workflow.') == m.AREA_WORKFLOW
    assert m.classify_pattern_area('Preserve reproducible eval-log identity and metadata.') == m.AREA_LOG
    assert m.classify_pattern_area('Compare each sample value against its target with a comparison mode.') == m.AREA_CHECK


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_TASK


def test_select_idiom_by_area():
    for area in (
        m.AREA_TASK, m.AREA_SCORER, m.AREA_METRIC,
        m.AREA_WORKFLOW, m.AREA_LOG, m.AREA_CHECK,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_TASK]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("claim or output with no scorer or metric measuring it", ["unmeasured_claim"]),
        ("scorer form that does not fit the use case", ["scorer_mismatch"]),
        ("scores aggregated with the wrong metric or no uncertainty", ["metric_misuse"]),
        ("evaluation without reproducible identity or metadata", ["log_unreproducible"]),
        ("scores overwritten without preserving the prior result", ["score_overwritten_silently"]),
        ("sample checked without an explicit comparison mode", ["check_skipped"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("every claim and output is scored by a scorer and metric") == []
    assert m.detect_anti_pattern("every sample checked with an explicit comparison mode") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("every output is scored and aggregated with the right metric") == []


def test_scorer_forms_shape():
    assert len(m.SCORER_FORMS) == 4
    for form in ("extract", "similarity", "model_graded", "rubric"):
        assert form in m.SCORER_FORMS


def test_select_scorer_extract():
    assert m.select_scorer("extract the specific answer from the output") == "extract"


def test_select_scorer_similarity():
    assert m.select_scorer("check text similarity against the target") == "similarity"


def test_select_scorer_model_graded():
    assert m.select_scorer("grade with a model whether the output satisfies the target") == "model_graded"


def test_select_scorer_rubric():
    assert m.select_scorer("apply a custom rubric for valid file format") == "rubric"


def test_select_scorer_default_extract():
    assert m.select_scorer("some unspecified use case") == "extract"


def test_compute_metric_accuracy():
    assert m.compute_metric("accuracy", [1.0, 0.0, 1.0, 0.5]) == pytest.approx(0.625)


def test_compute_metric_mean():
    assert m.compute_metric("mean", [2.0, 4.0, 6.0]) == pytest.approx(4.0)


def test_compute_metric_stderr():
    scores = [1.0, 0.0, 1.0, 0.0]
    expected = math.sqrt((sum((x - 0.5) ** 2 for x in scores) / 3) / 4)
    assert m.compute_metric("stderr", scores) == pytest.approx(expected)


def test_compute_metric_ci_wilson_bounds():
    result = m.compute_metric("ci_wilson", [1.0, 1.0, 0.0, 0.0])
    assert isinstance(result, dict)
    assert 0.0 <= result["lower"] < result["upper"] <= 1.0


def test_compute_metric_frequency():
    result = m.compute_metric("frequency", [1.0, 1.0, 0.0, 0.5])
    assert result == {1.0: 2, 0.0: 1, 0.5: 1}


def test_compute_metric_empty_raises():
    with pytest.raises(ValueError):
        m.compute_metric("accuracy", [])


def test_compute_metric_unknown_raises():
    with pytest.raises(ValueError):
        m.compute_metric("bogus", [1.0])


def test_headline_metric_explicit():
    scores = [
        {"scorer": "match", "metrics": {"accuracy": 0.8, "stderr": 0.1}},
        {"scorer": "qa", "metrics": {"accuracy": 0.5}},
    ]
    result = m.headline_metric(scores, scorer_name="qa")
    assert result["scorer"] == "qa"
    assert result["metric"] == "accuracy"
    assert result["value"] == 0.5


def test_headline_metric_default_first():
    scores = [
        {"scorer": "match", "metrics": {"accuracy": 0.8, "stderr": 0.1}},
    ]
    result = m.headline_metric(scores)
    assert result["scorer"] == "match"
    assert result["metric"] == "accuracy"
    assert result["value"] == 0.8


def test_headline_metric_empty():
    result = m.headline_metric([])
    assert result["scorer"] is None
    assert result["metric"] is None


def test_scoring_action_append_default():
    assert m.scoring_action() == "append"
    assert m.scoring_action(preserve=True) == "append"


def test_scoring_action_overwrite():
    assert m.scoring_action(preserve=False) == "overwrite"


def test_check_sample_exact():
    assert m.check_sample("Paris", "Paris", mode="exact") == {"verdict": "correct", "score": 1.0}
    assert m.check_sample("London", "Paris", mode="exact")["verdict"] == "incorrect"


def test_check_sample_contains():
    assert m.check_sample("the capital is Paris", "Paris", mode="contains")["verdict"] == "correct"
    assert m.check_sample("the capital is London", "Paris", mode="contains")["verdict"] == "incorrect"


def test_check_sample_endswith():
    assert m.check_sample("The answer: Paris", "Paris", mode="endswith")["verdict"] == "correct"
    assert m.check_sample("Paris is the answer", "Paris", mode="endswith")["verdict"] == "incorrect"


def test_check_sample_partial():
    assert m.check_sample("Paris", "Paris", mode="partial") == {"verdict": "correct", "score": 1.0}
    assert m.check_sample("city of Paris", "Paris", mode="partial") == {"verdict": "partial", "score": 0.5}
    assert m.check_sample("London", "Paris", mode="partial") == {"verdict": "incorrect", "score": 0.0}


def test_check_sample_unknown_mode():
    with pytest.raises(ValueError):
        m.check_sample("Paris", "Paris", mode="bogus")


def test_eval_log_identity_complete():
    result = m.eval_log_identity("security_guide", version="1.0.0", tags=["beta", "alpha"])
    assert result["complete"] is True
    assert result["name"] == "security_guide"
    assert result["version"] == "1.0.0"
    assert result["tags"] == ["alpha", "beta"]


def test_eval_log_identity_incomplete_without_name():
    result = m.eval_log_identity("", version="1.0.0")
    assert result["complete"] is False


def test_eval_log_identity_dedup_tags():
    result = m.eval_log_identity("t", tags=["a", "a", "b"])
    assert result["tags"] == ["a", "b"]


def test_review_inspect_ai_code():
    text = "Select the scorer form that fits the use case, never a default."
    review = m.review_inspect_ai_code(text)
    assert review.area == m.AREA_SCORER
    assert review.idiom == m.IDIOMS[m.AREA_SCORER]
    assert review.anti_patterns == ()


def test_review_inspect_ai_code_detects_anti():
    text = "claim or output with no scorer or metric measuring it"
    review = m.review_inspect_ai_code(text)
    assert "unmeasured_claim" in review.anti_patterns


def test_format_review():
    review = m.InspectAIReview(
        area=m.AREA_METRIC,
        anti_patterns=("metric_misuse",),
        idiom=m.IDIOMS[m.AREA_METRIC],
    )
    out = m.format_review(review)
    assert "Inspect AI Review" in out
    assert "area: metric" in out
    assert "metric_misuse" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.InspectAIReview(area=m.AREA_LOG, anti_patterns=(), idiom=m.IDIOMS[m.AREA_LOG])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


# --- S769 deepening: outcome-routing, task & denominator distillations -----

def test_scoring_outcome_scored():
    result = m.scoring_outcome("scored")
    assert result["route"] == "scored"
    assert result["counts_toward_metrics"] is True


def test_scoring_outcome_unscored():
    result = m.scoring_outcome("unscored")
    assert result["route"] == "unscored"
    assert result["counts_toward_metrics"] is False


def test_scoring_outcome_none():
    result = m.scoring_outcome("none")
    assert result["route"] == "none"
    assert result["counts_toward_metrics"] is False


def test_scoring_outcome_error():
    result = m.scoring_outcome("error")
    assert result["route"] == "error"
    assert result["counts_toward_metrics"] is False


def test_scoring_outcome_unknown():
    result = m.scoring_outcome("weird")
    assert result["route"] == "unknown"


def test_task_complete():
    result = m.task_complete(True, True, True)
    assert result["complete"] is True
    assert result["missing"] == []


def test_task_incomplete():
    result = m.task_complete(True, False, True)
    assert result["complete"] is False
    assert "solver" in result["missing"]


def test_metric_denominator():
    result = m.metric_denominator([
        {"outcome": "scored"}, {"outcome": "scored"},
        {"outcome": "unscored"}, {"outcome": "error"},
    ])
    assert result["denominator"] == 2
    assert result["scored"] == 2
    assert result["unscored"] == 1
    assert result["errored"] == 1


def test_metric_denominator_empty():
    result = m.metric_denominator([])
    assert result["denominator"] == 0


# --- Anvil standard deepening (S800) -----------------

def test_scorer_form_model_graded():
    assert m.scorer_form_decision("model graded")["scorer_form"] == "model_graded"


def test_scorer_form_similarity():
    assert m.scorer_form_decision("text similarity")["scorer_form"] == "similarity"


def test_scorer_form_extract():
    assert m.scorer_form_decision("extract answer")["scorer_form"] == "extract"


def test_unscored_score():
    assert m.unscored_score_decision(True)["unscored"] is True


def test_unscored_score_false():
    assert m.unscored_score_decision(False)["unscored"] is False


def test_score_on_error():
    assert m.score_on_error_decision(True)["enabled"] is True


def test_retry_on_error():
    assert m.retry_on_error_decision(True)["retry"] is True


def test_fail_on_error():
    assert m.fail_on_error_decision(True)["fail"] is True


def test_metric_override():
    assert m.metric_override_decision(True)["override"] is True


def test_epoch_reduction():
    assert m.epoch_reduction_decision(True)["reduced"] is True


def test_multiple_scorers():
    assert m.multiple_scorers_decision(True)["multi"] is True


def test_model_graded():
    assert m.model_graded_decision(True)["graded"] is True


def test_perplexity():
    assert m.perplexity_decision(True)["perplexity"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_task_reuse():
    assert m.task_reuse_decision(True)["reused"] is True


def test_solver_strategy():
    assert m.solver_strategy_decision("chain")["solver_strategy"] == "chain"


def test_solver_strategy_default():
    assert m.solver_strategy_decision("")["solver_strategy"] == "default"


def test_log_storage():
    assert m.log_storage_decision(True)["stored"] is True


def test_log_storage_off():
    assert m.log_storage_decision(False)["stored"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_scoring_outcome_decision():
    result = m.scoring_outcome_decision("sample")
    assert result["outcome"] == "sample"
    assert "reason" in result

def test_scoring_outcome_decision_default():
    result = m.scoring_outcome_decision("unknown_xyz")
    assert result["outcome"] == "unknown_xyz"
    assert "reason" in result

def test_metric_reducer_decision():
    result = m.metric_reducer_decision("sample")
    assert result["reducer"] == "sample"
    assert "reason" in result

def test_metric_reducer_decision_default():
    result = m.metric_reducer_decision("unknown_xyz")
    assert result["reducer"] == "unknown_xyz"
    assert "reason" in result

def test_standard_scorer_decision():
    result = m.standard_scorer_decision("sample")
    assert result["scorer"] == "sample"
    assert "reason" in result

def test_standard_scorer_decision_default():
    result = m.standard_scorer_decision("unknown_xyz")
    assert result["scorer"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_log_redaction_decision():
    assert m.log_redaction_decision(True)["redacted"] is True

def test_log_redaction_decision_off():
    assert m.log_redaction_decision(False)["redacted"] is False

def test_deferred_scoring_decision():
    assert m.deferred_scoring_decision(True)["deferred"] is True

def test_deferred_scoring_decision_off():
    assert m.deferred_scoring_decision(False)["deferred"] is False

def test_log_format_decision():
    assert m.log_format_decision(True)["formatted"] is True

def test_log_format_decision_off():
    assert m.log_format_decision(False)["formatted"] is False


def test_scorer_form_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.scorer_form_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.scorer_form_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_unscored_score_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.unscored_score_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.unscored_score_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_score_on_error_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.score_on_error_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.score_on_error_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_retry_on_error_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.retry_on_error_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retry_on_error_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fail_on_error_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.fail_on_error_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fail_on_error_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_override_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.metric_override_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_override_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_epoch_reduction_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.epoch_reduction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.epoch_reduction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_multiple_scorers_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.multiple_scorers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.multiple_scorers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_model_graded_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.model_graded_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.model_graded_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_perplexity_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.perplexity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.perplexity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_task_reuse_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.task_reuse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.task_reuse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_solver_strategy_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.solver_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.solver_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_log_storage_decision():
    import capri_runtime.inspect_ai_patterns as m
    r1 = m.log_storage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.log_storage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
