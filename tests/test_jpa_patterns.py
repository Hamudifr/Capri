import dataclasses

import pytest

from capri_runtime.jpa_patterns import (
    AREA_ENTITY, AREA_RELATIONS, AREA_REPOSITORY, AREA_TRANSACTIONS,
    AREA_PAGINATION, AREA_INDEXING, AREA_POOLING,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    JpaReview, review_jpa_code, format_review,
)


class TestClassifyPatternArea:
    def test_all_areas_represented(self):
        assert len(PATTERN_AREAS) == 7
        assert set(PATTERN_AREAS) == {
            AREA_ENTITY, AREA_RELATIONS, AREA_REPOSITORY, AREA_TRANSACTIONS,
            AREA_PAGINATION, AREA_INDEXING, AREA_POOLING,
        }

    def test_entity(self):
        assert classify_pattern_area("entity design entity table mapping column auditing soft delete entitylisteners") == AREA_ENTITY

    def test_relations(self):
        assert classify_pattern_area("relationship onetomany manytoone manytomany fetch strategy n+1 lazy loading join fetch") == AREA_RELATIONS

    def test_repository(self):
        assert classify_pattern_area("repository jpql projection custom query spring data jparepository") == AREA_REPOSITORY

    def test_transactions(self):
        assert classify_pattern_area("transaction transactional propagation readonly transaction boundary") == AREA_TRANSACTIONS

    def test_pagination(self):
        assert classify_pattern_area("pagination pageable sort cursor page request") == AREA_PAGINATION

    def test_indexing(self):
        assert classify_pattern_area("indexing index composite index select projection batch write saveall performance") == AREA_INDEXING

    def test_pooling(self):
        assert classify_pattern_area("connection pooling hikaricp pool second-level cache second level cache migration flyway liquibase") == AREA_POOLING

    def test_default_entity(self):
        assert classify_pattern_area("some unrelated topic") == AREA_ENTITY


class TestIdioms:
    def test_all_areas_have_idioms(self):
        for area in PATTERN_AREAS:
            assert area in IDIOMS
            assert IDIOMS[area]

    def test_entity_idiom(self):
        assert "lean" in select_idiom(AREA_ENTITY)

    def test_relations_idiom(self):
        assert "JOIN FETCH" in select_idiom(AREA_RELATIONS)

    def test_unknown_area_defaults(self):
        assert select_idiom("bogus") == IDIOMS[AREA_ENTITY]


class TestAntiPatterns:
    def test_all_anti_patterns_registered(self):
        assert set(ANTI_PATTERNS) == {
            "eager_collection", "n_plus_one", "select_star",
            "missing_transactional", "missing_readonly_read",
            "auto_ddl_production", "missing_index",
        }

    def test_clean_code_no_anti_patterns(self):
        code = (
            '@Entity\n@Table(name = "markets", indexes = {\n'
            '  @Index(name = "idx_markets_slug", columnList = "slug", unique = true)\n})\n'
            '@EntityListeners(AuditingEntityListener.class)\n'
            'public class MarketEntity {\n'
            '  @Id @GeneratedValue(strategy = GenerationType.IDENTITY)\n  private Long id;\n'
            '  @Column(nullable = false, unique = true, length = 120)\n  private String slug;\n'
            '  @OneToMany(mappedBy = "market")\n  private List<PositionEntity> positions = new ArrayList<>();\n'
            '}\n'
            '@Query("select m from MarketEntity m left join fetch m.positions where m.id = :id")\n'
            'Optional<MarketEntity> findWithPositions(@Param("id") Long id);\n'
            '@Transactional(readOnly = true)\n'
            'public List<Market> findByStatus(MarketStatus s) { return repo.findByStatus(s); }\n'
            '@Transactional\n'
            'public Market updateStatus(Long id, MarketStatus status) { return repo.save(entity); }\n'
            'PageRequest page = PageRequest.of(0, 20, Sort.by("createdAt").descending());\n'
        )
        assert detect_anti_pattern(code) == []

    def test_eager_collection(self):
        code = '@OneToMany(mappedBy = "market", fetch = FetchType.EAGER)\nprivate List<Position> positions;'
        assert "eager_collection" in detect_anti_pattern(code)

    def test_lazy_collection_not_flagged(self):
        code = '@OneToMany(mappedBy = "market")\nprivate List<Position> positions;'
        assert "eager_collection" not in detect_anti_pattern(code)

    def test_n_plus_one(self):
        code = (
            '@OneToMany(mappedBy = "market")\nprivate List<Position> positions;\n'
            'public List<Position> getPositions() { return positions; }'
        )
        assert "n_plus_one" in detect_anti_pattern(code)

    def test_join_fetch_not_flagged(self):
        code = (
            '@OneToMany(mappedBy = "market")\nprivate List<Position> positions;\n'
            '@Query("select m from Market m left join fetch m.positions")\nList<Market> findWithPositions();'
        )
        assert "n_plus_one" not in detect_anti_pattern(code)

    def test_select_star(self):
        code = '@Query("select * from MarketEntity m where m.status = :status")\nPage<Market> findByStatus(...);'
        assert "select_star" in detect_anti_pattern(code)

    def test_explicit_columns_not_flagged(self):
        code = '@Query("select m.id, m.name from MarketEntity m where m.status = :status")\nList<Market> findByStatus(...);'
        assert "select_star" not in detect_anti_pattern(code)

    def test_missing_transactional(self):
        code = "@Service\npublic class MarketService {\n  public Market update(Long id) { return repo.save(entity); }\n}"
        assert "missing_transactional" in detect_anti_pattern(code)

    def test_with_transactional_not_flagged(self):
        code = "@Service\npublic class MarketService {\n  @Transactional\n  public Market update(Long id) { return repo.save(entity); }\n}"
        assert "missing_transactional" not in detect_anti_pattern(code)

    def test_missing_readonly_read(self):
        code = "@Transactional\npublic List<Market> findByStatus(MarketStatus s) { return repo.findByStatus(s); }"
        assert "missing_readonly_read" in detect_anti_pattern(code)

    def test_readonly_read_not_flagged(self):
        code = "@Transactional(readOnly = true)\npublic List<Market> findByStatus(MarketStatus s) { return repo.findByStatus(s); }"
        assert "missing_readonly_read" not in detect_anti_pattern(code)

    def test_auto_ddl_production(self):
        code = "spring.jpa.hibernate.ddl-auto=update\n# production profile\nspring.profiles.active=prod"
        assert "auto_ddl_production" in detect_anti_pattern(code)

    def test_auto_ddl_dev_not_flagged(self):
        code = "spring.jpa.hibernate.ddl-auto=update\nspring.profiles.active=dev"
        assert "auto_ddl_production" not in detect_anti_pattern(code)

    def test_missing_index(self):
        code = (
            '@Column(nullable = false, unique = true, length = 120)\nprivate String slug;\n'
            '@OneToMany private List<Position> positions;'
        )
        assert "missing_index" in detect_anti_pattern(code)

    def test_with_index_not_flagged(self):
        code = (
            '@Table(name = "markets", indexes = {@Index(name = "idx_slug", columnList = "slug")})\n'
            '@Column(nullable = false, unique = true, length = 120)\nprivate String slug;'
        )
        assert "missing_index" not in detect_anti_pattern(code)


class TestReview:
    def test_review_classifies_and_detects(self):
        code = (
            '@OneToMany(mappedBy = "market", fetch = FetchType.EAGER)\nprivate List<Position> positions;\n'
            '@Query("select * from Market m")\nList<Market> findAll();\n'
            "@Service\npublic class MarketService {\n  public Market update(Long id) { return repo.save(entity); }\n}\n"
        )
        review = review_jpa_code(code)
        assert "eager_collection" in review.anti_patterns
        assert "select_star" in review.anti_patterns
        assert "missing_transactional" in review.anti_patterns
        assert review.idiom

    def test_review_clean(self):
        code = (
            '@Entity\n@Table(name = "markets", indexes = {@Index(name = "idx_slug", columnList = "slug")})\n'
            'public class MarketEntity {\n'
            '  @Column(nullable = false, unique = true, length = 120)\n  private String slug;\n'
            '  @OneToMany(mappedBy = "market")\n  private List<PositionEntity> positions;\n'
            '}\n'
            '@Transactional(readOnly = true)\npublic List<Market> findByStatus(MarketStatus s) { return repo.findByStatus(s); }\n'
        )
        review = review_jpa_code(code)
        assert review.area == AREA_ENTITY
        assert review.anti_patterns == ()

    def test_review_is_frozen(self):
        review = review_jpa_code("@Entity\nclass Market {}\n")
        with pytest.raises(dataclasses.FrozenInstanceError):
            review.area = "changed"

    def test_review_contains_idiom(self):
        review = review_jpa_code("pagination pageable sort cursor page request")
        assert review.area == AREA_PAGINATION
        assert review.idiom


class TestFormatReview:
    def test_format_review(self):
        review = JpaReview(
            area=AREA_TRANSACTIONS,
            anti_patterns=("missing_transactional",),
            idiom="Annotate service writes with @Transactional",
        )
        text = format_review(review)
        assert "JPA Pattern Review" in text
        assert "transactions" in text
        assert "missing_transactional" in text
        assert "@Transactional" in text

    def test_format_review_no_anti_patterns(self):
        review = JpaReview(area=AREA_POOLING, anti_patterns=(), idiom="size the HikariCP pool")
        text = format_review(review)
        assert "anti-patterns: none" in text


def test_jpa_patterns_entity_design_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_entity_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_entity_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_relationships_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_relationships_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_relationships_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_repository_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_transactions_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_transactions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_transactions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_pagination_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_pagination_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_pagination_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_indexing_performance_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_indexing_performance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_indexing_performance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_pooling_caching_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_pooling_caching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_pooling_caching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_eager_collection_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_eager_collection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_eager_collection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_n_plus_one_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_n_plus_one_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_n_plus_one_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_select_star_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_select_star_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_select_star_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_missing_transactional_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_missing_transactional_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_missing_transactional_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_missing_readonly_read_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_missing_readonly_read_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_missing_readonly_read_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_auto_ddl_production_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_auto_ddl_production_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_auto_ddl_production_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_jpa_patterns_anti_missing_index_decision():
    import capri_runtime.jpa_patterns as m
    r1 = m.jpa_patterns_anti_missing_index_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.jpa_patterns_anti_missing_index_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
