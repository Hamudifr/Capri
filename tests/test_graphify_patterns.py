"""Tests for graphify_patterns."""

import pytest

from capri_runtime import graphify_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_PROVENANCE, m.AREA_INTEGRITY, m.AREA_SURPRISE,
        m.AREA_QUESTIONS, m.AREA_NOISE, m.AREA_CYCLES,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_PROVENANCE", "AREA_INTEGRITY", "AREA_SURPRISE",
        "AREA_QUESTIONS", "AREA_NOISE", "AREA_CYCLES",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Provenance tags every finding with a confidence tier so the audit trail stays honest.') == m.AREA_PROVENANCE
    assert m.classify_pattern_area('Integrity gates check the graph for dangling endpoints and shrink risk.') == m.AREA_INTEGRITY
    assert m.classify_pattern_area('Surprise scoring ranks non-obvious connections by bridge node and peripheral reach.') == m.AREA_SURPRISE
    assert m.classify_pattern_area('Question generation derives a review question from isolated node and low cohesion signals.') == m.AREA_QUESTIONS
    assert m.classify_pattern_area('Noise exclusion keeps builtin labels, file hubs, and concept nodes out of the ranking.') == m.AREA_NOISE
    assert m.classify_pattern_area('Cycle detection finds circular dependencies at the file level.') == m.AREA_CYCLES


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_PROVENANCE) == m.IDIOMS[m.AREA_PROVENANCE]
    assert m.select_idiom(m.AREA_INTEGRITY) == m.IDIOMS[m.AREA_INTEGRITY]
    assert m.select_idiom(m.AREA_SURPRISE) == m.IDIOMS[m.AREA_SURPRISE]
    assert m.select_idiom(m.AREA_QUESTIONS) == m.IDIOMS[m.AREA_QUESTIONS]
    assert m.select_idiom(m.AREA_NOISE) == m.IDIOMS[m.AREA_NOISE]
    assert m.select_idiom(m.AREA_CYCLES) == m.IDIOMS[m.AREA_CYCLES]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('relationship stated as fact with no evidence', ['invented_edge'])),
        (('uncertain relationship omitted instead of flagged', ['ambiguity_hidden'])),
        (('graph integrity problem not surfaced', ['corruption_hidden'])),
        (('file partly read but treated as fully extracted', ['coverage_skipped'])),
        (('noise node ranked as a real abstraction', ['noise_ranked'])),
        (('circular dependency not detected', ['cycle_ignored'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Tag every finding with its provenance tier, never invent a relationship; Gate the graph with integrity checks before trusting it; Score findings by surprise, suppressing resolver pollution; Generate review questions from signals, interleaving types; Exclude noise from rankings, rank real abstractions only; Detect cycles at the file level, excluding erased imports') == []


def test_review_is_frozen_dataclass():
    review = m.review_graphify_code('Tag every finding with its provenance tier, never invent a relationship; Gate the graph with integrity checks before trusting it; Score findings by surprise, suppressing resolver pollution; Generate review questions from signals, interleaving types; Exclude noise from rankings, rank real abstractions only; Detect cycles at the file level, excluding erased imports')
    assert review.area == m.classify_pattern_area('Tag every finding with its provenance tier, never invent a relationship; Gate the graph with integrity checks before trusting it; Score findings by surprise, suppressing resolver pollution; Generate review questions from signals, interleaving types; Exclude noise from rankings, rank real abstractions only; Detect cycles at the file level, excluding erased imports')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_graphify_code('Tag every finding with its provenance tier, never invent a relationship; Gate the graph with integrity checks before trusting it; Score findings by surprise, suppressing resolver pollution; Generate review questions from signals, interleaving types; Exclude noise from rankings, rank real abstractions only; Detect cycles at the file level, excluding erased imports')
    out = m.format_review(review)
    assert "# Graphify Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['relationship stated as fact with no evidence', 'uncertain relationship omitted instead of flagged', 'graph integrity problem not surfaced', 'file partly read but treated as fully extracted', 'noise node ranked as a real abstraction', 'circular dependency not detected'])
    review = m.review_graphify_code(code)
    assert set(review.anti_patterns) == {'invented_edge', 'ambiguity_hidden', 'corruption_hidden', 'coverage_skipped', 'noise_ranked', 'cycle_ignored'}


def test_provenance_tiers_shape():
    assert m.PROVENANCE_TIERS == (m.EXTRACTED, m.INFERRED, m.AMBIGUOUS)
    assert len(m.PROVENANCE_TIERS) == 3
    assert m.EXTRACTED == "EXTRACTED"
    assert m.INFERRED == "INFERRED"
    assert m.AMBIGUOUS == "AMBIGUOUS"


def test_classify_provenance_extracted():
    assert m.classify_provenance('This import statement is explicit in the source') == m.EXTRACTED
    assert m.classify_provenance('a direct call seen directly in the file') == m.EXTRACTED


def test_classify_provenance_inferred():
    assert m.classify_provenance('a reasonable deduction from a shared data structure') == m.INFERRED
    assert m.classify_provenance('an implied dependency via co-occurrence') == m.INFERRED


def test_classify_provenance_ambiguous():
    assert m.classify_provenance('this relationship is uncertain and flagged for review') == m.AMBIGUOUS
    assert m.classify_provenance('a speculative link we cannot confirm') == m.AMBIGUOUS


def test_classify_provenance_defaults_to_ambiguous():
    # No marker matches -> flag for review rather than assert or omit.
    assert m.classify_provenance('some relationship between two things') == m.AMBIGUOUS
    assert m.classify_provenance('') == m.AMBIGUOUS


def test_score_surprise_confidence_weighting():
    assert m.score_surprise(confidence=m.EXTRACTED) == 1
    assert m.score_surprise(confidence=m.INFERRED) == 2
    assert m.score_surprise(confidence=m.AMBIGUOUS) == 3


def test_score_surprise_structural_bonuses():
    # EXTRACTED (1) + cross-file-type (2) + cross-community (1) + peripheral (1)
    assert m.score_surprise(confidence=m.EXTRACTED, crosses_file_type=True,
                            crosses_community=True, peripheral_to_hub=True) == 5


def test_score_surprise_semantic_similarity_multiplier():
    # EXTRACTED (1) * 1.5 = 1 (int truncation); INFERRED (2) * 1.5 = 3
    assert m.score_surprise(confidence=m.INFERRED, is_semantic_similarity=True) == 3


def test_score_surprise_resolver_pollution_suppresses_bonuses():
    # Resolver pollution zeroes the confidence bonus and suppresses all
    # structural bonuses -> score 0.
    assert m.score_surprise(confidence=m.INFERRED, crosses_file_type=True,
                            crosses_community=True, peripheral_to_hub=True,
                            resolver_pollution=True) == 0


def test_question_types_shape():
    assert set(m.QUESTION_TYPES) == {'ambiguous_edge', 'bridge_node', 'verify_inferred', 'isolated_nodes', 'low_cohesion'}
    for qtype, description in m.QUESTION_TYPES.items():
        assert isinstance(qtype, str) and isinstance(description, str) and description


def test_question_type_for_signals():
    assert m.question_type_for('an ambiguous edge') == 'ambiguous_edge'
    assert m.question_type_for('a bridge node with high betweenness') == 'bridge_node'
    assert m.question_type_for('verify the inferred relationships') == 'verify_inferred'
    assert m.question_type_for('an isolated node with no edges') == 'isolated_nodes'
    assert m.question_type_for('a community with low cohesion') == 'low_cohesion'


def test_question_type_for_defaults_to_ambiguous():
    assert m.question_type_for('some unclassified signal') == 'ambiguous_edge'
    assert m.question_type_for('') == 'ambiguous_edge'


def test_graphify_ladder_query_when_graph_exists():
    assert m.graphify_ladder(graph_exists=True) == 'query'
    # A graph existing wins even when a structural question is asked.
    assert m.graphify_ladder(graph_exists=True, structural=True) == 'query'


def test_graphify_ladder_grep_for_one_lookup():
    assert m.graphify_ladder(graph_exists=False, one_lookup=True) == 'grep'


def test_graphify_ladder_build_for_many_or_structural():
    assert m.graphify_ladder(graph_exists=False, many_questions=True) == 'build'
    assert m.graphify_ladder(graph_exists=False, structural=True) == 'build'
    # one_lookup + structural -> build, not grep
    assert m.graphify_ladder(graph_exists=False, one_lookup=True, structural=True) == 'build'


def test_check_integrity_clean():
    assert m.check_integrity() == []


def test_check_integrity_reports_each_flag():
    warnings = m.check_integrity(empty=True, dangling=True, shrink_risk=True, coverage_complete=False)
    assert len(warnings) == 4
    assert any("empty" in w for w in warnings)
    assert any("dangling" in w for w in warnings)
    assert any("shrink" in w for w in warnings)
    assert any("coverage" in w for w in warnings)


def test_check_integrity_partial():
    warnings = m.check_integrity(dangling=True, coverage_complete=True)
    assert len(warnings) == 1
    assert "dangling" in warnings[0]


def test_detect_cycles_finds_simple_cycle():
    edges = [("a.py", "b.py"), ("b.py", "a.py")]
    cycles = m.detect_cycles(edges)
    assert cycles == [["a.py", "b.py"]]


def test_detect_cycles_finds_three_cycle():
    edges = [("a.py", "b.py"), ("b.py", "c.py"), ("c.py", "a.py")]
    cycles = m.detect_cycles(edges)
    assert cycles == [["a.py", "b.py", "c.py"]]


def test_detect_cycles_no_cycle():
    edges = [("a.py", "b.py"), ("b.py", "c.py")]
    assert m.detect_cycles(edges) == []


def test_detect_cycles_dedup_by_rotation():
    # The same 2-cycle expressed with either endpoint first is one cycle.
    edges = [("a.py", "b.py"), ("b.py", "a.py")]
    cycles = m.detect_cycles(edges)
    assert len(cycles) == 1


def test_detect_cycles_respects_max_length():
    edges = [("a.py", "b.py"), ("b.py", "c.py"), ("c.py", "d.py"), ("d.py", "a.py")]
    # A 4-cycle exists; max_cycle_length=3 should not return it.
    assert m.detect_cycles(edges, max_cycle_length=3) == []
    assert m.detect_cycles(edges, max_cycle_length=4) == [["a.py", "b.py", "c.py", "d.py"]]


def test_detect_cycles_top_n_bound():
    # Two disjoint 2-cycles; top_n=1 returns only the first (sorted).
    edges = [("a.py", "b.py"), ("b.py", "a.py"), ("c.py", "d.py"), ("d.py", "c.py")]
    cycles = m.detect_cycles(edges, top_n=1)
    assert len(cycles) == 1
    assert cycles[0][0] == "a.py"


def test_is_noise_node_builtin_label():
    assert m.is_noise_node("Path", "src/util.py") is True
    assert m.is_noise_node("str", "src/util.py") is True


def test_is_noise_node_real_abstraction():
    assert m.is_noise_node("AuthModule", "src/auth/session.py") is False


def test_is_noise_node_file_hub():
    # Label matches the source filename -> file hub, excluded.
    assert m.is_noise_node("session.py", "src/auth/session.py") is True
    assert m.is_noise_node("session", "src/auth/session.py") is True


def test_is_noise_node_concept_node():
    # Empty source_file -> concept node, excluded.
    assert m.is_noise_node("Authentication", "") is True
    # Extensionless source_file -> concept node, excluded.
    assert m.is_noise_node("Authentication", "concepts/authentication") is True


def test_is_noise_node_json_key():
    assert m.is_noise_node("dependencies", "package.json") is True
    assert m.is_noise_node("name", "config.json") is True


def test_is_noise_node_empty_label():
    assert m.is_noise_node("", "src/util.py") is True
    assert m.is_noise_node(None, "src/util.py") is True


def test_graphify_patterns_provenance_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_provenance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_provenance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_integrity_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_integrity_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_integrity_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_surprise_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_surprise_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_surprise_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_questions_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_questions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_questions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_noise_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_noise_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_noise_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_cycles_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_cycles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_cycles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_anti_invented_edge_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_anti_invented_edge_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_anti_invented_edge_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_anti_ambiguity_hidden_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_anti_ambiguity_hidden_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_anti_ambiguity_hidden_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_anti_corruption_hidden_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_anti_corruption_hidden_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_anti_corruption_hidden_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_anti_coverage_skipped_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_anti_coverage_skipped_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_anti_coverage_skipped_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_anti_noise_ranked_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_anti_noise_ranked_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_anti_noise_ranked_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_graphify_patterns_anti_cycle_ignored_decision():
    import capri_runtime.graphify_patterns as m
    r1 = m.graphify_patterns_anti_cycle_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.graphify_patterns_anti_cycle_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
