"""Tests for langgraph_patterns."""

import pytest

from capri_runtime import langgraph_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STATE, m.AREA_GRAPH, m.AREA_CHECKPOINT,
        m.AREA_INTERRUPT, m.AREA_POLICY, m.AREA_MEMORY,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STATE", "AREA_GRAPH", "AREA_CHECKPOINT",
        "AREA_INTERRUPT", "AREA_POLICY", "AREA_MEMORY",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Define the state schema and choose the channel aggregation for each field.') == m.AREA_STATE
    assert m.classify_pattern_area('Structure nodes and edges and validate the graph topology.') == m.AREA_GRAPH
    assert m.classify_pattern_area('Persist state for durable execution and resume after failure.') == m.AREA_CHECKPOINT
    assert m.classify_pattern_area('Gate a human-in-the-loop decision with an interrupt gate.') == m.AREA_INTERRUPT
    assert m.classify_pattern_area('Set retry, cache, and timeout policies on every node.') == m.AREA_POLICY
    assert m.classify_pattern_area('Separate short-term working memory from long-term memory.') == m.AREA_MEMORY


def test_classify_pattern_area_default():
    assert m.classify_pattern_area("some unrelated request") == m.AREA_STATE


def test_select_idiom_by_area():
    for area in (
        m.AREA_STATE, m.AREA_GRAPH, m.AREA_CHECKPOINT,
        m.AREA_INTERRUPT, m.AREA_POLICY, m.AREA_MEMORY,
    ):
        assert m.select_idiom(area) == m.IDIOMS[area]
    assert m.select_idiom("unknown") == m.IDIOMS[m.AREA_STATE]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("state field updated with the wrong channel, losing prior values", ["state_overwritten"]),
        ("graph run without validating reachability, cycles, or dead-ends", ["graph_unvalidated"]),
        ("running without checkpointing, so failure loses all progress", ["checkpoint_skipped"]),
        ("human-decision point with no interrupt gate", ["interrupt_missing"]),
        ("node with no retry, cache, or timeout policy", ["policy_unset"]),
        ("short-term working memory mixed with long-term persistent memory", ["memory_confused"]),
    ],
)
def test_detect_anti_pattern_fires(text, expected):
    assert m.detect_anti_pattern(text) == expected


def test_detect_anti_pattern_guard_suppresses():
    assert m.detect_anti_pattern("state field updated with the matching channel aggregation") == []
    assert m.detect_anti_pattern("checkpointing enabled so failure can resume from the last step") == []


def test_detect_anti_pattern_clean():
    assert m.detect_anti_pattern("the graph topology is validated and checkpointing is enabled") == []


def test_channel_types_shape():
    assert len(m.CHANNEL_TYPES) == 8
    for ctype in ("last_value", "binary_aggregate", "delta", "ephemeral",
                  "barrier", "topic", "untracked", "any_value"):
        assert ctype in m.CHANNEL_TYPES


def test_channel_type_last_value():
    assert m.channel_type("keep the last value written, overwrite each time") == "last_value"


def test_channel_type_binary_aggregate():
    assert m.channel_type("combine values with a binary operator, append to the list") == "binary_aggregate"


def test_channel_type_delta():
    assert m.channel_type("apply incremental delta updates") == "delta"


def test_channel_type_ephemeral():
    assert m.channel_type("a value that does not persist across super-steps") == "ephemeral"


def test_channel_type_barrier():
    assert m.channel_type("wait for a named set of values before proceeding") == "barrier"


def test_channel_type_topic():
    assert m.channel_type("route updates by topic for fan-out") == "topic"


def test_channel_type_default_last_value():
    assert m.channel_type("some unspecified update") == "last_value"


def test_graph_topology_clean():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    result = m.graph_topology(nodes, edges)
    assert result["unreachable"] == []
    assert result["dead_ends"] == ["c"]
    assert result["has_cycle"] is False


def test_graph_topology_unreachable():
    nodes = ["a", "b", "c"]
    edges = [("a", "b")]
    result = m.graph_topology(nodes, edges)
    assert "c" in result["unreachable"]


def test_graph_topology_cycle():
    nodes = ["a", "b"]
    edges = [("a", "b"), ("b", "a")]
    result = m.graph_topology(nodes, edges)
    assert result["has_cycle"] is True


def test_graph_topology_dead_ends():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("a", "c")]
    result = m.graph_topology(nodes, edges)
    assert sorted(result["dead_ends"]) == ["b", "c"]


def test_checkpoint_resume_enabled():
    assert m.checkpoint_resume(checkpointed=True, thread_id="t1") == "resume"


def test_checkpoint_resume_disabled():
    assert m.checkpoint_resume(checkpointed=False, thread_id="t1") == "no_resume"


def test_checkpoint_resume_incomplete():
    assert m.checkpoint_resume(checkpointed=True, thread_id=None) == "incomplete"


def test_interrupt_gate_proceed():
    assert m.interrupt_gate(requires_human=False) == "proceed"


def test_interrupt_gate_interrupt():
    assert m.interrupt_gate(requires_human=True, response_schema="approval") == "interrupt"


def test_interrupt_gate_blocked():
    assert m.interrupt_gate(requires_human=True, response_schema=None) == "blocked"


def test_node_policy_configured():
    result = m.node_policy(retry=True, cache=True, timeout=30.0)
    assert result["configured"] is True
    assert result["retry"] is True
    assert result["cache"] is True
    assert result["timeout"] == 30.0


def test_node_policy_unconfigured():
    result = m.node_policy()
    assert result["configured"] is False


def test_node_policy_partial():
    result = m.node_policy(retry=True)
    assert result["configured"] is True
    assert result["cache"] is False
    assert result["timeout"] is None


def test_memory_tier_short():
    assert m.memory_tier("short") == "short_term"
    assert m.memory_tier("working") == "short_term"


def test_memory_tier_long():
    assert m.memory_tier("long") == "long_term"
    assert m.memory_tier("persistent") == "long_term"
    assert m.memory_tier("cross_session") == "long_term"


def test_memory_tier_default():
    assert m.memory_tier("") == "short_term"


def test_review_langgraph_code():
    text = "Persist state for durable execution and resume after failure."
    review = m.review_langgraph_code(text)
    assert review.area == m.AREA_CHECKPOINT
    assert review.idiom == m.IDIOMS[m.AREA_CHECKPOINT]
    assert review.anti_patterns == ()


def test_review_langgraph_code_detects_anti():
    text = "running without checkpointing, so failure loses all progress"
    review = m.review_langgraph_code(text)
    assert "checkpoint_skipped" in review.anti_patterns


def test_format_review():
    review = m.LangGraphReview(
        area=m.AREA_INTERRUPT,
        anti_patterns=("interrupt_missing",),
        idiom=m.IDIOMS[m.AREA_INTERRUPT],
    )
    out = m.format_review(review)
    assert "LangGraph Review" in out
    assert "area: interrupt" in out
    assert "interrupt_missing" in out
    assert "idiom:" in out


def test_format_review_no_anti():
    review = m.LangGraphReview(area=m.AREA_POLICY, anti_patterns=(), idiom=m.IDIOMS[m.AREA_POLICY])
    out = m.format_review(review)
    assert "anti-patterns: none" in out


# --- S768 deepening: schema, reducer & retry-policy distillations ----------

def test_state_schema_valid_annotated():
    result = m.state_schema_valid("Annotated[list, operator.add]")
    assert result["valid"] is True
    assert result["has_reducer"] is True


def test_state_schema_valid_bare():
    result = m.state_schema_valid("list")
    assert result["valid"] is False
    assert result["has_reducer"] is False


def test_state_schema_valid_empty():
    result = m.state_schema_valid("")
    assert result["valid"] is False


def test_reducer_decision_multiple_writers():
    result = m.reducer_decision(multiple_writers=True)
    assert result["channel"] == "binary_operator_aggregate"


def test_reducer_decision_overwrite():
    result = m.reducer_decision(multiple_writers=False, update_semantics="overwrite")
    assert result["channel"] == "last_value"


def test_reducer_decision_default():
    result = m.reducer_decision(multiple_writers=False)
    assert result["channel"] == "last_value"


def test_retry_policy_transient():
    result = m.retry_policy_decision("rate limit", is_transient=True, max_attempts=3)
    assert result["should_retry"] is True
    assert result["attempts"] == 3


def test_retry_policy_deterministic():
    result = m.retry_policy_decision("bad input", is_transient=False)
    assert result["should_retry"] is False
    assert result["attempts"] == 0


# --- Anvil standard deepening (S800) -----------------

def test_node_cache_policy():
    assert m.node_cache_policy_decision("memory")["cache"] == "memory"


def test_node_cache_none():
    assert m.node_cache_policy_decision("none")["cache"] == "none"


def test_node_timeout_policy():
    assert m.node_timeout_policy_decision("30s")["timeout"] == "30s"


def test_node_trace_policy():
    assert m.node_trace_policy_decision("full")["trace"] == "full"


def test_node_error_handling():
    assert m.node_error_handling_decision(True)["handled"] is True


def test_stream_writer():
    assert m.stream_writer_decision(True)["writer"] is True


def test_node_store():
    assert m.node_store_decision(True)["store"] is True


def test_checkpoint_saver():
    assert m.checkpoint_saver_decision(True)["saver"] is True


def test_subgraph():
    assert m.subgraph_decision(True)["subgraph"] is True


def test_stream_mode_updates():
    assert m.stream_mode_decision("updates")["stream_mode"] == "updates"


def test_stream_mode_messages():
    assert m.stream_mode_decision("messages")["stream_mode"] == "messages"


# --- Anvil standard round 4 (S801) -----------------

def test_durable_execution():
    assert m.durable_execution_decision(True)["durable"] is True


def test_human_in_the_loop():
    assert m.human_in_the_loop_decision(True)["hitl"] is True


def test_memory_tier_persistence():
    assert m.memory_tier_persistence_decision(True)["persistent"] is True


def test_memory_tier_persistence_off():
    assert m.memory_tier_persistence_decision(False)["persistent"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_state_channel_decision():
    result = m.state_channel_decision("sample")
    assert result["channel"] == "sample"
    assert "reason" in result

def test_state_channel_decision_default():
    result = m.state_channel_decision("unknown_xyz")
    assert result["channel"] == "unknown_xyz"
    assert "reason" in result

def test_state_coercion_decision():
    assert m.state_coercion_decision(True)["coerced"] is True

def test_state_coercion_decision_off():
    assert m.state_coercion_decision(False)["coerced"] is False

def test_node_input_decision():
    result = m.node_input_decision("sample")
    assert result["input_kind"] == "sample"
    assert "reason" in result

def test_node_input_decision_default():
    result = m.node_input_decision("unknown_xyz")
    assert result["input_kind"] == "unknown_xyz"
    assert "reason" in result


# --- Anvil standard round 6 (S803) -------------------

def test_state_graph_decision():
    assert m.state_graph_decision(True)["declared"] is True

def test_state_graph_decision_off():
    assert m.state_graph_decision(False)["declared"] is False

def test_compiled_graph_decision():
    assert m.compiled_graph_decision(True)["compiled"] is True

def test_compiled_graph_decision_off():
    assert m.compiled_graph_decision(False)["compiled"] is False

def test_control_branch_decision():
    assert m.control_branch_decision(True)["branched"] is True

def test_control_branch_decision_off():
    assert m.control_branch_decision(False)["branched"] is False


def test_node_cache_policy_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.node_cache_policy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_cache_policy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_node_timeout_policy_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.node_timeout_policy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_timeout_policy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_node_trace_policy_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.node_trace_policy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_trace_policy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_node_error_handling_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.node_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_stream_writer_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.stream_writer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.stream_writer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_node_store_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.node_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_checkpoint_saver_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.checkpoint_saver_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.checkpoint_saver_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_subgraph_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.subgraph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.subgraph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_stream_mode_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.stream_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.stream_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_durable_execution_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.durable_execution_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.durable_execution_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_human_in_the_loop_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.human_in_the_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.human_in_the_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_tier_persistence_decision():
    import capri_runtime.langgraph_patterns as m
    r1 = m.memory_tier_persistence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_tier_persistence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
