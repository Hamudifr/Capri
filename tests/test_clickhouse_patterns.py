import dataclasses

import pytest

from capri_runtime.clickhouse_patterns import (
    AREA_TABLES, AREA_QUERY, AREA_INSERT, AREA_MV,
    AREA_MONITORING, AREA_ANALYTICS, AREA_PIPELINES,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    ClickHouseReview, review_clickhouse_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_TABLES, AREA_QUERY, AREA_INSERT, AREA_MV,
            AREA_MONITORING, AREA_ANALYTICS, AREA_PIPELINES,
        }

    def test_tables(self):
        assert classify_pattern_area("table design mergetree replacingmergetree partition by order by engine") == AREA_TABLES

    def test_query(self):
        assert classify_pattern_area("query optimization aggregation window function quantile filtering select") == AREA_QUERY

    def test_insert(self):
        assert classify_pattern_area("data insertion bulk insert batch insert streaming insert insert ingestion") == AREA_INSERT

    def test_materialized_view(self):
        assert classify_pattern_area("materialized view sumstate countstate uniqstate summerge real-time aggregation") == AREA_MV

    def test_monitoring(self):
        assert classify_pattern_area("performance monitoring query_log system.query_log table statistics system.parts slow query") == AREA_MONITORING

    def test_analytics(self):
        assert classify_pattern_area("analytics time series retention funnel cohort datediff analytics query") == AREA_ANALYTICS

    def test_pipelines(self):
        assert classify_pattern_area("data pipeline etl cdc change data capture kafka pipeline batch loading") == AREA_PIPELINES

    def test_default_tables(self):
        assert classify_pattern_area("some unrelated topic") == AREA_TABLES


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_tables_idiom(self):
        assert "MergeTree" in select_idiom(AREA_TABLES)

    def test_insert_idiom(self):
        assert "bulk" in select_idiom(AREA_INSERT).lower()

    def test_mv_idiom(self):
        assert "materialized" in select_idiom(AREA_MV).lower()

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_TABLES]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "select_all", "non_indexed_filter", "individual_insert_loop",
            "final_usage", "too_many_joins", "wrong_partition_key",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "SELECT date, market_id, sum(volume) FROM trades WHERE date >= today() GROUP BY date, market_id;\n"
        assert detect_anti_pattern(code) == []

    def test_select_all(self):
        code = "SELECT * FROM markets_analytics;\n"
        assert "select_all" in detect_anti_pattern(code)

    def test_explicit_columns_not_flagged(self):
        code = "SELECT date, volume FROM markets_analytics;\n"
        assert "select_all" not in detect_anti_pattern(code)

    def test_non_indexed_filter(self):
        code = "SELECT * FROM markets_analytics WHERE market_name LIKE '%election%';\n"
        assert "non_indexed_filter" in detect_anti_pattern(code)

    def test_indexed_filter_not_flagged(self):
        code = "SELECT * FROM markets_analytics WHERE date >= '2025-01-01';\n"
        assert "non_indexed_filter" not in detect_anti_pattern(code)

    def test_individual_insert_loop(self):
        code = "for (const trade of trades) { await clickhouse.insert({ table: 'trades', values: [trade] }); }\n"
        assert "individual_insert_loop" in detect_anti_pattern(code)

    def test_bulk_insert_not_flagged(self):
        code = "await clickhouse.insert({ table: 'trades', values: trades, format: 'JSONEachRow' });\n"
        assert "individual_insert_loop" not in detect_anti_pattern(code)

    def test_final_usage(self):
        code = "SELECT * FROM user_events FINAL;\n"
        assert "final_usage" in detect_anti_pattern(code)

    def test_too_many_joins(self):
        code = "SELECT a.x, b.y, c.z, d.w FROM t1 a JOIN t2 b ON a.id=b.id JOIN t3 c ON b.id=c.id JOIN t4 d ON c.id=d.id;\n"
        assert "too_many_joins" in detect_anti_pattern(code)

    def test_few_joins_not_flagged(self):
        code = "SELECT a.x FROM t1 a JOIN t2 b ON a.id=b.id;\n"
        assert "too_many_joins" not in detect_anti_pattern(code)

    def test_wrong_partition_key(self):
        code = "CREATE TABLE t (x UInt64) ENGINE = MergeTree() PARTITION BY x;\n"
        assert "wrong_partition_key" in detect_anti_pattern(code)

    def test_time_partition_not_flagged(self):
        code = "CREATE TABLE t (date Date) ENGINE = MergeTree() PARTITION BY toYYYYMM(date);\n"
        assert "wrong_partition_key" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "SELECT * FROM markets_analytics WHERE market_name LIKE '%election%';\n"
            "CREATE TABLE t (x UInt64) ENGINE = MergeTree() PARTITION BY x;\n"
        )
        review = review_clickhouse_code(code)
        assert review.area == AREA_TABLES
        assert "select_all" in review.anti_patterns
        assert "non_indexed_filter" in review.anti_patterns
        assert "wrong_partition_key" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "SELECT date, market_id, sum(volume) FROM trades WHERE date >= today() GROUP BY date, market_id;\n"
        review = review_clickhouse_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_clickhouse_code("SELECT 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_clickhouse_code("data pipeline etl cdc kafka batch loading")
        assert review.area == AREA_PIPELINES
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = ClickHouseReview(
            area=AREA_QUERY,
            anti_patterns=("select_all",),
            idiom="Filter on indexed columns first",
        )
        text = format_review(review)
        assert "ClickHouse Pattern Review" in text
        assert "query_optimization" in text
        assert "select_all" in text
        assert "Filter on indexed columns first" in text

    def test_format_review_no_anti_patterns(self):
        review = ClickHouseReview(area=AREA_TABLES, anti_patterns=(), idiom="MergeTree engine")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_clickhouse_patterns_table_design_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_table_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_table_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_query_optimization_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_query_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_query_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_data_insertion_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_data_insertion_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_data_insertion_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_materialized_views_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_materialized_views_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_materialized_views_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_performance_monitoring_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_performance_monitoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_performance_monitoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_analytics_queries_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_analytics_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_analytics_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_data_pipelines_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_data_pipelines_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_data_pipelines_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_anti_select_all_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_anti_select_all_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_anti_select_all_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_anti_non_indexed_filter_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_anti_non_indexed_filter_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_anti_non_indexed_filter_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_anti_individual_insert_loop_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_anti_individual_insert_loop_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_anti_individual_insert_loop_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_anti_final_usage_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_anti_final_usage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_anti_final_usage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_anti_too_many_joins_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_anti_too_many_joins_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_anti_too_many_joins_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_clickhouse_patterns_anti_wrong_partition_key_decision():
    import capri_runtime.clickhouse_patterns as m
    r1 = m.clickhouse_patterns_anti_wrong_partition_key_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.clickhouse_patterns_anti_wrong_partition_key_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
