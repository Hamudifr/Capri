"""Tests for the Hindsight patterns core (S772)."""
import capri_runtime.hindsight_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_MEMORY_TYPES, m.AREA_OPERATIONS, m.AREA_BANKS,
        m.AREA_RETRIEVAL, m.AREA_CONSOLIDATION, m.AREA_INTEGRATION,
    }


def test_classify_pattern_area_retrieval():
    assert m.classify_pattern_area("merge recall strategies with rank fusion") == m.AREA_RETRIEVAL


def test_classify_pattern_area_consolidation():
    assert m.classify_pattern_area("form evidence-backed observations") == m.AREA_CONSOLIDATION


def test_classify_pattern_area_banks():
    assert m.classify_pattern_area("scope memories into a bank with a mission") == m.AREA_BANKS


def test_classify_pattern_area_memory_types_default():
    assert m.classify_pattern_area("a world fact about the world") == m.AREA_MEMORY_TYPES


def test_select_idiom():
    assert m.select_idiom(m.AREA_RETRIEVAL) == m.IDIOMS[m.AREA_RETRIEVAL]


def test_detect_anti_pattern_recall_single_strategy():
    hits = m.detect_anti_pattern("a recall with a single strategy misses memories")
    assert "recall_single_strategy" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a recall with parallel retrieval and rank fusion")
    assert "recall_single_strategy" not in hits


def test_detect_anti_pattern_bank_unscoped():
    hits = m.detect_anti_pattern("memories in a shared unscoped bank")
    assert "bank_unscoped" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("a scoped bank with a mission and parallel recall with rank fusion")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_memory_type_world_fact():
    assert m.memory_type_decision("The stove gets hot")["memory_type"] == "world_fact"


def test_memory_type_experience():
    assert m.memory_type_decision("I touched the stove and it hurt")["memory_type"] == "experience"


def test_memory_type_observation():
    assert m.memory_type_decision("a consolidated evidence-backed belief")["memory_type"] == "observation"


def test_memory_type_mental_model():
    assert m.memory_type_decision("a mental model synthesizing understanding")["memory_type"] == "mental_model"


def test_operation_retain():
    assert m.operation_decision("store this information")["operation"] == "retain"


def test_operation_recall():
    assert m.operation_decision("what does Alice do")["operation"] == "recall"


def test_operation_reflect():
    assert m.operation_decision("deeply synthesize what I know")["operation"] == "reflect"


def test_bank_shared():
    result = m.bank_decision("shared global")
    assert result["scoped"] is False


def test_bank_scoped():
    result = m.bank_decision("per-agent scope")
    assert result["scoped"] is True


def test_retrieval_strategies_temporal():
    result = m.retrieval_strategy_decision("what happened in June")
    assert "temporal" in result["retrieval_strategy"]


def test_retrieval_strategies_graph():
    result = m.retrieval_strategy_decision("what caused the failure")
    assert "graph" in result["retrieval_strategy"]


def test_retrieval_strategies_plain():
    result = m.retrieval_strategy_decision("what is Alice job")
    assert result["retrieval_strategy"] == ["semantic", "keyword"]


def test_recall_fusion_multi():
    result = m.recall_fusion_decision(["semantic", "keyword", "temporal"])
    assert result["fused"] is True
    assert result["method"] == "reciprocal_rank_fusion"


def test_recall_fusion_single():
    result = m.recall_fusion_decision(["semantic"])
    assert result["fused"] is False


def test_consolidation_ok():
    result = m.consolidation_decision(5, True)
    assert result["should_consolidate"] is True
    assert result["preserve"] is True


def test_consolidation_silent():
    result = m.consolidation_decision(5, False)
    assert result["should_consolidate"] is True
    assert result["preserve"] is False


def test_consolidation_few():
    result = m.consolidation_decision(1)
    assert result["should_consolidate"] is False


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_hindsight_code("merge recall strategies with rank fusion")
    assert review.area == m.AREA_RETRIEVAL
    text = m.format_review(review)
    assert "retrieval" in text
    assert "idiom" in text


# --- deepened distillations (S793) ------------------------------------

def test_mental_model_form():
    assert m.mental_model_decision(True)["form"] is True


def test_mental_model_skip():
    assert m.mental_model_decision(False)["form"] is False


def test_reflection_depth_deep():
    assert m.reflection_depth_decision("deep")["reflection_depth"] == "deep"


def test_reflection_depth_full():
    assert m.reflection_depth_decision("full")["reflection_depth"] == "full"


def test_token_budget_bounded():
    result = m.token_budget_decision(2000)
    assert result["bounded"] is True and result["budget"] == 2000


def test_token_budget_default_fallback():
    # A zero/None budget falls back to the default, keeping recall bounded.
    result = m.token_budget_decision(0)
    assert result["bounded"] is True and result["budget"] == 4000


# --- deepened-further distillations (S798) --------------------------

def test_bank_mission_on():
    assert m.bank_mission_decision(True)["mission"] is True


def test_bank_mission_off():
    assert m.bank_mission_decision(False)["mission"] is False


def test_directive_on():
    assert m.directive_decision(True)["directed"] is True


def test_directive_off():
    assert m.directive_decision(False)["directed"] is False


def test_entity_link_on():
    assert m.entity_link_decision(True)["linked"] is True


def test_entity_link_off():
    assert m.entity_link_decision(False)["linked"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_bank_lifecycle_managed():
    assert m.bank_lifecycle_decision(True)["managed"] is True


def test_bank_lifecycle_unmanaged():
    assert m.bank_lifecycle_decision(False)["managed"] is False


def test_async_ops_on():
    assert m.async_ops_decision(True)["async"] is True


def test_async_ops_off():
    assert m.async_ops_decision(False)["async"] is False


def test_namespace_on():
    assert m.namespace_decision(True)["namespaced"] is True


def test_namespace_off():
    assert m.namespace_decision(False)["namespaced"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_bank_create():
    assert m.bank_create_decision(True)["created"] is True


def test_bank_create_off():
    assert m.bank_create_decision(False)["created"] is False


def test_embedded_daemon():
    assert m.embedded_daemon_decision(True)["embedded"] is True


def test_memory_strategy():
    assert m.memory_strategy_decision(True)["retain"] is True


def test_memory_strategy_off():
    assert m.memory_strategy_decision(False)["retain"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_api_namespace_decision():
    result = m.api_namespace_decision("sample")
    assert result["namespace"] == "sample"
    assert "reason" in result

def test_api_namespace_decision_default():
    result = m.api_namespace_decision("unknown_xyz")
    assert result["namespace"] == "unknown_xyz"
    assert "reason" in result

def test_mental_model_update_decision():
    assert m.mental_model_update_decision(True)["updating"] is True

def test_mental_model_update_decision_off():
    assert m.mental_model_update_decision(False)["updating"] is False

def test_client_bootstrap_decision():
    assert m.client_bootstrap_decision(True)["remote"] is True

def test_client_bootstrap_decision_off():
    assert m.client_bootstrap_decision(False)["remote"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_bank_disposition_decision():
    assert m.bank_disposition_decision(True)["disposed"] is True

def test_bank_disposition_decision_off():
    assert m.bank_disposition_decision(False)["disposed"] is False

def test_mental_model_refresh_decision():
    assert m.mental_model_refresh_decision(True)["refreshed"] is True

def test_mental_model_refresh_decision_off():
    assert m.mental_model_refresh_decision(False)["refreshed"] is False

def test_memory_list_decision():
    assert m.memory_list_decision(True)["listed"] is True

def test_memory_list_decision_off():
    assert m.memory_list_decision(False)["listed"] is False


def test_memory_type_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.memory_type_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_type_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_operation_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.operation_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.operation_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_bank_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.bank_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bank_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_retrieval_strategy_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.retrieval_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retrieval_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_recall_fusion_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.recall_fusion_decision(None)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.recall_fusion_decision(None)
    assert isinstance(r2, dict) and "reason" in r2


def test_consolidation_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.consolidation_decision(0, True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.consolidation_decision(0, True)
    assert isinstance(r2, dict) and "reason" in r2


def test_mental_model_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.mental_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mental_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_reflection_depth_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.reflection_depth_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.reflection_depth_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_token_budget_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.token_budget_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.token_budget_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_bank_mission_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.bank_mission_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bank_mission_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_directive_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.directive_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.directive_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_entity_link_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.entity_link_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.entity_link_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bank_lifecycle_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.bank_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bank_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_async_ops_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.async_ops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.async_ops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_namespace_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.namespace_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.namespace_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_bank_create_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.bank_create_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.bank_create_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_embedded_daemon_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.embedded_daemon_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.embedded_daemon_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_strategy_decision():
    import capri_runtime.hindsight_patterns as m
    r1 = m.memory_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
