"""Tests for the Arize Phoenix patterns core (S783)."""
import capri_runtime.arize_phoenix_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_TRACING, m.AREA_EVALS, m.AREA_DATASETS, m.AREA_EXPERIMENTS,
        m.AREA_PROMPTS, m.AREA_PLAYGROUND,
    }


def test_classify_pattern_area_datasets():
    assert m.classify_pattern_area("build versioned datasets of examples") == m.AREA_DATASETS


def test_classify_pattern_area_playground():
    assert m.classify_pattern_area("replay traced calls in the playground") == m.AREA_PLAYGROUND


def test_classify_pattern_area_tracing_default():
    assert m.classify_pattern_area("trace the runtime") == m.AREA_TRACING


def test_select_idiom():
    assert m.select_idiom(m.AREA_EXPERIMENTS) == m.IDIOMS[m.AREA_EXPERIMENTS]


def test_detect_anti_pattern_dataset_unversioned():
    hits = m.detect_anti_pattern("an unversioned dataset")
    assert "dataset_unversioned" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a versioned dataset")
    assert "dataset_unversioned" not in hits


def test_detect_anti_pattern_experiment_untracked():
    hits = m.detect_anti_pattern("a change with no experiment tracking")
    assert "experiment_untracked" in hits


def test_detect_anti_pattern_trace_uninstrumented():
    hits = m.detect_anti_pattern("runtime not traced")
    assert "trace_uninstrumented" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a traced runtime with a benchmarked eval, a versioned dataset and a tracked experiment")
    assert hits == []


def test_trace_kind_retrieval():
    assert m.trace_kind_decision("retrieval")["trace_kind"] == "retrieval"


def test_trace_kind_llm():
    assert m.trace_kind_decision("llm")["trace_kind"] == "llm_call"


def test_eval_kind_retrieval():
    assert m.eval_kind_decision("retrieval eval")["eval_kind"] == "retrieval"


def test_eval_kind_response():
    assert m.eval_kind_decision("response eval")["eval_kind"] == "response"


def test_dataset_version_decision():
    assert m.dataset_version_decision(True)["versioned"] is True


def test_experiment_decision():
    assert m.experiment_decision(False)["tracked"] is False


def test_prompt_version_decision():
    assert m.prompt_version_decision(False)["versioned"] is False


def test_playground_decision():
    assert m.playground_decision(True)["used"] is True


def test_review_and_format():
    review = m.review_arize_phoenix_code("replay traced calls in the playground")
    assert review.area == m.AREA_PLAYGROUND
    text = m.format_review(review)
    assert "playground" in text
    assert "idiom" in text


# --- deepened distillations (S796) ------------------------------------

def test_span_nesting_on():
    assert m.span_nesting_decision(True)["nested"] is True


def test_span_nesting_off():
    assert m.span_nesting_decision(False)["nested"] is False


def test_annotation_on():
    assert m.annotation_decision(True)["annotated"] is True


def test_annotation_off():
    assert m.annotation_decision(False)["annotated"] is False


def test_model_registration_on():
    assert m.model_registration_decision(True)["registered"] is True


def test_model_registration_off():
    assert m.model_registration_decision(False)["registered"] is False


# --- deepened-further distillations (S798) --------------------------

def test_trace_replay_on():
    assert m.trace_replay_decision(True)["replayed"] is True


def test_trace_replay_off():
    assert m.trace_replay_decision(False)["replayed"] is False


def test_experiment_compared():
    assert m.experiment_comparison_decision(True)["compared"] is True


def test_experiment_not_compared():
    assert m.experiment_comparison_decision(False)["compared"] is False


def test_dataset_samples_present():
    assert m.dataset_sample_decision(5)["samples"] == 5


def test_dataset_samples_none():
    assert m.dataset_sample_decision(0)["samples"] == 0


# --- deepened-further round 2 distillations (S799) -----------------

def test_troubleshooting_on():
    assert m.troubleshooting_decision(True)["troubleshooting"] is True


def test_troubleshooting_off():
    assert m.troubleshooting_decision(False)["troubleshooting"] is False


def test_ax_managed():
    assert m.ax_decision(True)["managed"] is True


def test_ax_oss():
    assert m.ax_decision(False)["managed"] is False


def test_experimentation_on():
    assert m.experimentation_decision(True)["experimentation"] is True


def test_experimentation_off():
    assert m.experimentation_decision(False)["experimentation"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_tracing():
    assert m.tracing_decision(True)["traced"] is True


def test_retrieval_eval():
    assert m.retrieval_eval_decision(True)["retrieval"] is True


def test_playground_replay():
    assert m.playground_replay_decision(True)["replayed"] is True


def test_playground_replay_off():
    assert m.playground_replay_decision(False)["replayed"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_span_processor_decision():
    result = m.span_processor_decision("sample")
    assert result["processor"] == "sample"
    assert "reason" in result

def test_span_processor_decision_default():
    result = m.span_processor_decision("unknown_xyz")
    assert result["processor"] == "unknown_xyz"
    assert "reason" in result

def test_vector_store_decision():
    result = m.vector_store_decision("sample")
    assert result["store"] == "sample"
    assert "reason" in result

def test_vector_store_decision_default():
    result = m.vector_store_decision("unknown_xyz")
    assert result["store"] == "unknown_xyz"
    assert "reason" in result

def test_telemetry_decision():
    assert m.telemetry_decision(True)["enabled"] is True

def test_telemetry_decision_off():
    assert m.telemetry_decision(False)["enabled"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_sandbox_decision():
    assert m.sandbox_decision(True)["sandboxed"] is True

def test_sandbox_decision_off():
    assert m.sandbox_decision(False)["sandboxed"] is False

def test_human_agent_decision():
    assert m.human_agent_decision(True)["served"] is True

def test_human_agent_decision_off():
    assert m.human_agent_decision(False)["served"] is False

def test_tracing_integration_decision():
    assert m.tracing_integration_decision(True)["integrated"] is True

def test_tracing_integration_decision_off():
    assert m.tracing_integration_decision(False)["integrated"] is False


def test_trace_kind_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.trace_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trace_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_kind_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.eval_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_span_nesting_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.span_nesting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.span_nesting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_annotation_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.annotation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.annotation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_model_registration_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.model_registration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.model_registration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_trace_replay_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.trace_replay_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trace_replay_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_experiment_comparison_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.experiment_comparison_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.experiment_comparison_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dataset_sample_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.dataset_sample_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dataset_sample_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_troubleshooting_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.troubleshooting_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.troubleshooting_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ax_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.ax_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ax_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_experimentation_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.experimentation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.experimentation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tracing_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.tracing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tracing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_retrieval_eval_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.retrieval_eval_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retrieval_eval_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_playground_replay_decision():
    import capri_runtime.arize_phoenix_patterns as m
    r1 = m.playground_replay_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.playground_replay_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
