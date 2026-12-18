"""Tests for the LlamaIndex patterns core (S786)."""
import capri_runtime.llamaindex_patterns as m


def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_INGESTION, m.AREA_CHUNKING, m.AREA_INDEXING, m.AREA_RETRIEVAL,
        m.AREA_SYNTHESIS, m.AREA_AGENTS,
    }


def test_classify_pattern_area_agents():
    assert m.classify_pattern_area("give agents tools over the index") == m.AREA_AGENTS


def test_classify_pattern_area_synthesis():
    assert m.classify_pattern_area("synthesize the answer from the chunks") == m.AREA_SYNTHESIS


def test_classify_pattern_area_ingestion_default():
    assert m.classify_pattern_area("parse the documents in the pipeline") == m.AREA_INGESTION


def test_select_idiom():
    assert m.select_idiom(m.AREA_RETRIEVAL) == m.IDIOMS[m.AREA_RETRIEVAL]


def test_detect_anti_pattern_index_unbuilt():
    hits = m.detect_anti_pattern("chunks not indexed")
    assert "index_unbuilt" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("chunks indexed")
    assert "index_unbuilt" not in hits


def test_detect_anti_pattern_retrieval_ungrounded():
    hits = m.detect_anti_pattern("query answered without retrieval")
    assert "retrieval_ungrounded" in hits


def test_detect_anti_pattern_agent_toolless():
    hits = m.detect_anti_pattern("an agent with no tools")
    assert "agent_toolless" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern(
        "chunks indexed with a chunk strategy, a grounded retrieval and a referenced synthesis")
    assert hits == []


def test_ingestion_step_parse():
    assert m.ingestion_step_decision("parse the documents")["ingestion_step"] == "parse"


def test_ingestion_step_chunk():
    assert m.ingestion_step_decision("chunk the docs")["ingestion_step"] == "chunk"


def test_ingestion_step_index():
    assert m.ingestion_step_decision("index the chunks")["ingestion_step"] == "index"


def test_chunk_strategy_structure():
    assert m.chunk_strategy_decision("structure aware")["chunk_strategy"] == "structure"


def test_chunk_strategy_recursive():
    assert m.chunk_strategy_decision("recursive")["chunk_strategy"] == "recursive"


def test_chunk_strategy_size():
    assert m.chunk_strategy_decision("size based")["chunk_strategy"] == "size"


def test_index_decision():
    assert m.index_decision(True)["indexed"] is True


def test_retrieval_decision():
    assert m.retrieval_decision(False)["grounded"] is False


def test_synthesis_decision():
    assert m.synthesis_decision(True)["referenced"] is True


def test_agent_tool_decision():
    assert m.agent_tool_decision(False)["tooled"] is False


def test_review_and_format():
    review = m.review_llamaindex_code("give agents tools over the index")
    assert review.area == m.AREA_AGENTS
    text = m.format_review(review)
    assert "agents" in text
    assert "idiom" in text


# --- deepened distillations (S796) ------------------------------------

def test_node_parser_on():
    assert m.node_parser_decision(True)["parsed"] is True


def test_node_parser_off():
    assert m.node_parser_decision(False)["parsed"] is False


def test_query_pipeline_on():
    assert m.query_pipeline_decision(True)["pipeline"] is True


def test_query_pipeline_off():
    assert m.query_pipeline_decision(False)["pipeline"] is False


def test_vector_store_on():
    assert m.vector_store_decision(True)["vectorized"] is True


def test_vector_store_off():
    assert m.vector_store_decision(False)["vectorized"] is False


# --- deepened-further distillations (S798) --------------------------

def test_chunk_size_tuned():
    assert m.chunk_size_decision(True)["tuned"] is True


def test_chunk_size_untuned():
    assert m.chunk_size_decision(False)["tuned"] is False


def test_retriever_on():
    assert m.retriever_decision(True)["retrieved"] is True


def test_retriever_off():
    assert m.retriever_decision(False)["retrieved"] is False


def test_query_engine_set():
    result = m.query_engine_decision("vector")
    assert result["engine"] == "vector"


def test_query_engine_default():
    assert m.query_engine_decision("")["engine"] == "default"


# --- deepened-further round 2 distillations (S799) -----------------

def test_parse_on():
    assert m.parse_decision(True)["parsed"] is True


def test_parse_off():
    assert m.parse_decision(False)["parsed"] is False


def test_benchmark_on():
    assert m.benchmark_decision(True)["benchmarked"] is True


def test_benchmark_off():
    assert m.benchmark_decision(False)["benchmarked"] is False


def test_rag_application_on():
    assert m.rag_application_decision(True)["application"] is True


def test_rag_application_off():
    assert m.rag_application_decision(False)["application"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_liteparse():
    assert m.liteparse_decision(True)["liteparse"] is True


def test_document_agent():
    assert m.document_agent_decision(True)["document_agent"] is True


def test_agentic_consumer():
    assert m.agentic_consumer_decision(True)["consumer"] is True


def test_agentic_consumer_off():
    assert m.agentic_consumer_decision(False)["consumer"] is False


# --- Anvil standard round 5 (S802) -------------------

def test_integration_scope_decision():
    result = m.integration_scope_decision("sample")
    assert result["scope"] == "sample"
    assert "reason" in result

def test_integration_scope_decision_default():
    result = m.integration_scope_decision("unknown_xyz")
    assert result["scope"] == "unknown_xyz"
    assert "reason" in result

def test_index_structure_decision():
    result = m.index_structure_decision("sample")
    assert result["structure"] == "sample"
    assert "reason" in result

def test_index_structure_decision_default():
    result = m.index_structure_decision("unknown_xyz")
    assert result["structure"] == "unknown_xyz"
    assert "reason" in result

def test_parse_split_decision():
    assert m.parse_split_decision(True)["split"] is True

def test_parse_split_decision_off():
    assert m.parse_split_decision(False)["split"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_data_connector_decision():
    assert m.data_connector_decision(True)["connected"] is True

def test_data_connector_decision_off():
    assert m.data_connector_decision(False)["connected"] is False

def test_retrieval_interface_decision():
    assert m.retrieval_interface_decision(True)["queried"] is True

def test_retrieval_interface_decision_off():
    assert m.retrieval_interface_decision(False)["queried"] is False

def test_integration_count_decision():
    assert m.integration_count_decision(True)["expanded"] is True

def test_integration_count_decision_off():
    assert m.integration_count_decision(False)["expanded"] is False


def test_ingestion_step_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.ingestion_step_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ingestion_step_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_chunk_strategy_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.chunk_strategy_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.chunk_strategy_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_node_parser_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.node_parser_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_parser_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_query_pipeline_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.query_pipeline_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.query_pipeline_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_vector_store_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.vector_store_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.vector_store_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_chunk_size_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.chunk_size_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.chunk_size_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_retriever_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.retriever_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retriever_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_query_engine_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.query_engine_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.query_engine_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_parse_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.parse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_benchmark_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.benchmark_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.benchmark_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rag_application_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.rag_application_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rag_application_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_liteparse_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.liteparse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.liteparse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_document_agent_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.document_agent_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.document_agent_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agentic_consumer_decision():
    import capri_runtime.llamaindex_patterns as m
    r1 = m.agentic_consumer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agentic_consumer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
