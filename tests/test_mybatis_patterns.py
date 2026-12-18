import dataclasses

import pytest

from capri_runtime.mybatis_patterns import (
    AREA_MAPPER, AREA_BINDING, AREA_RESULTMAP, AREA_DYNAMIC,
    AREA_TRANSACTIONS, AREA_PAGINATION, AREA_BATCH, AREA_PERFORMANCE,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    MyBatisReview, review_mybatis_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 8
        assert set(PATTERN_AREAS) == {
            AREA_MAPPER, AREA_BINDING, AREA_RESULTMAP, AREA_DYNAMIC,
            AREA_TRANSACTIONS, AREA_PAGINATION, AREA_BATCH, AREA_PERFORMANCE,
        }

    def test_mapper(self):
        assert classify_pattern_area("mapper mapper interface namespace statement id mapperscan mapper registration mapper design") == AREA_MAPPER

    def test_binding(self):
        assert classify_pattern_area("parameter binding param allowlist sql safety parameter safety") == AREA_BINDING

    def test_resultmap(self):
        assert classify_pattern_area("resultmap result type result mapping association nested collection projection automapping") == AREA_RESULTMAP

    def test_dynamic(self):
        assert classify_pattern_area("dynamic sql where tag foreach choose trim set tag empty list sql fragment") == AREA_DYNAMIC

    def test_transactions(self):
        assert classify_pattern_area("transaction session rollback commit transactional service layer transaction") == AREA_TRANSACTIONS

    def test_pagination(self):
        assert classify_pattern_area("pagination keyset offset page size large read stable order fetchsize") == AREA_PAGINATION

    def test_batch(self):
        assert classify_pattern_area("batch batch write executortype multi-row insert chunk") == AREA_BATCH

    def test_performance(self):
        assert classify_pattern_area("query performance explain index n+1 slow query select * connection pool") == AREA_PERFORMANCE

    def test_default_mapper(self):
        assert classify_pattern_area("some unrelated topic") == AREA_MAPPER


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_mapper_idiom(self):
        assert "MapperScan" in select_idiom(AREA_MAPPER)

    def test_binding_idiom(self):
        assert "#{}" in select_idiom(AREA_BINDING)

    def test_pagination_idiom(self):
        assert "keyset" in select_idiom(AREA_PAGINATION)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_MAPPER]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "sql_injection", "n_plus_one", "txn_on_mapper", "raw_sql_session",
            "select_star", "deep_offset_pagination", "giant_foreach_batch",
            "global_automapping", "huge_xml_statement",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            "@MapperScan(\"com.example.user.persistence\")\n"
            "@Configuration\nclass MyBatisConfig {}\n"
            "public interface UserMapper {\n  UserSummary findSummaryById(long userId);\n}\n"
            '<mapper namespace="com.example.user.persistence.UserMapper">\n'
            '  <select id="findSummaryById" parameterType="long" resultType="UserSummary">\n'
            "    SELECT id, display_name AS displayName, status\n"
            "    FROM users\n    WHERE id = #{userId}\n  </select>\n"
            '  <select id="findPage" resultType="UserSummary">\n'
            "    SELECT id, display_name AS displayName, status\n"
            "    FROM users\n"
            "    <where>\n"
            "      tenant_id = #{tenantId}\n"
            "      <if test=\"status != null\">AND status = #{status}</if>\n"
            "      <if test=\"ids != null and ids.size() > 0\">\n"
            '        AND id IN <foreach collection="ids" item="id" open="(" separator="," close=")">#{id}</foreach>\n'
            "      </if>\n"
            "    </where>\n"
            "    ORDER BY created_at DESC, id DESC\n"
            "    LIMIT #{limit}\n"
            "  </select>\n"
            "</mapper>\n"
            "@Service\npublic class UserService {\n"
            "  @Transactional\n"
            "  public void deactivate(long userId) { userMapper.deactivate(userId); }\n"
            "}\n"
            "SELECT id, created_at FROM users WHERE (created_at, id) < (#{lastCreatedAt}, #{lastId}) ORDER BY created_at DESC LIMIT #{limit}\n"
            "@Transactional\npublic void batchInsert(List<Order> batch) { executor.BATCH; }\n"
        )
        assert detect_anti_pattern(code) == []

    def test_sql_injection(self):
        code = '<select id="x">SELECT * FROM t WHERE a = ${userInput}</select>'
        assert "sql_injection" in detect_anti_pattern(code)

    def test_allowlist_not_flagged(self):
        code = (
            'String sortColumn = SORT_COLUMNS.getOrDefault(request.sort(), "created_at");\n'
            '<select id="x">SELECT a FROM t ORDER BY ${sortColumn}</select>'
        )
        assert "sql_injection" not in detect_anti_pattern(code)

    def test_n_plus_one(self):
        code = '<resultMap id="r"><association property="customer" select="com.x.findCustomer"/></resultMap>'
        assert "n_plus_one" in detect_anti_pattern(code)

    def test_join_association_not_flagged(self):
        code = (
            '<resultMap id="r">\n'
            '  <id property="id" column="order_id"/>\n'
            '  <result property="status" column="order_status"/>\n'
            '  <association property="customer" javaType="Customer">\n'
            '    <id property="id" column="customer_id"/>\n'
            "  </association>\n</resultMap>"
        )
        assert "n_plus_one" not in detect_anti_pattern(code)

    def test_txn_on_mapper(self):
        code = "@Transactional\npublic interface UserMapper { User findById(long id); }"
        assert "txn_on_mapper" in detect_anti_pattern(code)

    def test_service_txn_not_flagged(self):
        code = (
            "@Service\npublic class UserService {\n"
            "  @Transactional\n"
            "  public void deactivate(long id) { userMapper.deactivate(id); }\n}\n"
        )
        assert "txn_on_mapper" not in detect_anti_pattern(code)

    def test_raw_sql_session(self):
        code = "DefaultSqlSession session = sqlSessionFactory.openSession();\nsession.commit();"
        assert "raw_sql_session" in detect_anti_pattern(code)

    def test_select_star(self):
        code = '<select id="x" resultType="User">SELECT * FROM users</select>'
        assert "select_star" in detect_anti_pattern(code)

    def test_explicit_columns_not_flagged(self):
        code = '<select id="x" resultType="User">SELECT id, name FROM users</select>'
        assert "select_star" not in detect_anti_pattern(code)

    def test_deep_offset_pagination(self):
        code = "SELECT id FROM users ORDER BY created_at LIMIT #{limit} OFFSET 5000"
        assert "deep_offset_pagination" in detect_anti_pattern(code)

    def test_keyset_not_flagged(self):
        code = "SELECT id FROM users WHERE (created_at, id) < (#{a}, #{b}) ORDER BY created_at DESC LIMIT #{limit}"
        assert "deep_offset_pagination" not in detect_anti_pattern(code)

    def test_giant_foreach_batch(self):
        code = (
            '<insert id="batchInsert">'
            '<foreach collection="ids" item="id">INSERT INTO t VALUES (#{id})</foreach>'
            '</insert>'
        )
        assert "giant_foreach_batch" in detect_anti_pattern(code)

    def test_bounded_batch_not_flagged(self):
        code = (
            '<insert id="batchInsert">'
            '<foreach collection="ids" item="id">INSERT INTO t VALUES (#{id})</foreach>'
            '</insert> ExecutorType.BATCH chunk=500'
        )
        assert "giant_foreach_batch" not in detect_anti_pattern(code)

    def test_global_automapping(self):
        code = (
            '<resultMap id="orderResultMap" type="Order">\n'
            '  <association property="customer" javaType="Customer"/>\n</resultMap>'
        )
        assert "global_automapping" in detect_anti_pattern(code)

    def test_explicit_resultmap_not_flagged(self):
        code = (
            '<resultMap id="orderResultMap" type="Order">\n'
            '  <id property="id" column="order_id"/>\n'
            '  <result property="status" column="order_status"/>\n'
            '  <association property="customer" javaType="Customer">\n'
            '    <id property="id" column="customer_id"/>\n'
            "  </association>\n</resultMap>"
        )
        assert "global_automapping" not in detect_anti_pattern(code)

    def test_huge_xml_statement(self):
        branches = "\n".join(
            '  <if test="f%d != null">AND col%d = #{%d}</if>' % (i, i, i) for i in range(6)
        )
        code = '<select id="search">\n' + branches + "\n</select>"
        assert "huge_xml_statement" in detect_anti_pattern(code)

    def test_small_statement_not_flagged(self):
        code = (
            '<select id="search">\n'
            '  <if test="status != null">AND status = #{status}</if>\n'
            "</select>"
        )
        assert "huge_xml_statement" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = '<select id="x">SELECT * FROM users WHERE a = ${userInput}</select>'
        review = review_mybatis_code(code)
        assert review.area == AREA_MAPPER
        assert "sql_injection" in review.anti_patterns
        assert "select_star" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            '<mapper namespace="com.example.UserMapper">\n'
            '  <select id="findSummaryById" resultType="UserSummary">\n'
            "    SELECT id, display_name AS displayName FROM users WHERE id = #{userId}\n"
            "  </select>\n</mapper>"
        )
        review = review_mybatis_code(code)
        assert review.area == AREA_MAPPER
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_mybatis_code('<mapper namespace="x"></mapper>')
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_mybatis_code("pagination keyset offset page size stable order")
        assert review.area == AREA_PAGINATION
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = MyBatisReview(
            area=AREA_BINDING,
            anti_patterns=("sql_injection",),
            idiom="Use #{} for values and confine ${} to a closed allowlist",
        )
        text = format_review(review)
        assert "MyBatis Pattern Review" in text
        assert "parameter_binding" in text
        assert "sql_injection" in text
        assert "allowlist" in text

    def test_format_review_no_anti_patterns(self):
        review = MyBatisReview(area=AREA_DYNAMIC, anti_patterns=(), idiom="use where/foreach tags")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_mybatis_mapper_design_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_mapper_design_decision(True)["registered"] is True
    assert m.mybatis_mapper_design_decision(False)["registered"] is False


def test_mybatis_parameter_binding_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_parameter_binding_decision(True)["clean"] is True
    assert m.mybatis_parameter_binding_decision(False)["clean"] is False


def test_mybatis_result_mapping_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_result_mapping_decision(True)["explicit"] is True
    assert m.mybatis_result_mapping_decision(False)["explicit"] is False


def test_mybatis_dynamic_sql_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_dynamic_sql_decision(True)["tagged"] is True
    assert m.mybatis_dynamic_sql_decision(False)["tagged"] is False


def test_mybatis_transactions_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_transactions_decision(True)["service_level"] is True
    assert m.mybatis_transactions_decision(False)["service_level"] is False


def test_mybatis_pagination_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_pagination_decision(True)["keyset"] is True
    assert m.mybatis_pagination_decision(False)["keyset"] is False


def test_mybatis_batch_writes_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_batch_writes_decision(True)["batched"] is True
    assert m.mybatis_batch_writes_decision(False)["batched"] is False


def test_mybatis_query_performance_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_query_performance_decision(True)["explicit_cols"] is True
    assert m.mybatis_query_performance_decision(False)["explicit_cols"] is False


def test_mybatis_n_plus_one_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_n_plus_one_decision(True)["batched"] is True
    assert m.mybatis_n_plus_one_decision(False)["batched"] is False


def test_mybatis_automapping_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_automapping_decision(True)["scoped"] is True
    assert m.mybatis_automapping_decision(False)["scoped"] is False


def test_mybatis_huge_xml_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_huge_xml_decision(True)["split"] is True
    assert m.mybatis_huge_xml_decision(False)["split"] is False


def test_mybatis_txn_mapper_decision():
    import capri_runtime.mybatis_patterns as m
    assert m.mybatis_txn_mapper_decision(True)["clean"] is True
    assert m.mybatis_txn_mapper_decision(False)["clean"] is False
