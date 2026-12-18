import dataclasses

import pytest

from capri_runtime.mysql_patterns import (
    AREA_SCHEMA, AREA_INDEXING, AREA_QUERY, AREA_TRANSACTIONS,
    AREA_POOLS, AREA_DIAGNOSTICS, AREA_REPLICATION, AREA_CONFIG,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    MySQLReview, review_mysql_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_SCHEMA, AREA_INDEXING, AREA_QUERY, AREA_TRANSACTIONS,
            AREA_POOLS, AREA_DIAGNOSTICS, AREA_REPLICATION, AREA_CONFIG,
        }

    def test_schema(self):
        assert classify_pattern_area("schema design table design column type surrogate key charset utf8mb4 create table") == AREA_SCHEMA

    def test_indexing(self):
        assert classify_pattern_area("indexing composite index explain selective predicate index strategy") == AREA_INDEXING

    def test_query(self):
        assert classify_pattern_area("query pattern upsert keyset pagination json field full-text offset pagination") == AREA_QUERY

    def test_transactions(self):
        assert classify_pattern_area("transaction lock order skip locked deadlock for update start transaction") == AREA_TRANSACTIONS

    def test_pools(self):
        assert classify_pattern_area("connection pool pool size pool_recycle pool_pre_ping connection pools") == AREA_POOLS

    def test_diagnostics(self):
        assert classify_pattern_area("diagnostics processlist innodb status slow query log explain analyze slow log") == AREA_DIAGNOSTICS

    def test_replication(self):
        assert classify_pattern_area("replication replica slave replica lag read replica read-after-write") == AREA_REPLICATION

    def test_config(self):
        assert classify_pattern_area("configuration mysqld innodb_buffer_pool max_connections binlog server configuration") == AREA_CONFIG

    def test_default_schema(self):
        assert classify_pattern_area("some unrelated topic") == AREA_SCHEMA


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_schema_idiom(self):
        assert "DECIMAL" in select_idiom(AREA_SCHEMA)

    def test_query_idiom(self):
        assert "keyset" in select_idiom(AREA_QUERY).lower()

    def test_transactions_idiom(self):
        assert "SKIP LOCKED" in select_idiom(AREA_TRANSACTIONS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_SCHEMA]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "select_star", "deep_offset", "no_fk_index", "long_transaction",
            "direct_dml_mysql_user", "admin_grants_app", "stale_pool",
            "replica_read_after_write",
        }

    def test_clean_code_no_anti_patterns(self):
        code = "SELECT id, total FROM orders WHERE account_id = ? AND status = 'pending' ORDER BY created_at DESC LIMIT 50;\n"
        assert detect_anti_pattern(code) == []

    def test_select_star(self):
        code = "SELECT * FROM orders;\n"
        assert "select_star" in detect_anti_pattern(code)

    def test_explicit_columns_not_flagged(self):
        code = "SELECT id, total FROM orders;\n"
        assert "select_star" not in detect_anti_pattern(code)

    def test_deep_offset(self):
        code = "SELECT id FROM orders LIMIT 1000 OFFSET 5000;\n"
        assert "deep_offset" in detect_anti_pattern(code)

    def test_keyset_pagination_not_flagged(self):
        code = "SELECT id FROM products WHERE (created_at, id) < (?, ?) ORDER BY created_at DESC LIMIT 50;\n"
        assert "deep_offset" not in detect_anti_pattern(code)

    def test_no_fk_index(self):
        code = "CREATE TABLE t (a INT, b INT, FOREIGN KEY (b) REFERENCES o(id));\n"
        assert "no_fk_index" in detect_anti_pattern(code)

    def test_fk_with_index_not_flagged(self):
        code = "CREATE TABLE t (a INT, b INT, FOREIGN KEY (b) REFERENCES o(id), INDEX idx_b (b));\n"
        assert "no_fk_index" not in detect_anti_pattern(code)

    def test_long_transaction(self):
        code = "START TRANSACTION;\nfetch('https://api.example.com/external');\nCOMMIT;\n"
        assert "long_transaction" in detect_anti_pattern(code)

    def test_short_transaction_not_flagged(self):
        code = "START TRANSACTION;\nUPDATE accounts SET balance = balance - 1 WHERE id = 1;\nCOMMIT;\n"
        assert "long_transaction" not in detect_anti_pattern(code)

    def test_direct_dml_mysql_user(self):
        code = "UPDATE mysql.user SET password='x';\n"
        assert "direct_dml_mysql_user" in detect_anti_pattern(code)

    def test_admin_grants_app(self):
        code = "GRANT ALL PRIVILEGES ON *.* TO 'app'@'%';\n"
        assert "admin_grants_app" in detect_anti_pattern(code)

    def test_least_privilege_not_flagged(self):
        code = "GRANT SELECT, INSERT, UPDATE, DELETE ON appdb.* TO 'app'@'%';\n"
        assert "admin_grants_app" not in detect_anti_pattern(code)

    def test_stale_pool(self):
        code = "pool_recycle = 10000;\n"
        assert "stale_pool" in detect_anti_pattern(code)

    def test_safe_pool_not_flagged(self):
        code = "pool_recycle = 240;\n"
        assert "stale_pool" not in detect_anti_pattern(code)

    def test_replica_read_after_write(self):
        code = "SELECT * FROM replica WHERE write_flag = 1;\n"
        assert "replica_read_after_write" in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            "START TRANSACTION;\n"
            "SELECT id, balance FROM accounts WHERE id IN (?, ?) ORDER BY id FOR UPDATE;\n"
            "fetch('https://api.example.com/external');\n"
            "COMMIT;\n"
        )
        review = review_mysql_code(code)
        assert review.area == AREA_TRANSACTIONS
        assert "long_transaction" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = "SELECT id, total FROM orders WHERE account_id = ? AND status = 'pending' ORDER BY created_at DESC LIMIT 50;\n"
        review = review_mysql_code(code)
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_mysql_code("SELECT 1;")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_mysql_code("connection pool pool size pool_pre_ping")
        assert review.area == AREA_POOLS
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = MySQLReview(
            area=AREA_INDEXING,
            anti_patterns=("deep_offset",),
            idiom="Order composite indexes by equality predicates first",
        )
        text = format_review(review)
        assert "MySQL Pattern Review" in text
        assert "indexing" in text
        assert "deep_offset" in text
        assert "Order composite indexes" in text

    def test_format_review_no_anti_patterns(self):
        review = MySQLReview(area=AREA_SCHEMA, anti_patterns=(), idiom="BIGINT UNSIGNED keys")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_mysql_schema_design_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_schema_design_decision(True)["typed"] is True
    assert m.mysql_schema_design_decision(False)["typed"] is False


def test_mysql_indexing_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_indexing_decision(True)["explained"] is True
    assert m.mysql_indexing_decision(False)["explained"] is False


def test_mysql_query_patterns_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_query_patterns_decision(True)["keyset"] is True
    assert m.mysql_query_patterns_decision(False)["keyset"] is False


def test_mysql_transactions_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_transactions_decision(True)["short_locked"] is True
    assert m.mysql_transactions_decision(False)["short_locked"] is False


def test_mysql_connection_pools_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_connection_pools_decision(True)["sized"] is True
    assert m.mysql_connection_pools_decision(False)["sized"] is False


def test_mysql_diagnostics_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_diagnostics_decision(True)["diagnosed"] is True
    assert m.mysql_diagnostics_decision(False)["diagnosed"] is False


def test_mysql_replication_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_replication_decision(True)["lag_monitored"] is True
    assert m.mysql_replication_decision(False)["lag_monitored"] is False


def test_mysql_configuration_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_configuration_decision(True)["workload_sized"] is True
    assert m.mysql_configuration_decision(False)["workload_sized"] is False


def test_mysql_anti_select_star_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_anti_select_star_decision(True)["clean"] is True
    assert m.mysql_anti_select_star_decision(False)["clean"] is False


def test_mysql_anti_deep_offset_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_anti_deep_offset_decision(True)["clean"] is True
    assert m.mysql_anti_deep_offset_decision(False)["clean"] is False


def test_mysql_anti_no_fk_index_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_anti_no_fk_index_decision(True)["clean"] is True
    assert m.mysql_anti_no_fk_index_decision(False)["clean"] is False


def test_mysql_anti_long_transaction_decision():
    import capri_runtime.mysql_patterns as m
    assert m.mysql_anti_long_transaction_decision(True)["clean"] is True
    assert m.mysql_anti_long_transaction_decision(False)["clean"] is False
