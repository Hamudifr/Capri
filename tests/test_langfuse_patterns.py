"""Tests for the Langfuse patterns core (S782)."""
import capri_runtime.langfuse_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_TRACING, m.AREA_EVALS, m.AREA_PROMPTS, m.AREA_COSTS,
        m.AREA_ALERTS, m.AREA_GATEWAY,
    }


def test_classify_pattern_area_alerts():
    assert m.classify_pattern_area("configure alerts over latency") == m.AREA_ALERTS


def test_classify_pattern_area_tracing_default():
    assert m.classify_pattern_area("a trace of the llm call") == m.AREA_TRACING


def test_select_idiom():
    assert m.select_idiom(m.AREA_GATEWAY) == m.IDIOMS[m.AREA_GATEWAY]


def test_detect_anti_pattern_trace_uninstrumented():
    hits = m.detect_anti_pattern("an ai call with no trace")
    assert "trace_uninstrumented" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a traced call")
    assert "trace_uninstrumented" not in hits


def test_detect_anti_pattern_cost_untracked():
    hits = m.detect_anti_pattern("ai spend with no cost tracking")
    assert "cost_untracked" in hits


def test_detect_anti_pattern_gateway_unguarded():
    hits = m.detect_anti_pattern("model calls bypassing the gateway")
    assert "gateway_unguarded" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "a traced call with a scored eval, a versioned prompt, tracked cost and alerts")
    assert hits == []


def test_trace_kind_retrieval():
    assert m.trace_kind_decision("retrieval step")["trace_kind"] == "retrieval"


def test_trace_kind_llm():
    assert m.trace_kind_decision("llm model call")["trace_kind"] == "llm_call"


def test_trace_kind_agent():
    assert m.trace_kind_decision("agent action")["trace_kind"] == "agent_action"


def test_eval_method_judge():
    assert m.eval_method_decision("llm judge")["eval_method"] == "llm_judge"


def test_eval_method_code():
    assert m.eval_method_decision("code check")["eval_method"] == "code"


def test_eval_method_user_feedback():
    assert m.eval_method_decision("user feedback")["eval_method"] == "user_feedback"


def test_prompt_version_decision():
    assert m.prompt_version_decision(True)["versioned"] is True


def test_cost_decision():
    assert m.cost_decision(False)["tracked"] is False


def test_alert_decision():
    assert m.alert_decision(True)["alerted"] is True


def test_gateway_decision():
    assert m.gateway_decision(False)["guarded"] is False


def test_review_and_format():
    review = m.review_langfuse_code("configure alerts over latency")
    assert review.area == m.AREA_ALERTS
    text = m.format_review(review)
    assert "alerts" in text
    assert "idiom" in text


# --- deepened distillations (S796) ------------------------------------

def test_topic_clustered():
    assert m.topic_decision(3)["clustered"] is True


def test_topic_none():
    assert m.topic_decision(0)["clustered"] is False


def test_skill_version_on():
    assert m.skill_version_decision(True)["versioned"] is True


def test_skill_version_off():
    assert m.skill_version_decision(False)["versioned"] is False


def test_session_traced():
    assert m.session_decision(True)["traced"] is True


def test_session_not_traced():
    assert m.session_decision(False)["traced"] is False


# --- deepened-further distillations (S798) --------------------------

def test_self_host_on():
    assert m.self_host_decision(True)["self_hosted"] is True


def test_self_host_off():
    assert m.self_host_decision(False)["self_hosted"] is False


def test_playground_used():
    assert m.playground_decision(True)["used"] is True


def test_playground_unused():
    assert m.playground_decision(False)["used"] is False


def test_feedback_collected():
    assert m.feedback_decision(True)["collected"] is True


def test_feedback_uncollected():
    assert m.feedback_decision(False)["collected"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_manual_label_on():
    assert m.manual_label_decision(True)["labeled"] is True


def test_manual_label_off():
    assert m.manual_label_decision(False)["labeled"] is False


def test_dataset_experiment_on():
    assert m.dataset_experiment_decision(True)["benchmarked"] is True


def test_dataset_experiment_off():
    assert m.dataset_experiment_decision(False)["benchmarked"] is False


def test_sdk_on():
    assert m.sdk_decision(True)["sdk"] is True


def test_sdk_off():
    assert m.sdk_decision(False)["sdk"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_ai_gateway():
    assert m.ai_gateway_decision(True)["gateway"] is True


def test_skill_versioning():
    assert m.skill_versioning_decision(True)["versioned"] is True


def test_topic_cluster():
    assert m.topic_cluster_decision(True)["clustered"] is True


def test_topic_cluster_off():
    assert m.topic_cluster_decision(False)["clustered"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_topic_dimension_decision():
    result = m.topic_dimension_decision("sample")
    assert result["dimension"] == "sample"
    assert "reason" in result

def test_topic_dimension_decision_default():
    result = m.topic_dimension_decision("unknown_xyz")
    assert result["dimension"] == "unknown_xyz"
    assert "reason" in result

def test_prompt_cache_decision():
    assert m.prompt_cache_decision(True)["cached"] is True

def test_prompt_cache_decision_off():
    assert m.prompt_cache_decision(False)["cached"] is False

def test_gateway_key_decision():
    assert m.gateway_key_decision(True)["keyed"] is True

def test_gateway_key_decision_off():
    assert m.gateway_key_decision(False)["keyed"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_feedback_collection_decision():
    assert m.feedback_collection_decision(True)["collected"] is True

def test_feedback_collection_decision_off():
    assert m.feedback_collection_decision(False)["collected"] is False

def test_metric_dashboard_decision():
    assert m.metric_dashboard_decision(True)["tracked"] is True

def test_metric_dashboard_decision_off():
    assert m.metric_dashboard_decision(False)["tracked"] is False

def test_api_workflow_decision():
    assert m.api_workflow_decision(True)["driven"] is True

def test_api_workflow_decision_off():
    assert m.api_workflow_decision(False)["driven"] is False


def test_trace_kind_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.trace_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.trace_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_method_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.eval_method_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_method_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_topic_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.topic_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.topic_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_version_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.skill_version_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_version_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_session_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.session_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.session_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_self_host_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.self_host_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.self_host_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_playground_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.playground_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.playground_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_feedback_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.feedback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.feedback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_manual_label_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.manual_label_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.manual_label_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dataset_experiment_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.dataset_experiment_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dataset_experiment_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_sdk_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.sdk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.sdk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ai_gateway_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.ai_gateway_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ai_gateway_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_skill_versioning_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.skill_versioning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.skill_versioning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_topic_cluster_decision():
    import capri_runtime.langfuse_patterns as m
    r1 = m.topic_cluster_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.topic_cluster_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
