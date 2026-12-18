"""Tests for fastapi_patterns_patterns."""

import pytest

from capri_runtime import fastapi_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_STRUCTURE, m.AREA_SCHEMAS, m.AREA_DI,
        m.AREA_HANDLERS, m.AREA_SERVICES, m.AREA_TESTING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_STRUCTURE", "AREA_SCHEMAS", "AREA_DI",
        "AREA_HANDLERS", "AREA_SERVICES", "AREA_TESTING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Project structure uses modular routers and an app factory pattern.') == m.AREA_STRUCTURE
    assert m.classify_pattern_area('Pydantic schemas declare a typed response_model for every endpoint.') == m.AREA_SCHEMAS
    assert m.classify_pattern_area('Dependency injection consolidates dependencies via Annotated type-aliasing.') == m.AREA_DI
    assert m.classify_pattern_area('Async handlers write async def handlers with non-blocking operations.') == m.AREA_HANDLERS
    assert m.classify_pattern_area('Service layer wraps mutations in transactional service methods with error handling.') == m.AREA_SERVICES
    assert m.classify_pattern_area('Testing tests with httpx and pytest async patterns.') == m.AREA_TESTING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_STRUCTURE) == m.IDIOMS[m.AREA_STRUCTURE]
    assert m.select_idiom(m.AREA_SCHEMAS) == m.IDIOMS[m.AREA_SCHEMAS]
    assert m.select_idiom(m.AREA_DI) == m.IDIOMS[m.AREA_DI]
    assert m.select_idiom(m.AREA_HANDLERS) == m.IDIOMS[m.AREA_HANDLERS]
    assert m.select_idiom(m.AREA_SERVICES) == m.IDIOMS[m.AREA_SERVICES]
    assert m.select_idiom(m.AREA_TESTING) == m.IDIOMS[m.AREA_TESTING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('business logic placed inside route handlers instead of services', ['business_logic_in_handler'])),
        (('endpoints without a typed response_model declaration', ['missing_response_model'])),
        (('blocking calls used inside async handlers', ['sync_in_async'])),
        (('database mutations without transaction boundaries', ['missing_transaction'])),
        (('jwt parsed without defensive casting for payload variations', ['raw_jwt_parse'])),
        (('input accepted without pydantic schema validation', ['unvalidated_input'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The API uses typed response models, dependencies are injected via Annotated aliases, handlers are async, and mutations are wrapped in transactional service methods.') == []


def test_review_is_frozen_dataclass():
    review = m.review_fastapi_patterns_code('The API uses typed response models, dependencies are injected via Annotated aliases, handlers are async, and mutations are wrapped in transactional service methods.')
    assert review.area == m.classify_pattern_area('The API uses typed response models, dependencies are injected via Annotated aliases, handlers are async, and mutations are wrapped in transactional service methods.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_fastapi_patterns_code('The API uses typed response models, dependencies are injected via Annotated aliases, handlers are async, and mutations are wrapped in transactional service methods.')
    out = m.format_review(review)
    assert "# FastAPI Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['business logic placed inside route handlers instead of services', 'endpoints without a typed response_model declaration', 'blocking calls used inside async handlers', 'database mutations without transaction boundaries', 'jwt parsed without defensive casting for payload variations', 'input accepted without pydantic schema validation'])
    review = m.review_fastapi_patterns_code(code)
    assert set(review.anti_patterns) == {'raw_jwt_parse', 'missing_transaction', 'unvalidated_input', 'business_logic_in_handler', 'missing_response_model', 'sync_in_async'}


def test_fastapi_patterns_patterns_project_structure_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_project_structure_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_project_structure_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_pydantic_schemas_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_pydantic_schemas_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_pydantic_schemas_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_dependency_injection_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_async_handlers_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_async_handlers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_async_handlers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_service_layer_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_service_layer_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_service_layer_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_testing_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_anti_business_logic_in_handler_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_anti_business_logic_in_handler_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_anti_business_logic_in_handler_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_anti_missing_response_model_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_anti_missing_response_model_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_anti_missing_response_model_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_anti_sync_in_async_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_anti_sync_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_anti_sync_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_anti_missing_transaction_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_anti_missing_transaction_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_anti_missing_transaction_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_anti_raw_jwt_parse_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_anti_raw_jwt_parse_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_anti_raw_jwt_parse_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fastapi_patterns_patterns_anti_unvalidated_input_decision():
    import capri_runtime.fastapi_patterns_patterns as m
    r1 = m.fastapi_patterns_patterns_anti_unvalidated_input_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fastapi_patterns_patterns_anti_unvalidated_input_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
