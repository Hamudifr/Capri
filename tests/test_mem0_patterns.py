"""Tests for the Mem0 patterns core (S775)."""
import capri_runtime.mem0_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_OPERATIONS, m.AREA_EXTRACTION, m.AREA_ENTITIES,
        m.AREA_RETRIEVAL, m.AREA_TEMPORALITY, m.AREA_LEVELS,
    }


def test_classify_pattern_area_retrieval():
    assert m.classify_pattern_area("multi-signal retrieval with bm25") == m.AREA_RETRIEVAL


def test_classify_pattern_area_temporality():
    assert m.classify_pattern_area("time-aware ranking of dated instances") == m.AREA_TEMPORALITY


def test_classify_pattern_area_entities():
    assert m.classify_pattern_area("entity linking across memories") == m.AREA_ENTITIES


def test_classify_pattern_area_operations_default():
    assert m.classify_pattern_area("a memory operation") == m.AREA_OPERATIONS


def test_select_idiom():
    assert m.select_idiom(m.AREA_EXTRACTION) == m.IDIOMS[m.AREA_EXTRACTION]


def test_detect_anti_pattern_extraction_overwriting():
    hits = m.detect_anti_pattern("an extraction that overwrites prior memories")
    assert "extraction_overwriting" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("add-only extraction with memories accumulating")
    assert "extraction_overwriting" not in hits


def test_detect_anti_pattern_level_unscoped():
    hits = m.detect_anti_pattern("memory stored without a scope")
    assert "level_unscoped" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("add-only extraction with linked entities and fused multi-signal retrieval")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_memory_operation_add():
    assert m.memory_operation_decision("store this memory")["memory_operation"] == "add"


def test_memory_operation_search():
    assert m.memory_operation_decision("search for the memory")["memory_operation"] == "search"


def test_memory_operation_get():
    assert m.memory_operation_decision("get by id")["memory_operation"] == "get"


def test_memory_operation_update():
    assert m.memory_operation_decision("update the memory")["memory_operation"] == "update"


def test_memory_operation_delete():
    assert m.memory_operation_decision("delete the memory")["memory_operation"] == "delete"


def test_extraction_additive():
    assert m.extraction_strategy_decision("a new fact")["extraction_strategy"] == "additive"


def test_extraction_overwrite():
    assert m.extraction_strategy_decision("overwrite the old memory")["extraction_strategy"] == "overwrite"


def test_entity_linking():
    result = m.entity_linking_decision("Alice is a customer")
    assert result["should_link"] is True


def test_retrieval_signals_entity():
    result = m.retrieval_signal_decision("which user prefers dark mode")
    assert "entity" in result["retrieval_signal"]


def test_retrieval_signals_plain():
    result = m.retrieval_signal_decision("what did we discuss")
    assert result["retrieval_signal"] == ["semantic", "bm25"]


def test_temporal_ranking_temporal():
    result = m.temporal_ranking_decision("what happened last week")
    assert result["time_aware"] is True


def test_temporal_ranking_current():
    result = m.temporal_ranking_decision("what is the current preference")
    assert result["time_aware"] is False


def test_memory_level_user():
    assert m.memory_level_decision("user profile")["memory_level"] == "user"


def test_memory_level_session():
    assert m.memory_level_decision("this conversation")["memory_level"] == "session"


def test_memory_level_agent():
    assert m.memory_level_decision("the assistant runtime")["memory_level"] == "agent"


def test_memory_level_unscoped():
    assert m.memory_level_decision("global")["memory_level"] == "unscoped"


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_mem0_code("multi-signal retrieval with bm25")
    assert review.area == m.AREA_RETRIEVAL
    text = m.format_review(review)
    assert "retrieval" in text
    assert "idiom" in text


# --- deepened distillations (S793) ------------------------------------

def test_update_strategy_delete():
    result = m.update_strategy_decision("delete stale")
    assert result["strategy"] == "delete"


def test_update_strategy_update():
    result = m.update_strategy_decision("update existing")
    assert result["strategy"] == "update"


def test_search_filter_applied():
    assert m.search_filter_decision(2)["filtered"] is True


def test_search_filter_none():
    assert m.search_filter_decision(0)["filtered"] is False


def test_pruning_audited():
    assert m.memory_pruning_decision(True)["audited"] is True


def test_pruning_off():
    assert m.memory_pruning_decision(False)["audited"] is False


# --- deepened-further distillations (S798) --------------------------

def test_vector_store_on():
    assert m.vector_store_decision(True)["vectorized"] is True


def test_vector_store_off():
    assert m.vector_store_decision(False)["vectorized"] is False


def test_history_tracked():
    assert m.history_decision(True)["tracked"] is True


def test_history_untracked():
    assert m.history_decision(False)["tracked"] is False


def test_entity_extraction_on():
    assert m.entity_extraction_decision(True)["extracted"] is True


def test_entity_extraction_off():
    assert m.entity_extraction_decision(False)["extracted"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_entity_type_set():
    result = m.entity_type_decision("PERSON")
    assert result["typed"] is True and result["entity_type"] == "PERSON"


def test_entity_type_missing():
    assert m.entity_type_decision("")["typed"] is False


def test_batch_extraction_on():
    assert m.batch_extraction_decision(True)["batched"] is True


def test_batch_extraction_off():
    assert m.batch_extraction_decision(False)["batched"] is False


def test_generic_entity_filtered():
    assert m.generic_entity_decision(True)["generic"] is True


def test_generic_entity_kept():
    assert m.generic_entity_decision(False)["generic"] is False


# --- Anvil standard top-up (S800) -----------------

def test_add_scope_user():
    assert m.add_scope_decision("user")["add_scope"] == "user"


def test_add_scope_session():
    assert m.add_scope_decision("session")["add_scope"] == "session"


# --- Anvil standard round 4 (S801) -----------------

def test_memory_get():
    assert m.memory_get_decision(True)["retrieved"] is True


def test_memory_type():
    assert m.memory_type_decision("user")["memory_type"] == "user"


def test_memory_type_default():
    assert m.memory_type_decision("")["memory_type"] == "general"


def test_history_record():
    assert m.history_record_decision(True)["recorded"] is True


def test_history_record_off():
    assert m.history_record_decision(False)["recorded"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_entity_source_decision():
    result = m.entity_source_decision("sample")
    assert result["source"] == "sample"
    assert "reason" in result

def test_entity_source_decision_default():
    result = m.entity_source_decision("unknown_xyz")
    assert result["source"] == "unknown_xyz"
    assert "reason" in result

def test_entity_span_decision():
    assert m.entity_span_decision(True)["overlapping"] is True

def test_entity_span_decision_off():
    assert m.entity_span_decision(False)["overlapping"] is False

def test_entity_batch_decision():
    assert m.entity_batch_decision(True)["batched"] is True

def test_entity_batch_decision_off():
    assert m.entity_batch_decision(False)["batched"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_search_param_decision():
    assert m.search_param_decision(True)["bounded"] is True

def test_search_param_decision_off():
    assert m.search_param_decision(False)["bounded"] is False

def test_entity_collection_decision():
    assert m.entity_collection_decision(True)["derived"] is True

def test_entity_collection_decision_off():
    assert m.entity_collection_decision(False)["derived"] is False

def test_memory_async_decision():
    assert m.memory_async_decision(True)["async_mode"] is True

def test_memory_async_decision_off():
    assert m.memory_async_decision(False)["async_mode"] is False


def test_memory_operation_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.memory_operation_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_operation_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_extraction_strategy_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.extraction_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.extraction_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_entity_linking_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.entity_linking_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.entity_linking_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_retrieval_signal_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.retrieval_signal_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retrieval_signal_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_temporal_ranking_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.temporal_ranking_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.temporal_ranking_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_level_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.memory_level_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_level_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_update_strategy_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.update_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.update_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_search_filter_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.search_filter_decision(0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_filter_decision(0)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_pruning_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.memory_pruning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_pruning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vector_store_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.vector_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vector_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_history_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.history_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.history_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_entity_extraction_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.entity_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.entity_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_entity_type_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.entity_type_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.entity_type_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_batch_extraction_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.batch_extraction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.batch_extraction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_generic_entity_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.generic_entity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.generic_entity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_add_scope_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.add_scope_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.add_scope_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_get_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.memory_get_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_get_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_memory_type_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.memory_type_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_type_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_history_record_decision():
    import capri_runtime.mem0_patterns as m
    r1 = m.history_record_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.history_record_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
