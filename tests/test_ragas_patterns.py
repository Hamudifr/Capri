"""Tests for the Ragas patterns core (S779)."""
import capri_runtime.ragas_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_METRICS, m.AREA_ENGINES, m.AREA_TURNS, m.AREA_GROUNDTRUTH,
        m.AREA_DATASETS, m.AREA_FEEDBACK,
    }


def test_classify_pattern_area_engines():
    assert m.classify_pattern_area("choose an llm-based metric engine") == m.AREA_ENGINES


def test_classify_pattern_area_turns():
    assert m.classify_pattern_area("a single-turn metric") == m.AREA_TURNS


def test_classify_pattern_area_metrics_default():
    assert m.classify_pattern_area("a faithfulness metric") == m.AREA_METRICS


def test_select_idiom():
    assert m.select_idiom(m.AREA_FEEDBACK) == m.IDIOMS[m.AREA_FEEDBACK]


def test_detect_anti_pattern_metric_unselected():
    hits = m.detect_anti_pattern("an evaluation with no metric")
    assert "metric_unselected" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a metric selected for the evaluation")
    assert "metric_unselected" not in hits


def test_detect_anti_pattern_ground_truth_absent():
    hits = m.detect_anti_pattern("a metric with no ground truth")
    assert "ground_truth_absent" in hits


def test_detect_anti_pattern_feedback_loop_unclosed():
    hits = m.detect_anti_pattern("evaluation results not used to improve")
    assert "feedback_loop_unclosed" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a metric selected with ground truth provided, an eval dataset, and results fed back")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_metric_kind_faithfulness():
    assert m.metric_kind_decision("measure faithfulness")["metric_kind"] == "faithfulness"


def test_metric_kind_relevancy():
    assert m.metric_kind_decision("answer relevancy")["metric_kind"] == "answer_relevancy"


def test_metric_kind_precision():
    assert m.metric_kind_decision("context precision")["metric_kind"] == "context_precision"


def test_metric_kind_recall():
    assert m.metric_kind_decision("context recall")["metric_kind"] == "context_recall"


def test_metric_kind_correctness():
    assert m.metric_kind_decision("answer correctness")["metric_kind"] == "answer_correctness"


def test_metric_engine_traditional():
    assert m.metric_engine_decision("bleu")["metric_engine"] == "traditional"


def test_metric_engine_llm():
    assert m.metric_engine_decision("faithfulness")["metric_engine"] == "llm_based"


def test_turn_kind_single():
    assert m.turn_kind_decision(False)["turn_kind"] == "single_turn"


def test_turn_kind_multi():
    assert m.turn_kind_decision(True)["turn_kind"] == "multi_turn"


def test_ground_truth_missing():
    result = m.ground_truth_decision(True, False)
    assert result["calibrated"] is False


def test_ground_truth_ok():
    result = m.ground_truth_decision(True, True)
    assert result["calibrated"] is True


def test_ground_truth_no_need():
    result = m.ground_truth_decision(False, False)
    assert result["calibrated"] is True


def test_dataset_ready():
    assert m.dataset_decision(50)["ready"] is True


def test_dataset_empty():
    assert m.dataset_decision(0)["ready"] is False


def test_feedback_closed():
    assert m.feedback_loop_decision(True)["closed"] is True


def test_feedback_unclosed():
    assert m.feedback_loop_decision(False)["closed"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_ragas_code("choose an llm-based metric engine")
    assert review.area == m.AREA_ENGINES
    text = m.format_review(review)
    assert "engines" in text
    assert "idiom" in text


# --- deepened distillations (S794) ------------------------------------

def test_metric_threshold_pass():
    assert m.metric_threshold_decision(0.8, 0.7)["pass"] is True


def test_metric_threshold_fail():
    assert m.metric_threshold_decision(0.5, 0.7)["pass"] is False


def test_llm_evaluator_judged():
    assert m.llm_evaluator_decision(True)["judged"] is True


def test_llm_evaluator_traditional():
    assert m.llm_evaluator_decision(False)["judged"] is False


def test_sample_coverage_full():
    assert m.sample_coverage_decision(50, 30)["covered"] is True


def test_sample_coverage_partial():
    assert m.sample_coverage_decision(10, 30)["covered"] is False


# --- deepened-further distillations (S798) --------------------------

def test_sample_kind_multi():
    assert m.sample_kind_decision(True)["kind"] == "multi_turn"


def test_sample_kind_single():
    assert m.sample_kind_decision(False)["kind"] == "single_turn"


def test_embedding_on():
    assert m.embedding_decision(True)["embedded"] is True


def test_embedding_off():
    assert m.embedding_decision(False)["embedded"] is False


def test_evaluation_result_on():
    assert m.evaluation_result_decision(True)["computed"] is True


def test_evaluation_result_off():
    assert m.evaluation_result_decision(False)["computed"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_metric_language_set():
    result = m.metric_language_decision("english")
    assert result["language"] == "english"


def test_metric_language_default():
    assert m.metric_language_decision("")["language"] == "default"


def test_metric_loss_binary():
    assert m.metric_loss_decision("binary")["metric_loss"] == "binary"


def test_metric_loss_mse():
    assert m.metric_loss_decision("mse")["metric_loss"] == "mse"


def test_allowed_values_on():
    assert m.allowed_values_decision(True)["allowed"] is True


def test_allowed_values_off():
    assert m.allowed_values_decision(False)["allowed"] is False


# --- Anvil standard top-up (S800) -----------------

def test_metric_output_verdict():
    assert m.metric_output_decision("bool verdict")["metric_output"] == "verdict"


def test_metric_output_score():
    assert m.metric_output_decision("float score")["metric_output"] == "score"


# --- Anvil standard round 4 (S801) -----------------

def test_metric_type():
    assert m.metric_type_decision("llm")["metric_type"] == "llm"


def test_sample_turn_multi():
    assert m.sample_turn_decision("multi")["sample_turn"] == "multi"


def test_sample_turn_single():
    assert m.sample_turn_decision("single")["sample_turn"] == "single"


def test_context_field_reference():
    assert m.context_field_decision("reference")["context_field"] == "reference"


def test_context_field_retrieved():
    assert m.context_field_decision("retrieved")["context_field"] == "retrieved"


# --- Anvil standard round 5 (S802) -------------------

def test_evaluation_mode_decision():
    assert m.evaluation_mode_decision(True)["async_mode"] is True

def test_evaluation_mode_decision_off():
    assert m.evaluation_mode_decision(False)["async_mode"] is False

def test_dataset_schema_decision():
    assert m.dataset_schema_decision(True)["multi_turn"] is True

def test_dataset_schema_decision_off():
    assert m.dataset_schema_decision(False)["multi_turn"] is False

def test_metric_weight_decision():
    assert m.metric_weight_decision(True)["weighted"] is True

def test_metric_weight_decision_off():
    assert m.metric_weight_decision(False)["weighted"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_metric_family_decision():
    result = m.metric_family_decision("sample")
    assert result["family"] == "sample"
    assert "reason" in result

def test_metric_family_decision_default():
    result = m.metric_family_decision("unknown_xyz")
    assert result["family"] == "unknown_xyz"
    assert "reason" in result

def test_metric_ensember_decision():
    assert m.metric_ensember_decision(True)["combined"] is True

def test_metric_ensember_decision_off():
    assert m.metric_ensember_decision(False)["combined"] is False

def test_metric_mode_decision():
    assert m.metric_mode_decision(True)["described"] is True

def test_metric_mode_decision_off():
    assert m.metric_mode_decision(False)["described"] is False


def test_metric_kind_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_engine_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_engine_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_engine_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_turn_kind_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.turn_kind_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.turn_kind_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ground_truth_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.ground_truth_decision(True, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ground_truth_decision(False, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_dataset_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.dataset_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dataset_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_feedback_loop_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.feedback_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.feedback_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_threshold_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_threshold_decision(0.0, 0.0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_threshold_decision(0.0, 0.0)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_evaluator_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.llm_evaluator_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_evaluator_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sample_coverage_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.sample_coverage_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sample_coverage_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_sample_kind_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.sample_kind_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sample_kind_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_embedding_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.embedding_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.embedding_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_evaluation_result_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.evaluation_result_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.evaluation_result_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_language_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_language_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_language_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_loss_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_loss_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_loss_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_allowed_values_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.allowed_values_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.allowed_values_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_output_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_output_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_output_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_metric_type_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.metric_type_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.metric_type_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_sample_turn_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.sample_turn_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sample_turn_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_context_field_decision():
    import capri_runtime.ragas_patterns as m
    r1 = m.context_field_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.context_field_decision("")
    assert isinstance(r2, dict) and "reason" in r2
