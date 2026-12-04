"""Tests for rails_patterns_patterns."""

import pytest

from capri_runtime import rails_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DIRS, m.AREA_CONTROLLERS, m.AREA_SERVICES,
        m.AREA_FORMS, m.AREA_JOBS, m.AREA_VIEWS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DIRS", "AREA_CONTROLLERS", "AREA_SERVICES",
        "AREA_FORMS", "AREA_JOBS", "AREA_VIEWS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Directory contract follows the app layout with deliberate directory additions.') == m.AREA_DIRS
    assert m.classify_pattern_area('Skinny controllers delegate to thin controller orchestration.') == m.AREA_CONTROLLERS
    assert m.classify_pattern_area('Service objects namespace domain services with call and result objects.') == m.AREA_SERVICES
    assert m.classify_pattern_area('Forms and queries build form objects and query objects for scopes.') == m.AREA_FORMS
    assert m.classify_pattern_area('Background jobs offload slow work with idempotent jobs.') == m.AREA_JOBS
    assert m.classify_pattern_area('Views and Hotwire prefer ViewComponent and the Hotwire stack.') == m.AREA_VIEWS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DIRS) == m.IDIOMS[m.AREA_DIRS]
    assert m.select_idiom(m.AREA_CONTROLLERS) == m.IDIOMS[m.AREA_CONTROLLERS]
    assert m.select_idiom(m.AREA_SERVICES) == m.IDIOMS[m.AREA_SERVICES]
    assert m.select_idiom(m.AREA_FORMS) == m.IDIOMS[m.AREA_FORMS]
    assert m.select_idiom(m.AREA_JOBS) == m.IDIOMS[m.AREA_JOBS]
    assert m.select_idiom(m.AREA_VIEWS) == m.IDIOMS[m.AREA_VIEWS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('business logic written inside controller actions', ['fat_controller'])),
        (('service classes named by suffix instead of domain namespace', ['suffix_services'])),
        (('service methods returning booleans instead of result objects', ['boolean_results'])),
        (('activerecord queries written inline in controllers and views', ['inline_queries'])),
        (('background jobs receiving records instead of ids', ['record_passing_jobs'])),
        (('deep conditional logic left in partials instead of viewcomponents', ['partial_debt'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Follow the directory contract and add directories deliberately; Keep controllers skinny and delegate business logic to service objects; Namespace services by domain with a call class method and Result objects; Use form objects for multi-model forms and query objects for reusable scopes; Offload slow work to jobs pass IDs not records and set retry and discard policies; Prefer ViewComponent over partials and use Hotwire for server-rendered interactivity') == []


def test_review_is_frozen_dataclass():
    review = m.review_rails_patterns_code('Follow the directory contract and add directories deliberately; Keep controllers skinny and delegate business logic to service objects; Namespace services by domain with a call class method and Result objects; Use form objects for multi-model forms and query objects for reusable scopes; Offload slow work to jobs pass IDs not records and set retry and discard policies; Prefer ViewComponent over partials and use Hotwire for server-rendered interactivity')
    assert review.area == m.classify_pattern_area('Follow the directory contract and add directories deliberately; Keep controllers skinny and delegate business logic to service objects; Namespace services by domain with a call class method and Result objects; Use form objects for multi-model forms and query objects for reusable scopes; Offload slow work to jobs pass IDs not records and set retry and discard policies; Prefer ViewComponent over partials and use Hotwire for server-rendered interactivity')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_rails_patterns_code('Follow the directory contract and add directories deliberately; Keep controllers skinny and delegate business logic to service objects; Namespace services by domain with a call class method and Result objects; Use form objects for multi-model forms and query objects for reusable scopes; Offload slow work to jobs pass IDs not records and set retry and discard policies; Prefer ViewComponent over partials and use Hotwire for server-rendered interactivity')
    out = m.format_review(review)
    assert "# Rails Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['business logic written inside controller actions', 'service classes named by suffix instead of domain namespace', 'service methods returning booleans instead of result objects', 'activerecord queries written inline in controllers and views', 'background jobs receiving records instead of ids', 'deep conditional logic left in partials instead of viewcomponents'])
    review = m.review_rails_patterns_code(code)
    assert set(review.anti_patterns) == {'boolean_results', 'suffix_services', 'record_passing_jobs', 'inline_queries', 'partial_debt', 'fat_controller'}


def test_rails_patterns_patterns_directory_contract_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_directory_contract_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_directory_contract_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_skinny_controllers_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_skinny_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_skinny_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_service_objects_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_service_objects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_service_objects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_forms_queries_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_forms_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_forms_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_background_jobs_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_background_jobs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_background_jobs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_views_hotwire_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_views_hotwire_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_views_hotwire_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_anti_fat_controller_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_anti_fat_controller_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_anti_fat_controller_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_anti_suffix_services_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_anti_suffix_services_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_anti_suffix_services_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_anti_boolean_results_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_anti_boolean_results_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_anti_boolean_results_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_anti_inline_queries_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_anti_inline_queries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_anti_inline_queries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_anti_record_passing_jobs_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_anti_record_passing_jobs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_anti_record_passing_jobs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_rails_patterns_patterns_anti_partial_debt_decision():
    import capri_runtime.rails_patterns_patterns as m
    r1 = m.rails_patterns_patterns_anti_partial_debt_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.rails_patterns_patterns_anti_partial_debt_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
