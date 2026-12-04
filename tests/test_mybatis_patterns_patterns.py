"""Tests for mybatis_patterns_patterns."""

import pytest

from capri_runtime import mybatis_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_MAPPERS, m.AREA_RESULT, m.AREA_DYNAMIC,
        m.AREA_TRANSACTIONS, m.AREA_BATCHING, m.AREA_PAGINATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_MAPPERS", "AREA_RESULT", "AREA_DYNAMIC",
        "AREA_TRANSACTIONS", "AREA_BATCHING", "AREA_PAGINATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Mapper design designs mappers with interfaces and XML statements.') == m.AREA_MAPPERS
    assert m.classify_pattern_area('Result mapping uses explicit resultMap and aliases for mapping.') == m.AREA_RESULT
    assert m.classify_pattern_area('Dynamic SQL uses parameterized queries for dynamic SQL safety.') == m.AREA_DYNAMIC
    assert m.classify_pattern_area('Transactions use service-level transaction boundaries.') == m.AREA_TRANSACTIONS
    assert m.classify_pattern_area('Batching uses bounded batch chunks and batch executors.') == m.AREA_BATCHING
    assert m.classify_pattern_area('Pagination uses keyset pagination for bounded queries.') == m.AREA_PAGINATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_MAPPERS) == m.IDIOMS[m.AREA_MAPPERS]
    assert m.select_idiom(m.AREA_RESULT) == m.IDIOMS[m.AREA_RESULT]
    assert m.select_idiom(m.AREA_DYNAMIC) == m.IDIOMS[m.AREA_DYNAMIC]
    assert m.select_idiom(m.AREA_TRANSACTIONS) == m.IDIOMS[m.AREA_TRANSACTIONS]
    assert m.select_idiom(m.AREA_BATCHING) == m.IDIOMS[m.AREA_BATCHING]
    assert m.select_idiom(m.AREA_PAGINATION) == m.IDIOMS[m.AREA_PAGINATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('dollar-sign substitution used in sql causing injection risk', ['sql_injection'])),
        (('nested selects executed for every parent row causing n plus one', ['n_plus_one'])),
        (('transaction annotation placed on every mapper method', ['mapper_transactions'])),
        (('select star used in api queries causing over-fetching', ['select_star'])),
        (('deep unbounded offset pagination causing increasing scan', ['deep_offset'])),
        (('giant foreach batch exceeding parameter or memory limits', ['giant_foreach'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('MyBatis mappers use interfaces and XML statements, resultMaps map columns explicitly, dynamic SQL uses parameterized queries, transactions are bounded at the service level, batches are chunked, and pagination uses keyset.') == []


def test_review_is_frozen_dataclass():
    review = m.review_mybatis_patterns_code('MyBatis mappers use interfaces and XML statements, resultMaps map columns explicitly, dynamic SQL uses parameterized queries, transactions are bounded at the service level, batches are chunked, and pagination uses keyset.')
    assert review.area == m.classify_pattern_area('MyBatis mappers use interfaces and XML statements, resultMaps map columns explicitly, dynamic SQL uses parameterized queries, transactions are bounded at the service level, batches are chunked, and pagination uses keyset.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_mybatis_patterns_code('MyBatis mappers use interfaces and XML statements, resultMaps map columns explicitly, dynamic SQL uses parameterized queries, transactions are bounded at the service level, batches are chunked, and pagination uses keyset.')
    out = m.format_review(review)
    assert "# MyBatis Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['dollar-sign substitution used in sql causing injection risk', 'nested selects executed for every parent row causing n plus one', 'transaction annotation placed on every mapper method', 'select star used in api queries causing over-fetching', 'deep unbounded offset pagination causing increasing scan', 'giant foreach batch exceeding parameter or memory limits'])
    review = m.review_mybatis_patterns_code(code)
    assert set(review.anti_patterns) == {'sql_injection', 'deep_offset', 'giant_foreach', 'mapper_transactions', 'n_plus_one', 'select_star'}


def test_mybatis_patterns_patterns_mapper_design_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_mapper_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_mapper_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_result_mapping_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_result_mapping_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_result_mapping_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_dynamic_sql_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_dynamic_sql_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_dynamic_sql_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_transactions_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_transactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_transactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_batching_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_batching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_batching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_pagination_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_pagination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_pagination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_anti_sql_injection_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_anti_sql_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_anti_sql_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_anti_n_plus_one_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_anti_n_plus_one_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_anti_n_plus_one_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_anti_mapper_transactions_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_anti_mapper_transactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_anti_mapper_transactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_anti_select_star_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_anti_select_star_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_anti_select_star_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_anti_deep_offset_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_anti_deep_offset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_anti_deep_offset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_mybatis_patterns_patterns_anti_giant_foreach_decision():
    import capri_runtime.mybatis_patterns_patterns as m
    r1 = m.mybatis_patterns_patterns_anti_giant_foreach_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.mybatis_patterns_patterns_anti_giant_foreach_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
