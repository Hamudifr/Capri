"""Tests for the Google ADK patterns core (S771)."""
import capri_runtime.google_adk_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_AGENTS, m.AREA_TOOLS, m.AREA_MEMORY,
        m.AREA_EVAL, m.AREA_WORKFLOW, m.AREA_FLOWS,
    }


def test_classify_pattern_area_workflow():
    assert m.classify_pattern_area("compile a workflow graph with retry") == m.AREA_WORKFLOW


def test_classify_pattern_area_memory():
    assert m.classify_pattern_area("choose a memory service for sessions") == m.AREA_MEMORY


def test_classify_pattern_area_tools():
    assert m.classify_pattern_area("a tool confirmation gate") == m.AREA_TOOLS


def test_classify_pattern_area_eval():
    assert m.classify_pattern_area("multi-run eval aggregation") == m.AREA_EVAL


def test_classify_pattern_area_agents_default():
    assert m.classify_pattern_area("a multi-agent delegation") == m.AREA_AGENTS
    assert m.classify_pattern_area("anything unclassified") == m.AREA_AGENTS


def test_select_idiom():
    assert m.select_idiom(m.AREA_WORKFLOW) == m.IDIOMS[m.AREA_WORKFLOW]


def test_detect_anti_pattern_retry_unconfigured():
    hits = m.detect_anti_pattern("a workflow node with no retry policy")
    assert "retry_unconfigured" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a workflow with a retry policy configured (max_attempts)")
    assert "retry_unconfigured" not in hits


def test_detect_anti_pattern_eval_unaggregated():
    hits = m.detect_anti_pattern("eval on a single run with no aggregation")
    assert "eval_unaggregated" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("a compiled workflow with a retry policy and aggregated eval")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_agent_kind_sequential():
    assert m.agent_kind("a SequentialAgent runs sub-agents in order") == "sequential"


def test_agent_kind_parallel():
    assert m.agent_kind("ParallelAgent") == "parallel"


def test_agent_kind_loop():
    assert m.agent_kind("LoopAgent repeats") == "loop"


def test_agent_kind_workflow():
    assert m.agent_kind("a WorkflowAgent graph") == "workflow"


def test_agent_kind_llm():
    assert m.agent_kind("an LlmAgent turn") == "llm"


def test_tool_kind_confirmation():
    assert m.tool_kind("a tool with confirmation") == "confirmation"


def test_tool_kind_mcp():
    assert m.tool_kind("an mcp tool") == "mcp"


def test_tool_kind_agent():
    assert m.tool_kind("agent_tool delegation") == "agent"


def test_tool_kind_long_running():
    assert m.tool_kind("a long_running tool") == "long_running"


def test_tool_kind_function():
    assert m.tool_kind("FunctionTool") == "function"


def test_memory_service_sqlite():
    result = m.memory_service_decision("local durable persistence")
    assert result["service"] == "sqlite"


def test_memory_service_rag():
    result = m.memory_service_decision("retrieval-augmented memory")
    assert result["service"] == "vertex_rag"


def test_memory_service_in_memory():
    result = m.memory_service_decision("test memory")
    assert result["service"] == "in_memory"


def test_retry_policy_ok():
    result = m.retry_policy_decision(3, 2.0)
    assert result["should_retry"] is True
    assert result["attempts"] == 3


def test_retry_policy_none():
    result = m.retry_policy_decision(None)
    assert result["should_retry"] is False


def test_retry_policy_huge():
    result = m.retry_policy_decision(50)
    assert result["should_retry"] is False


def test_workflow_node_join():
    assert m.workflow_node_kind("a join node") == "join"


def test_workflow_node_tool():
    assert m.workflow_node_kind("a tool node") == "tool"


def test_workflow_node_dynamic():
    assert m.workflow_node_kind("a dynamic scheduler node") == "dynamic"


def test_eval_aggregation_multi():
    result = m.eval_aggregation_decision(5)
    assert result["aggregate"] is True


def test_eval_aggregation_single():
    result = m.eval_aggregation_decision(1)
    assert result["aggregate"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_google_adk_code("compile a workflow graph")
    assert review.area == m.AREA_WORKFLOW
    text = m.format_review(review)
    assert "workflow" in text
    assert "idiom" in text


# --- deepened distillations (S792) ------------------------------------

def test_transfer_decision_multi():
    result = m.transfer_decision(2)
    assert result["transfers"] == 2


def test_transfer_decision_none():
    assert m.transfer_decision(0)["transfers"] == 0


def test_subagent_decision_multi():
    result = m.subagent_decision(3)
    assert result["delegates"] == 3


def test_subagent_decision_none():
    assert m.subagent_decision(0)["delegates"] == 0


def test_streaming_mode_streaming():
    assert m.streaming_mode_decision("streaming")["streaming_mode"] == "streaming"


def test_streaming_mode_non_streaming():
    assert m.streaming_mode_decision("non streaming")["streaming_mode"] == "non_streaming"


# --- deepened-further distillations (S798) --------------------------

def test_agent_composition_parallel():
    assert m.agent_composition_decision("parallel")["composition"] == "parallel"


def test_agent_composition_sequential():
    assert m.agent_composition_decision("sequential")["composition"] == "sequential"


def test_branch_isolation_on():
    assert m.branch_isolation_decision(True)["isolated"] is True


def test_branch_isolation_off():
    assert m.branch_isolation_decision(False)["isolated"] is False


def test_tool_context_on():
    assert m.tool_context_decision(True)["contexted"] is True


def test_tool_context_off():
    assert m.tool_context_decision(False)["contexted"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_workflow_node_set():
    result = m.workflow_node_decision("start")
    assert result["node"] == "start"


def test_workflow_node_unspecified():
    assert m.workflow_node_decision("")["node"] == "unspecified"


def test_loop_iteration_bounded():
    result = m.loop_iteration_decision(5)
    assert result["bounded"] is True and result["iterations"] == 5


def test_loop_iteration_unbounded():
    assert m.loop_iteration_decision(0)["bounded"] is False


def test_memory_entry_present():
    assert m.memory_entry_decision(True)["entry"] is True


def test_memory_entry_absent():
    assert m.memory_entry_decision(False)["entry"] is False


# --- Anvil standard top-up (S800) -----------------

def test_subagent_transfer():
    assert m.subagent_transfer_decision(True)["transferred"] is True


# --- Anvil standard round 4 (S801) -----------------

def test_agent_callback():
    assert m.agent_callback_decision(True)["callback"] is True


def test_parallel_agent():
    assert m.parallel_agent_decision(True)["parallel"] is True


def test_parallel_agent_off():
    assert m.parallel_agent_decision(False)["parallel"] is False


def test_tool_config():
    assert m.tool_config_decision(True)["config"] is True


def test_tool_config_off():
    assert m.tool_config_decision(False)["config"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_sequential_flow_decision():
    assert m.sequential_flow_decision(True)["sequential"] is True

def test_sequential_flow_decision_off():
    assert m.sequential_flow_decision(False)["sequential"] is False

def test_loop_flow_decision():
    assert m.loop_flow_decision(True)["looping"] is True

def test_loop_flow_decision_off():
    assert m.loop_flow_decision(False)["looping"] is False

def test_model_cache_decision():
    assert m.model_cache_decision(True)["cached"] is True

def test_model_cache_decision_off():
    assert m.model_cache_decision(False)["cached"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_tool_declaration_decision():
    assert m.tool_declaration_decision(True)["declared"] is True

def test_tool_declaration_decision_off():
    assert m.tool_declaration_decision(False)["declared"] is False

def test_retry_budget_decision():
    assert m.retry_budget_decision(True)["bounded"] is True

def test_retry_budget_decision_off():
    assert m.retry_budget_decision(False)["bounded"] is False

def test_agent_state_decision():
    assert m.agent_state_decision(True)["typed"] is True

def test_agent_state_decision_off():
    assert m.agent_state_decision(False)["typed"] is False


def test_memory_service_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.memory_service_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_service_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_retry_policy_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.retry_policy_decision(None, 0.0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retry_policy_decision(None, 0.0)
    assert isinstance(r2, dict) and "reason" in r2


def test_eval_aggregation_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.eval_aggregation_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.eval_aggregation_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_transfer_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.transfer_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.transfer_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_subagent_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.subagent_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.subagent_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_streaming_mode_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.streaming_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.streaming_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_composition_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.agent_composition_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_composition_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_branch_isolation_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.branch_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.branch_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tool_context_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.tool_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tool_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_workflow_node_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.workflow_node_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.workflow_node_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_loop_iteration_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.loop_iteration_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.loop_iteration_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_entry_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.memory_entry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_entry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_subagent_transfer_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.subagent_transfer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.subagent_transfer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_callback_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.agent_callback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_callback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_agent_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.parallel_agent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_agent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_tool_config_decision():
    import capri_runtime.google_adk_patterns as m
    r1 = m.tool_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.tool_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
