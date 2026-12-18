import dataclasses

import pytest

from capri_runtime.postgres_patterns import (
    AREA_QUERY, AREA_SCHEMA, AREA_INDEX, AREA_RLS,
    AREA_POOLING, AREA_CONFIG,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    PostgresReview, review_postgres_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 6
        assert set(PATTERN_AREAS) == {
            AREA_QUERY, AREA_SCHEMA, AREA_INDEX, AREA_RLS,
            AREA_POOLING, AREA_CONFIG,
        }

    def test_query(self):
        assert classify_pattern_area("query optimization cursor pagination upsert queue processing slow query") == AREA_QUERY

    def test_schema(self):
        assert classify_pattern_area("schema design data type bigint timestamptz numeric boolean flag") == AREA_SCHEMA

    def test_index(self):
        assert classify_pattern_area("index b-tree composite index covering index partial index gin brin indexing") == AREA_INDEX

    def test_rls(self):
        assert classify_pattern_area("row level security rls policy rls policy row-level") == AREA_RLS

    def test_pooling(self):
        assert classify_pattern_area("connection pooling connection limit pool sizing max_connections pooler") == AREA_POOLING

    def test_config(self):
        assert classify_pattern_area("configuration work_mem timeout pg_stat_statements security defaults") == AREA_CONFIG

    def test_default_query(self):
        assert classify_pattern_area("some unrelated topic") == AREA_QUERY


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_query_idiom(self):
        assert "cursor" in select_idiom(AREA_QUERY)

    def test_schema_idiom(self):
        assert "timestamptz" in select_idiom(AREA_SCHEMA)

    def test_index_idiom(self):
        assert "GIN" in select_idiom(AREA_INDEX)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_QUERY]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "unindexed_fk", "varchar_strings", "timestamp_no_tz",
            "float_money", "offset_pagination", "missing_rls",
            "missing_statement_timeout",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "CREATE TABLE orders (\n"
            "  id bigint,\n"
            "  email text,\n"
            "  created_at timestamptz,\n"
            "  amount numeric(10,2)\n"
            ");\n"
            "CREATE POLICY p ON orders USING ((SELECT auth.uid()) = user_id);\n"
        )
        assert detect_anti_pattern(code) == []

    def test_unindexed_fk(self):
        code = "SELECT conrelid::regclass FROM pg_constraint c WHERE c.contype = 'f' AND NOT EXISTS (SELECT 1 FROM pg_index i);\n"
        assert "unindexed_fk" in detect_anti_pattern(code)

    def test_varchar_strings(self):
        code = "CREATE TABLE t (email varchar(255));\n"
        assert "varchar_strings" in detect_anti_pattern(code)

    def test_timestamp_no_tz(self):
        code = "CREATE TABLE t (created_at timestamp);\n"
        assert "timestamp_no_tz" in detect_anti_pattern(code)

    def test_timestamptz_not_flagged(self):
        code = "CREATE TABLE t (created_at timestamptz);\n"
        assert "timestamp_no_tz" not in detect_anti_pattern(code)

    def test_float_money(self):
        code = "CREATE TABLE t (amount float);\n"
        assert "float_money" in detect_anti_pattern(code)

    def test_offset_pagination(self):
        code = "SELECT * FROM products ORDER BY id LIMIT 20 OFFSET 40;\n"
        assert "offset_pagination" in detect_anti_pattern(code)

    def test_missing_rls(self):
        code = "CREATE TABLE orders (id bigint);\n"
        assert "missing_rls" in detect_anti_pattern(code)

    def test_rls_present_not_flagged(self):
        code = "CREATE TABLE orders (id bigint);\nCREATE POLICY p ON orders USING (true);\n"
        assert "missing_rls" not in detect_anti_pattern(code)

    def test_missing_statement_timeout(self):
        code = "ALTER SYSTEM SET max_connections = 100;\n"
        assert "missing_statement_timeout" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "CREATE TABLE orders (\n"
            "  id bigint,\n"
            "  email varchar(255),\n"
            "  created_at timestamp,\n"
            "  amount float\n"
            ");\n"
            "SELECT * FROM products ORDER BY id LIMIT 20 OFFSET 40;\n"
        )
        review = review_postgres_code(code)
        assert review.area == AREA_SCHEMA
        assert "varchar_strings" in review.anti_patterns
        assert "offset_pagination" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            "CREATE TABLE orders (\n"
            "  id bigint,\n"
            "  email text,\n"
            "  created_at timestamptz,\n"
            "  amount numeric(10,2)\n"
            ");\n"
            "CREATE POLICY p ON orders USING ((SELECT auth.uid()) = user_id);\n"
        )
        review = review_postgres_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_postgres_code("SELECT 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_postgres_code("index b-tree composite index gin brin indexing")
        assert review.area == AREA_INDEX
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = PostgresReview(
            area=AREA_INDEX,
            anti_patterns=("varchar_strings",),
            idiom="Match the index to the query pattern",
        )
        text = format_review(review)
        assert "PostgreSQL Pattern Review" in text
        assert "indexing" in text
        assert "varchar_strings" in text
        assert "Match the index" in text

    def test_format_review_no_anti_patterns(self):
        review = PostgresReview(area=AREA_QUERY, anti_patterns=(), idiom="use cursor pagination")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_postgres_patterns_query_optimization_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_query_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_query_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_schema_design_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_schema_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_schema_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_indexing_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_indexing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_indexing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_row_level_security_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_row_level_security_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_row_level_security_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_connection_pooling_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_connection_pooling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_connection_pooling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_configuration_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_configuration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_configuration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_unindexed_fk_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_unindexed_fk_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_unindexed_fk_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_varchar_strings_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_varchar_strings_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_varchar_strings_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_timestamp_no_tz_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_timestamp_no_tz_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_timestamp_no_tz_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_float_money_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_float_money_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_float_money_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_offset_pagination_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_offset_pagination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_offset_pagination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_missing_rls_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_missing_rls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_missing_rls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_postgres_patterns_anti_missing_statement_timeout_decision():
    import capri_runtime.postgres_patterns as m
    r1 = m.postgres_patterns_anti_missing_statement_timeout_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.postgres_patterns_anti_missing_statement_timeout_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
