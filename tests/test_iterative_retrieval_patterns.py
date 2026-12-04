"""Tests for iterative_retrieval_patterns."""

import pytest

from capri_runtime import iterative_retrieval_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_BROAD, m.AREA_TERMS, m.AREA_GAPS,
        m.AREA_STOP, m.AREA_EXCLUDE, m.AREA_REFINE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_BROAD", "AREA_TERMS", "AREA_GAPS",
        "AREA_STOP", "AREA_EXCLUDE", "AREA_REFINE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Broad start starts broad and narrows progressively with initial queries.') == m.AREA_BROAD
    assert m.classify_pattern_area('Terminology learning learns codebase naming conventions from the first cycle.') == m.AREA_TERMS
    assert m.classify_pattern_area('Gap tracking tracks what is missing to drive refinement.') == m.AREA_GAPS
    assert m.classify_pattern_area('Relevance stopping stops at good enough with sufficient high-relevance context.') == m.AREA_STOP
    assert m.classify_pattern_area('Exclusion excludes low-relevance and irrelevant files confidently.') == m.AREA_EXCLUDE
    assert m.classify_pattern_area('Refinement cycles iterates retrieval refined across multiple iteration passes.') == m.AREA_REFINE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_BROAD) == m.IDIOMS[m.AREA_BROAD]
    assert m.select_idiom(m.AREA_TERMS) == m.IDIOMS[m.AREA_TERMS]
    assert m.select_idiom(m.AREA_GAPS) == m.IDIOMS[m.AREA_GAPS]
    assert m.select_idiom(m.AREA_STOP) == m.IDIOMS[m.AREA_STOP]
    assert m.select_idiom(m.AREA_EXCLUDE) == m.IDIOMS[m.AREA_EXCLUDE]
    assert m.select_idiom(m.AREA_REFINE) == m.IDIOMS[m.AREA_REFINE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('initial queries over-specified instead of starting broad', ['over_specified_query'])),
        (('missing context not tracked to drive refinement', ['no_gap_tracking'])),
        (('retrieval continued past good enough with diminishing returns', ['never_stop'])),
        (('low-relevance files kept in the retrieval set', ['keep_low_relevance'])),
        (('retrieval performed in a single pass without refinement', ['single_pass'])),
        (('irrelevant files not excluded from the retrieval set', ['no_exclusion'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Retrieval starts broad and narrows progressively, terminology is learned from the first pass, gaps are tracked, and low-relevance files are excluded.') == []


def test_review_is_frozen_dataclass():
    review = m.review_iterative_retrieval_code('Retrieval starts broad and narrows progressively, terminology is learned from the first pass, gaps are tracked, and low-relevance files are excluded.')
    assert review.area == m.classify_pattern_area('Retrieval starts broad and narrows progressively, terminology is learned from the first pass, gaps are tracked, and low-relevance files are excluded.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_iterative_retrieval_code('Retrieval starts broad and narrows progressively, terminology is learned from the first pass, gaps are tracked, and low-relevance files are excluded.')
    out = m.format_review(review)
    assert "# Iterative Retrieval Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['initial queries over-specified instead of starting broad', 'missing context not tracked to drive refinement', 'retrieval continued past good enough with diminishing returns', 'low-relevance files kept in the retrieval set', 'retrieval performed in a single pass without refinement', 'irrelevant files not excluded from the retrieval set'])
    review = m.review_iterative_retrieval_code(code)
    assert set(review.anti_patterns) == {'over_specified_query', 'no_gap_tracking', 'keep_low_relevance', 'no_exclusion', 'single_pass', 'never_stop'}


def test_iterative_retrieval_patterns_broad_start_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_broad_start_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_broad_start_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_terminology_learning_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_terminology_learning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_terminology_learning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_gap_tracking_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_gap_tracking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_gap_tracking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_relevance_stopping_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_relevance_stopping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_relevance_stopping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_exclusion_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_exclusion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_exclusion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_refinement_cycles_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_refinement_cycles_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_refinement_cycles_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_anti_over_specified_query_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_anti_over_specified_query_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_anti_over_specified_query_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_anti_no_gap_tracking_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_anti_no_gap_tracking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_anti_no_gap_tracking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_anti_never_stop_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_anti_never_stop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_anti_never_stop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_anti_keep_low_relevance_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_anti_keep_low_relevance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_anti_keep_low_relevance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_anti_single_pass_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_anti_single_pass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_anti_single_pass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_iterative_retrieval_patterns_anti_no_exclusion_decision():
    import capri_runtime.iterative_retrieval_patterns as m
    r1 = m.iterative_retrieval_patterns_anti_no_exclusion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.iterative_retrieval_patterns_anti_no_exclusion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
