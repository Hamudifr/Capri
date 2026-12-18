"""Tests for the Graphiti patterns core (S774)."""
import capri_runtime.graphiti_patterns as m


# --- areas, idioms, anti-patterns ------------------------------------

def test_pattern_areas_complete():
    assert set(m.PATTERN_AREAS) == {
        m.AREA_NODES, m.AREA_EDGES, m.AREA_EPISODES,
        m.AREA_TEMPORALITY, m.AREA_RETRIEVAL, m.AREA_ONTOLOGY,
    }


def test_classify_pattern_area_temporality():
    assert m.classify_pattern_area("set a validity window for an edge") == m.AREA_TEMPORALITY


def test_classify_pattern_area_retrieval():
    assert m.classify_pattern_area("rerank hybrid retrieval with rrf") == m.AREA_RETRIEVAL


def test_classify_pattern_area_episodes():
    assert m.classify_pattern_area("keep episode provenance for facts") == m.AREA_EPISODES


def test_classify_pattern_area_nodes_default():
    assert m.classify_pattern_area("a context graph node") == m.AREA_NODES


def test_select_idiom():
    assert m.select_idiom(m.AREA_TEMPORALITY) == m.IDIOMS[m.AREA_TEMPORALITY]


def test_detect_anti_pattern_validity_missing():
    hits = m.detect_anti_pattern("an edge fact with no validity window")
    assert "validity_missing" in hits


def test_detect_anti_pattern_suppressed_by_guard():
    hits = m.detect_anti_pattern("an edge with a validity window (valid_at set)")
    assert "validity_missing" not in hits


def test_detect_anti_pattern_history_discarded():
    hits = m.detect_anti_pattern("a superseded fact discarded instead of invalidated")
    assert "history_discarded" in hits


def test_detect_anti_pattern_clean():
    hits = m.detect_anti_pattern("a fact with a validity window, episode provenance, and typed ontology")
    assert hits == []


# --- distillations ----------------------------------------------------

def test_node_kind_entity():
    assert m.node_kind_decision("a person or product")["node_kind"] == "entity"


def test_node_kind_episodic():
    assert m.node_kind_decision("an ingested episode")["node_kind"] == "episodic"


def test_node_kind_community():
    assert m.node_kind_decision("a community cluster")["node_kind"] == "community"


def test_node_kind_saga():
    assert m.node_kind_decision("a multi-step saga narrative")["node_kind"] == "saga"


def test_edge_validity_ok():
    result = m.edge_validity_decision("Kendra loves Adidas", "2026-03", "2026-09")
    assert result["has_validity"] is True


def test_edge_validity_missing():
    result = m.edge_validity_decision("a fact")
    assert result["has_validity"] is False


def test_temporal_query_temporal():
    assert m.temporal_query_decision("what was true before 2025")["temporal_query"] == "temporal"


def test_temporal_query_current():
    assert m.temporal_query_decision("what is true now")["temporal_query"] == "current"


def test_reranker_multi():
    result = m.retrieval_reranker_decision(["semantic", "keyword", "graph"])
    assert result["reranker"] == "rrf"


def test_reranker_single():
    result = m.retrieval_reranker_decision(["semantic"])
    assert result["reranker"] is None


def test_provenance_derived():
    result = m.provenance_decision("a derived fact from summarization")
    assert result["should_trace"] is True


def test_ontology_typed():
    result = m.ontology_decision("define a custom entity type")
    assert result["should_type"] is True


# --- review -----------------------------------------------------------

def test_review_and_format():
    review = m.review_graphiti_code("set a validity window for an edge")
    assert review.area == m.AREA_TEMPORALITY
    text = m.format_review(review)
    assert "temporality" in text
    assert "idiom" in text


# --- deepened distillations (S793) ------------------------------------

def test_episode_grounded():
    assert m.episode_decision(True)["grounded"] is True


def test_episode_not_grounded():
    assert m.episode_decision(False)["grounded"] is False


def test_saga_decision_true():
    assert m.saga_decision(True)["saga"] is True


def test_saga_decision_false():
    assert m.saga_decision(False)["saga"] is False


def test_mmr_diversity_balanced():
    result = m.mmr_diversity_decision(0.7)
    assert result["mmr"] is True and result["diversity"] == 0.7


def test_mmr_diversity_full():
    result = m.mmr_diversity_decision(1.0)
    assert result["diversity"] == 1.0


# --- deepened-further distillations (S798) --------------------------

def test_community_node_on():
    assert m.community_node_decision(True)["communities"] is True


def test_community_node_off():
    assert m.community_node_decision(False)["communities"] is False


def test_episodic_edge_on():
    assert m.episodic_edge_decision(True)["episodic"] is True


def test_episodic_edge_off():
    assert m.episodic_edge_decision(False)["episodic"] is False


def test_temporal_validity_on():
    assert m.temporal_validity_decision(True)["temporal"] is True


def test_temporal_validity_off():
    assert m.temporal_validity_decision(False)["temporal"] is False


# --- deepened-further round 2 distillations (S799) -----------------

def test_search_limit_bounded():
    result = m.search_limit_decision(5)
    assert result["bounded"] is True and result["limit"] == 5


def test_search_limit_default():
    result = m.search_limit_decision(0)
    assert result["bounded"] is True and result["limit"] == 10


def test_search_method_bfs():
    assert m.search_method_decision("bfs")["search_method"] == "bfs"


def test_search_method_cosine():
    assert m.search_method_decision("cosine similarity")["search_method"] == "cosine_similarity"


def test_min_score_filtered():
    result = m.min_score_decision(0.3)
    assert result["filtered"] is True and result["min_score"] == 0.3


def test_min_score_unfiltered():
    assert m.min_score_decision(0.0)["filtered"] is False


# --- Anvil standard round 4 (S801) -----------------

def test_edge_kind_community():
    assert m.edge_kind_decision("community")["edge_kind"] == "community"


def test_edge_kind_next():
    assert m.edge_kind_decision("next_episode")["edge_kind"] == "next_episode"


def test_node_label_valid():
    assert m.node_label_decision("entity")["valid"] is True


def test_node_label_empty():
    assert m.node_label_decision("")["valid"] is False


def test_saga_node():
    assert m.saga_node_decision(True)["saga_node"] is True


# --- Anvil standard round 5 (S802) -------------------

def test_search_kind_decision():
    result = m.search_kind_decision("sample")
    assert result["method"] == "sample"
    assert "reason" in result

def test_search_kind_decision_default():
    result = m.search_kind_decision("unknown_xyz")
    assert result["method"] == "unknown_xyz"
    assert "reason" in result

def test_episode_add_decision():
    assert m.episode_add_decision(True)["bulk"] is True

def test_episode_add_decision_off():
    assert m.episode_add_decision(False)["bulk"] is False

def test_saga_scope_decision():
    assert m.saga_scope_decision(True)["scoped"] is True

def test_saga_scope_decision_off():
    assert m.saga_scope_decision(False)["scoped"] is False


# --- Anvil standard round 6 (S803) -------------------

def test_node_family_decision():
    result = m.node_family_decision("sample")
    assert result["family"] == "sample"
    assert "reason" in result

def test_node_family_decision_default():
    result = m.node_family_decision("unknown_xyz")
    assert result["family"] == "unknown_xyz"
    assert "reason" in result

def test_edge_family_decision():
    result = m.edge_family_decision("sample")
    assert result["family"] == "sample"
    assert "reason" in result

def test_edge_family_decision_default():
    result = m.edge_family_decision("unknown_xyz")
    assert result["family"] == "unknown_xyz"
    assert "reason" in result

def test_episode_type_decision():
    assert m.episode_type_decision(True)["typed"] is True

def test_episode_type_decision_off():
    assert m.episode_type_decision(False)["typed"] is False


def test_node_kind_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.node_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_edge_validity_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.edge_validity_decision("", None, None)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.edge_validity_decision("", None, None)
    assert isinstance(r2, dict) and "reason" in r2


def test_temporal_query_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.temporal_query_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.temporal_query_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_retrieval_reranker_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.retrieval_reranker_decision(None)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.retrieval_reranker_decision(None)
    assert isinstance(r2, dict) and "reason" in r2


def test_provenance_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.provenance_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.provenance_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_ontology_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.ontology_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.ontology_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_episode_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.episode_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.episode_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_saga_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.saga_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.saga_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mmr_diversity_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.mmr_diversity_decision(0.0, 0.0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mmr_diversity_decision(0.0, 0.0)
    assert isinstance(r2, dict) and "reason" in r2


def test_community_node_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.community_node_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.community_node_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_episodic_edge_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.episodic_edge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.episodic_edge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_temporal_validity_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.temporal_validity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.temporal_validity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_limit_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.search_limit_decision(0, 0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_limit_decision(0, 0)
    assert isinstance(r2, dict) and "reason" in r2


def test_search_method_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.search_method_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.search_method_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_min_score_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.min_score_decision(0.0, 0.0)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.min_score_decision(0.0, 0.0)
    assert isinstance(r2, dict) and "reason" in r2


def test_edge_kind_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.edge_kind_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.edge_kind_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_node_label_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.node_label_decision("")
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.node_label_decision("")
    assert isinstance(r2, dict) and "reason" in r2


def test_saga_node_decision():
    import capri_runtime.graphiti_patterns as m
    r1 = m.saga_node_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.saga_node_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
