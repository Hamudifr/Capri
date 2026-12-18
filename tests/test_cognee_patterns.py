"""Tests for the Cognee patterns core (S773)."""
import capri_runtime.cognee_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_OPERATIONS, m.AREA_INGESTION, m.AREA_RETRIEVAL,
        m.AREA_EXTRACTION, m.AREA_DISTILLATION, m.AREA_STORAGE,
    }


def test_classify_pattern_area_distillation():
    assert m.classify_pattern_area("distill session lessons into memory") == m.AREA_DISTILLATION


def test_classify_pattern_area_ingestion():
    assert m.classify_pattern_area("ingest documents into the graph") == m.AREA_INGESTION


def test_classify_pattern_area_retrieval():
    assert m.classify_pattern_area("select graph and vector context at query time") == m.AREA_RETRIEVAL


def test_classify_pattern_area_operations_default():
    assert m.classify_pattern_area("a memory operation") == m.AREA_OPERATIONS


def test_select_idiom():
    assert m.select_idiom(m.AREA_DISTILLATION) == m.IDIOMS[m.AREA_DISTILLATION]


def test_detect_anti_pattern_provenance_lost():
    hits = m.detect_anti_pattern("a derived fact with no provenance")
    assert "provenance_lost" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("a derived fact with provenance tracked to source")
    assert "provenance_lost" not in hits


def test_detect_anti_pattern_ingestion_skipped():
    hits = m.detect_anti_pattern("content stored without ingestion")
    assert "ingestion_skipped" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("cognified content with extracted entities and tracked provenance")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_memory_operation_remember():
    assert m.memory_operation_decision("store this content")["memory_operation"] == "remember"


def test_memory_operation_cognify():
    assert m.memory_operation_decision("ingest into the graph")["memory_operation"] == "cognify"


def test_memory_operation_recall():
    assert m.memory_operation_decision("search the memory")["memory_operation"] == "recall"


def test_memory_operation_distill():
    assert m.memory_operation_decision("curate session lessons")["memory_operation"] == "distill"


def test_ingestion_path_text():
    assert m.ingestion_path_decision("a document")["ingestion_path"] == "text"


def test_ingestion_path_code():
    assert m.ingestion_path_decision("source code repository")["ingestion_path"] == "code"


def test_ingestion_path_session():
    assert m.ingestion_path_decision("a conversation")["ingestion_path"] == "session"


def test_retrieval_context_code():
    result = m.retrieval_context_decision("find the function implementation")
    assert "code" in result["retrieval_context"]


def test_retrieval_context_plain():
    result = m.retrieval_context_decision("what is the decision")
    assert result["retrieval_context"] == ["graph", "vector"]


def test_extraction_targets_default():
    result = m.extraction_target_decision("some content")
    assert set(result["extraction_target"]) == {"entities", "relationships", "chunks"}


def test_distillation_ok():
    result = m.distillation_decision("learned a fix for the build")
    assert result["should_distill"] is True


def test_distillation_noise():
    result = m.distillation_decision("raw transcript noise")
    assert result["should_distill"] is False


def test_provenance_derived():
    result = m.provenance_decision("a derived fact from summarization")
    assert result["should_track"] is True


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_cognee_code("distill session lessons into memory")
    assert review.area == m.AREA_DISTILLATION
    text = m.format_review(review)
    assert "distillation" in text
    assert "idiom" in text


# --- deepened distillations (S793) ------------------------------------

def test_cognify_target_code():
    result = m.cognify_target_decision("the codebase")
    assert result["target"] == "code"


def test_cognify_target_text():
    result = m.cognify_target_decision("a document")
    assert result["target"] == "text"


def test_symbol_graph_code():
    assert m.symbol_graph_decision(True)["symbol_graph"] is True


def test_symbol_graph_non_code():
    assert m.symbol_graph_decision(False)["symbol_graph"] is False


def test_vector_index_built():
    assert m.vector_index_decision(True)["indexed"] is True


def test_vector_index_not_built():
    assert m.vector_index_decision(False)["indexed"] is False


# --- deepened-further distillations (S798) --------------------------

def test_distillation_scope_graph():
    assert m.distillation_scope_decision("graph")["scope"] == "graph"


def test_distillation_scope_session():
    assert m.distillation_scope_decision("session")["scope"] == "session"


def test_chunk_on():
    assert m.chunk_decision(True)["chunked"] is True


def test_chunk_off():
    assert m.chunk_decision(False)["chunked"] is False


def test_graph_context_on():
    assert m.graph_context_decision(True)["graph_context"] is True


def test_graph_context_off():
    assert m.graph_context_decision(False)["graph_context"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_graph_schema_on():
    assert m.graph_schema_decision(True)["schema"] is True


def test_graph_schema_off():
    assert m.graph_schema_decision(False)["schema"] is False


def test_graph_spec_specified():
    assert m.graph_spec_decision(True)["specified"] is True


def test_graph_spec_unspecified():
    assert m.graph_spec_decision(False)["specified"] is False


def test_ingest_on():
    assert m.ingest_decision(True)["ingested"] is True


def test_ingest_off():
    assert m.ingest_decision(False)["ingested"] is False


# --- Anvil standard top-up (S800) -----------------

def test_query_mode_hybrid():
    assert m.query_mode_decision("hybrid")["query_mode"] == "hybrid"


def test_query_mode_graph():
    assert m.query_mode_decision("graph")["query_mode"] == "graph"


# --- Anvil standard round 4 (S801) -----------------

def test_entry_type():
    assert m.entry_type_decision("session")["entry_type"] == "session"


def test_entry_type_default():
    assert m.entry_type_decision("")["entry_type"] == "generic"


def test_remember():
    assert m.remember_decision(True)["remember"] is True


def test_session_pin():
    assert m.session_pin_decision(True)["pinned"] is True


def test_session_pin_off():
    assert m.session_pin_decision(False)["pinned"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_lazy_export_decision():
    assert m.lazy_export_decision(True)["lazy"] is True

def test_lazy_export_decision_off():
    assert m.lazy_export_decision(False)["lazy"] is False

def test_pipeline_stage_decision():
    result = m.pipeline_stage_decision("sample")
    assert result["stage"] == "sample"
    assert "reason" in result

def test_pipeline_stage_decision_default():
    result = m.pipeline_stage_decision("unknown_xyz")
    assert result["stage"] == "unknown_xyz"
    assert "reason" in result

def test_improve_stage_decision():
    assert m.improve_stage_decision(True)["improving"] is True

def test_improve_stage_decision_off():
    assert m.improve_stage_decision(False)["improving"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_memory_entry_kind_decision():
    result = m.memory_entry_kind_decision("sample")
    assert result["kind"] == "sample"
    assert "reason" in result

def test_memory_entry_kind_decision_default():
    result = m.memory_entry_kind_decision("unknown_xyz")
    assert result["kind"] == "unknown_xyz"
    assert "reason" in result

def test_scope_normalization_decision():
    assert m.scope_normalization_decision(True)["normalized"] is True

def test_scope_normalization_decision_off():
    assert m.scope_normalization_decision(False)["normalized"] is False

def test_feedback_entry_decision():
    assert m.feedback_entry_decision(True)["recorded"] is True

def test_feedback_entry_decision_off():
    assert m.feedback_entry_decision(False)["recorded"] is False


def test_memory_operation_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.memory_operation_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.memory_operation_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_ingestion_path_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.ingestion_path_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ingestion_path_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_retrieval_context_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.retrieval_context_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retrieval_context_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_extraction_target_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.extraction_target_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.extraction_target_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_distillation_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.distillation_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.distillation_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_provenance_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.provenance_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.provenance_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_cognify_target_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.cognify_target_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cognify_target_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_symbol_graph_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.symbol_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.symbol_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vector_index_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.vector_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vector_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_distillation_scope_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.distillation_scope_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.distillation_scope_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_chunk_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.chunk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.chunk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graph_context_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.graph_context_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graph_context_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graph_schema_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.graph_schema_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graph_schema_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graph_spec_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.graph_spec_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graph_spec_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_ingest_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.ingest_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ingest_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_query_mode_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.query_mode_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.query_mode_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_entry_type_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.entry_type_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.entry_type_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_remember_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.remember_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.remember_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_session_pin_decision():
    import capri_runtime.cognee_patterns as m
    r1 = m.session_pin_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.session_pin_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
