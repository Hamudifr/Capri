"""Tests for nestjs_patterns_patterns."""

import pytest

from capri_runtime import nestjs_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_MODULES, m.AREA_CONTROLLERS, m.AREA_PROVIDERS,
        m.AREA_VALIDATION, m.AREA_GUARDS, m.AREA_INTERCEPTORS,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_MODULES", "AREA_CONTROLLERS", "AREA_PROVIDERS",
        "AREA_VALIDATION", "AREA_GUARDS", "AREA_INTERCEPTORS",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Modules organize features into modules with proper imports.') == m.AREA_MODULES
    assert m.classify_pattern_area('Controllers design controllers with clear route handling.') == m.AREA_CONTROLLERS
    assert m.classify_pattern_area('Providers inject providers through NestJS dependency injection.') == m.AREA_PROVIDERS
    assert m.classify_pattern_area('DTO validation validates inputs through DTO classes and validation pipes.') == m.AREA_VALIDATION
    assert m.classify_pattern_area('Guards protect routes with guards for access control.') == m.AREA_GUARDS
    assert m.classify_pattern_area('Interceptors use interceptors for logging and transformation.') == m.AREA_INTERCEPTORS


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_MODULES) == m.IDIOMS[m.AREA_MODULES]
    assert m.select_idiom(m.AREA_CONTROLLERS) == m.IDIOMS[m.AREA_CONTROLLERS]
    assert m.select_idiom(m.AREA_PROVIDERS) == m.IDIOMS[m.AREA_PROVIDERS]
    assert m.select_idiom(m.AREA_VALIDATION) == m.IDIOMS[m.AREA_VALIDATION]
    assert m.select_idiom(m.AREA_GUARDS) == m.IDIOMS[m.AREA_GUARDS]
    assert m.select_idiom(m.AREA_INTERCEPTORS) == m.IDIOMS[m.AREA_INTERCEPTORS]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('business logic placed inside controllers instead of providers', ['fat_controllers'])),
        (('inputs accepted without dto validation or validation pipes', ['no_dto_validation'])),
        (('routes accessible without guard protection', ['no_guards'])),
        (('providers instantiated directly instead of through DI', ['direct_provider_access'])),
        (('logging and transformation not handled through interceptors', ['missing_interceptors'])),
        (('modules organized without proper feature scoping or imports', ['module_bloat'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('NestJS organizes features into modules, controllers handle routes, providers are injected through DI, DTOs validate inputs, guards protect routes, and interceptors handle logging and transformation.') == []


def test_review_is_frozen_dataclass():
    review = m.review_nestjs_patterns_code('NestJS organizes features into modules, controllers handle routes, providers are injected through DI, DTOs validate inputs, guards protect routes, and interceptors handle logging and transformation.')
    assert review.area == m.classify_pattern_area('NestJS organizes features into modules, controllers handle routes, providers are injected through DI, DTOs validate inputs, guards protect routes, and interceptors handle logging and transformation.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_nestjs_patterns_code('NestJS organizes features into modules, controllers handle routes, providers are injected through DI, DTOs validate inputs, guards protect routes, and interceptors handle logging and transformation.')
    out = m.format_review(review)
    assert "# NestJS Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['business logic placed inside controllers instead of providers', 'inputs accepted without dto validation or validation pipes', 'routes accessible without guard protection', 'providers instantiated directly instead of through DI', 'logging and transformation not handled through interceptors', 'modules organized without proper feature scoping or imports'])
    review = m.review_nestjs_patterns_code(code)
    assert set(review.anti_patterns) == {'direct_provider_access', 'missing_interceptors', 'no_guards', 'module_bloat', 'fat_controllers', 'no_dto_validation'}


def test_nestjs_patterns_patterns_modules_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_modules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_modules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_controllers_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_providers_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_providers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_providers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_dto_validation_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_dto_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_dto_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_guards_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_guards_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_guards_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_interceptors_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_interceptors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_interceptors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_anti_fat_controllers_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_anti_fat_controllers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_anti_fat_controllers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_anti_no_dto_validation_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_anti_no_dto_validation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_anti_no_dto_validation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_anti_no_guards_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_anti_no_guards_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_anti_no_guards_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_anti_direct_provider_access_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_anti_direct_provider_access_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_anti_direct_provider_access_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_anti_missing_interceptors_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_anti_missing_interceptors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_anti_missing_interceptors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_nestjs_patterns_patterns_anti_module_bloat_decision():
    import capri_runtime.nestjs_patterns_patterns as m
    r1 = m.nestjs_patterns_patterns_anti_module_bloat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.nestjs_patterns_patterns_anti_module_bloat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
