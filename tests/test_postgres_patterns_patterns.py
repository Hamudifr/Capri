"""Tests for postgres_patterns_patterns."""

import pytest

from capri_runtime import postgres_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_INDEXING, m.AREA_QUERY, m.AREA_SCHEMA,
        m.AREA_SECURITY, m.AREA_POOLING, m.AREA_MIGRATIONS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_INDEXING", "AREA_QUERY", "AREA_SCHEMA",
        "AREA_SECURITY", "AREA_POOLING", "AREA_MIGRATIONS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Indexing strategy selects B-tree, GIN, and BRIN index types matched to query patterns.') == m.AREA_INDEXING
    assert m.classify_pattern_area('Query optimization analyzes slow queries and execution plans for cursor pagination.') == m.AREA_QUERY
    assert m.classify_pattern_area('Schema design chooses correct data types and column types for constraints.') == m.AREA_SCHEMA
    assert m.classify_pattern_area('Row security enforces row level security policies with wrapped auth checks.') == m.AREA_SECURITY
    assert m.classify_pattern_area('Connection pooling sizes pools for available memory with idle and statement timeouts.') == m.AREA_POOLING
    assert m.classify_pattern_area('Migration config applies versioned migration scripts and reloads configuration.') == m.AREA_MIGRATIONS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_INDEXING) == m.IDIOMS[m.AREA_INDEXING]
    assert m.select_idiom(m.AREA_QUERY) == m.IDIOMS[m.AREA_QUERY]
    assert m.select_idiom(m.AREA_SCHEMA) == m.IDIOMS[m.AREA_SCHEMA]
    assert m.select_idiom(m.AREA_SECURITY) == m.IDIOMS[m.AREA_SECURITY]
    assert m.select_idiom(m.AREA_POOLING) == m.IDIOMS[m.AREA_POOLING]
    assert m.select_idiom(m.AREA_MIGRATIONS) == m.IDIOMS[m.AREA_MIGRATIONS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('foreign key columns without an index', ['missing_index'])),
        (('pagination using offset for large result sets', ['offset_pagination'])),
        (('money stored as float instead of numeric', ['wrong_data_type'])),
        (('row level security disabled or bypassed on sensitive tables', ['rls_bypass'])),
        (('connection pool sized without limits for available memory', ['pool_overload'])),
        (('schema changes applied without versioned migration files', ['unversioned_migration'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Choose index types from the query pattern cheat sheet and order composite index columns equality first; Analyze execution plans with pg_stat_statements and use cursor pagination over OFFSET; Pick correct data types such as bigint text timestamptz and numeric and declare constraints explicitly; Revoke schema privileges from public and enforce row level security with wrapped auth policies; Size the connection pool for available memory and set idle and statement timeouts; Apply versioned migrations in CI and reload configuration after changes') == []


def test_review_is_frozen_dataclass():
    review = m.review_postgres_patterns_code('Choose index types from the query pattern cheat sheet and order composite index columns equality first; Analyze execution plans with pg_stat_statements and use cursor pagination over OFFSET; Pick correct data types such as bigint text timestamptz and numeric and declare constraints explicitly; Revoke schema privileges from public and enforce row level security with wrapped auth policies; Size the connection pool for available memory and set idle and statement timeouts; Apply versioned migrations in CI and reload configuration after changes')
    assert review.area == m.classify_pattern_area('Choose index types from the query pattern cheat sheet and order composite index columns equality first; Analyze execution plans with pg_stat_statements and use cursor pagination over OFFSET; Pick correct data types such as bigint text timestamptz and numeric and declare constraints explicitly; Revoke schema privileges from public and enforce row level security with wrapped auth policies; Size the connection pool for available memory and set idle and statement timeouts; Apply versioned migrations in CI and reload configuration after changes')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_postgres_patterns_code('Choose index types from the query pattern cheat sheet and order composite index columns equality first; Analyze execution plans with pg_stat_statements and use cursor pagination over OFFSET; Pick correct data types such as bigint text timestamptz and numeric and declare constraints explicitly; Revoke schema privileges from public and enforce row level security with wrapped auth policies; Size the connection pool for available memory and set idle and statement timeouts; Apply versioned migrations in CI and reload configuration after changes')
    out = m.format_review(review)
    assert "# Postgres Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['foreign key columns without an index', 'pagination using offset for large result sets', 'money stored as float instead of numeric', 'row level security disabled or bypassed on sensitive tables', 'connection pool sized without limits for available memory', 'schema changes applied without versioned migration files'])
    review = m.review_postgres_patterns_code(code)
    assert set(review.anti_patterns) == {'wrong_data_type', 'missing_index', 'pool_overload', 'unversioned_migration', 'rls_bypass', 'offset_pagination'}


def test_postgres_patterns_patterns_indexing_strategy_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_indexing_strategy_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_indexing_strategy_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_query_optimization_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_query_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_query_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_schema_design_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_schema_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_schema_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_row_security_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_row_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_row_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_connection_pooling_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_connection_pooling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_connection_pooling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_migration_config_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_migration_config_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_migration_config_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_anti_missing_index_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_anti_missing_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_anti_missing_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_anti_offset_pagination_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_anti_offset_pagination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_anti_offset_pagination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_anti_wrong_data_type_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_anti_wrong_data_type_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_anti_wrong_data_type_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_anti_rls_bypass_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_anti_rls_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_anti_rls_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_anti_pool_overload_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_anti_pool_overload_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_anti_pool_overload_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_patterns_anti_unversioned_migration_decision():
    import capri_runtime.postgres_patterns_patterns as m
    r1 = m.postgres_patterns_patterns_anti_unversioned_migration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_patterns_anti_unversioned_migration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
