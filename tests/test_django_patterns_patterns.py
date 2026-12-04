"""Tests for django_patterns_patterns."""

import pytest

from capri_runtime import django_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STRUCTURE, m.AREA_MODELS, m.AREA_QUERYSET,
        m.AREA_SERIALIZERS, m.AREA_SERVICES, m.AREA_CACHING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STRUCTURE", "AREA_MODELS", "AREA_QUERYSET",
        "AREA_SERIALIZERS", "AREA_SERVICES", "AREA_CACHING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('The project structure uses split settings and a modular apps layout for configuration.') == m.AREA_STRUCTURE
    assert m.classify_pattern_area('Model design defines custom user models with proper fields, constraints, and indexes.') == m.AREA_MODELS
    assert m.classify_pattern_area('QuerySet optimization uses custom QuerySet methods with select_related and prefetch_related.') == m.AREA_QUERYSET
    assert m.classify_pattern_area('DRF serializers use ModelSerializer with read_only_fields and validation.') == m.AREA_SERIALIZERS
    assert m.classify_pattern_area('Service layer wraps mutations in transaction.atomic service methods outside views.') == m.AREA_SERVICES
    assert m.classify_pattern_area('Caching strategies cache at the right level with explicit timeout and cache keys.') == m.AREA_CACHING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STRUCTURE) == m.IDIOMS[m.AREA_STRUCTURE]
    assert m.select_idiom(m.AREA_MODELS) == m.IDIOMS[m.AREA_MODELS]
    assert m.select_idiom(m.AREA_QUERYSET) == m.IDIOMS[m.AREA_QUERYSET]
    assert m.select_idiom(m.AREA_SERIALIZERS) == m.IDIOMS[m.AREA_SERIALIZERS]
    assert m.select_idiom(m.AREA_SERVICES) == m.IDIOMS[m.AREA_SERVICES]
    assert m.select_idiom(m.AREA_CACHING) == m.IDIOMS[m.AREA_CACHING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('business logic placed inside view functions instead of a service layer', ['fat_views'])),
        (('queries run in a loop instead of using select_related or prefetch_related', ['n_plus_one_queries'])),
        (('serializer fields mutable without read_only protection', ['missing_read_only'])),
        (('raw sql queries in views instead of using the orm', ['raw_sql_in_views'])),
        (('database writes performed without transaction atomic protection', ['missing_transaction'])),
        (('user-specific data cached without validation or key separation', ['cache_poisoning'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The Django app splits settings by environment, models use proper fields and constraints, queries are optimized with select_related, and mutations are wrapped in transactions.') == []


def test_review_is_frozen_dataclass():
    review = m.review_django_patterns_code('The Django app splits settings by environment, models use proper fields and constraints, queries are optimized with select_related, and mutations are wrapped in transactions.')
    assert review.area == m.classify_pattern_area('The Django app splits settings by environment, models use proper fields and constraints, queries are optimized with select_related, and mutations are wrapped in transactions.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_django_patterns_code('The Django app splits settings by environment, models use proper fields and constraints, queries are optimized with select_related, and mutations are wrapped in transactions.')
    out = m.format_review(review)
    assert "# Django Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['business logic placed inside view functions instead of a service layer', 'queries run in a loop instead of using select_related or prefetch_related', 'serializer fields mutable without read_only protection', 'raw sql queries in views instead of using the orm', 'database writes performed without transaction atomic protection', 'user-specific data cached without validation or key separation'])
    review = m.review_django_patterns_code(code)
    assert set(review.anti_patterns) == {'raw_sql_in_views', 'cache_poisoning', 'fat_views', 'missing_read_only', 'missing_transaction', 'n_plus_one_queries'}


def test_django_patterns_patterns_project_structure_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_project_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_project_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_model_design_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_model_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_model_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_queryset_optimization_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_queryset_optimization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_queryset_optimization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_drf_serializers_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_drf_serializers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_drf_serializers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_service_layer_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_caching_strategies_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_caching_strategies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_caching_strategies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_anti_fat_views_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_anti_fat_views_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_anti_fat_views_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_anti_n_plus_one_queries_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_anti_n_plus_one_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_anti_n_plus_one_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_anti_missing_read_only_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_anti_missing_read_only_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_anti_missing_read_only_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_anti_raw_sql_in_views_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_anti_raw_sql_in_views_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_anti_raw_sql_in_views_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_anti_missing_transaction_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_anti_missing_transaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_anti_missing_transaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_patterns_patterns_anti_cache_poisoning_decision():
    import capri_runtime.django_patterns_patterns as m
    r1 = m.django_patterns_patterns_anti_cache_poisoning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_patterns_patterns_anti_cache_poisoning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
